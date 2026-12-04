"""Read-only model adapters and recommendation orchestration for the local demo.

The preserved source snapshot owns the model architectures, selector and ILD.
This adapter changes serving behavior only: safe loading, eval mode, request-local
controls, full-history filtering and deterministic selection without exploration.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
import hashlib
import importlib.util
import json
import logging
from pathlib import Path
import random
import sys
from threading import BoundedSemaphore, Lock
from time import perf_counter
from uuid import uuid4

from .config import Settings
from .schemas import CompareRequest
from .storage import SessionStore, StoreError, encode

log = logging.getLogger(__name__)
_IMPORT_LOCK = Lock()
DATASETS = {
    "beauty": ("Beauty", "Beauty", 22),
    "sports": ("Sports", "Sports_and_Outdoors", 57),
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@dataclass
class DatasetRuntime:
    id: str
    label: str
    filename: str
    epoch: int
    sequences: dict[str, tuple[int, ...]] = field(default_factory=dict)
    user_ids: list[str] = field(default_factory=list)
    popularity: Counter = field(default_factory=Counter)
    n_items: int = 0
    interactions: int = 0
    id_map: dict = field(default_factory=dict)
    inverse_map: dict = field(default_factory=dict)
    model: "ModelAdapter | None" = None
    model_error: str | None = None
    data_error: str | None = None

    def load_data(self, root: Path):
        rows = (root / "data" / f"{self.filename}.txt").read_text(encoding="utf-8").splitlines()
        catalog = set()
        for line in rows:
            if not line.strip():
                continue
            values = list(map(int, line.split()))
            user_id, sequence = str(values[0]), tuple(values[1:])
            if user_id in self.sequences or len(sequence) < 3:
                raise ValueError("Duplicate user or sequence too short for train/validation/test split")
            if any(item <= 0 for item in sequence) or len(sequence) > 10000:
                raise ValueError("Invalid item ID or sequence length")
            self.sequences[user_id] = sequence
            self.popularity.update(sequence[:-2])  # Never count validation or test targets.
            catalog.update(sequence)
            self.interactions += len(sequence)
        if not catalog:
            raise ValueError("The interaction dataset is empty")
        self.n_items = max(catalog)
        if catalog != set(range(1, self.n_items + 1)):
            raise ValueError("Catalog item IDs must be contiguous from 1")
        self.id_map = read_json(root / "data" / f"{self.id}_asin2id.json")
        self.inverse_map = read_json(root / "data" / f"{self.id}_id2asin.json")
        if (set(self.id_map.values()) != catalog
                or set(self.inverse_map) != {str(item) for item in catalog}
                or any(self.inverse_map[str(index)] != key for key, index in self.id_map.items())):
            raise ValueError("Item maps do not match the interaction catalog")
        self.user_ids = sorted(self.sequences, key=int)

    def info(self):
        return {
            "id": self.id, "label": self.label, "users": len(self.sequences),
            "items": self.n_items, "interactions": self.interactions, "epoch": self.epoch,
            "model_status": "ready" if self.model else "error",
            "model_error": self.model_error,
            "model_version": self.model.version if self.model else None,
        }

    def history(self, user_id: str):
        if user_id not in self.sequences:
            raise StoreError(404, "Không tìm thấy người dùng trong dataset này.")
        return list(self.sequences[user_id][:-1])


def _load_module(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load model source {path.name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


class ModelAdapter:
    def __init__(self, root: Path, dataset: DatasetRuntime, threads: int):
        import faiss
        import numpy as np
        import torch

        self.torch, self.np, self.faiss = torch, np, faiss
        self.dataset = dataset
        torch.set_num_threads(threads)
        faiss.omp_set_num_threads(threads)
        source = root / "source"
        if not (source / "models/submodular.py").is_file():
            raise FileNotFoundError("Thiếu thư mục source của bộ tài nguyên.")
        retriever_path = root / "checkpoints" / dataset.id / f"ICSRec-SAS-{dataset.filename}-0.pt"
        srs_path = root / "checkpoints" / dataset.id / f"best_unified_{dataset.id}.pt"
        # Explicit safe loading: never fall back to unpickling arbitrary objects.
        retriever_state = torch.load(retriever_path, map_location="cpu", weights_only=True)
        checkpoint = torch.load(srs_path, map_location="cpu", weights_only=True)
        if checkpoint.get("dataset") != dataset.id:
            raise ValueError("SRS checkpoint dataset does not match the selected data")

        # Source uses absolute package imports. Serialize initial import and the
        # temporary ICSRec modules alias; inference never changes global modules.
        with _IMPORT_LOCK:
            old_bytecode = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            source_string = str(source)
            if source_string not in sys.path:
                sys.path.insert(0, source_string)
            try:
                from models.submodular import RerankerBackedSubmodular
                from retrieval.unified_pipeline import UnifiedRLPolicy
                from utils.encoders import StateEncoder, pad_history
                from utils.metrics import diversity_score
                from algorithms.greedy_selector import budgeted_submodular_greedy_reranker

                suffix = hashlib.sha256(str(source).encode()).hexdigest()[:12]
                modules = _load_module(f"srs_icsrec_modules_{suffix}", source / "ICSRec/src/modules.py")
                old_modules = sys.modules.get("modules")
                sys.modules["modules"] = modules
                try:
                    icsrec = _load_module(f"srs_icsrec_models_{suffix}", source / "ICSRec/src/models.py")
                finally:
                    if old_modules is None:
                        sys.modules.pop("modules", None)
                    else:
                        sys.modules["modules"] = old_modules
                args = argparse.Namespace(
                    hidden_size=64, num_hidden_layers=2, num_attention_heads=2,
                    hidden_act="gelu", attention_probs_dropout_prob=0.0,
                    hidden_dropout_prob=0.0, initializer_range=0.02, max_seq_length=50,
                    item_size=dataset.n_items + 2, mask_id=dataset.n_items + 1,
                    cuda_condition=False,
                )
                self.retriever = icsrec.SASRecModel(args)
                self.submodular = RerankerBackedSubmodular(dataset.n_items + 1, embed_dim=64, kernel="rbf")
                self.encoder = StateEncoder(dataset.n_items, embed_dim=128, hidden_dim=256)
                self.policy = UnifiedRLPolicy(128, hidden_dim=256)
                self.pad_history, self.diversity_score = pad_history, diversity_score
                self.selector = budgeted_submodular_greedy_reranker
            finally:
                sys.dont_write_bytecode = old_bytecode

        for model, state in (
            (self.retriever, retriever_state), (self.submodular, checkpoint["submodular"]),
            (self.encoder, checkpoint["state_encoder"]),
            (self.policy.actor, checkpoint["rl_actor"]), (self.policy.critic, checkpoint["rl_critic"]),
        ):
            model.load_state_dict(state, strict=True)
            model.eval()
            model.requires_grad_(False)
            if not all(torch.isfinite(tensor).all().item() for tensor in model.state_dict().values()):
                raise ValueError("Checkpoint contains non-finite weights")
        self.policy.target_critic.load_state_dict(checkpoint["rl_critic"], strict=True)
        self.policy.eval().requires_grad_(False)
        dataset.epoch = int(checkpoint["epoch"])
        weights = self.retriever.item_embeddings.weight[1:dataset.n_items + 1]
        self.index = faiss.IndexFlatIP(weights.shape[1])
        self.index.add(weights.detach().cpu().float().numpy())
        identity = hashlib.sha256()
        for path in (retriever_path, srs_path, root / "data" / f"{dataset.filename}.txt"):
            identity.update(hashlib.sha256(path.read_bytes()).digest())
        identity.update(b"webdemo-v1:rbf:history20:icsrec50:deterministic:kappa0")
        self.version = f"{dataset.id}-e{dataset.epoch}-{identity.hexdigest()[:12]}"

    def retrieve(self, history: list[int], count: int):
        torch, np = self.torch, self.np
        sequence = np.zeros(50, dtype=np.int64)
        window = history[-20:]
        sequence[-len(window):] = window
        output = self.retriever(torch.from_numpy(sequence).unsqueeze(0))
        query = output[0, -1, :].cpu().float().numpy()[None]
        scores, indices = self.index.search(query, min(count, self.dataset.n_items))
        seen = set(history)  # Full history, not merely the encoding window.
        return [(int(index) + 1, float(score)) for score, index in zip(scores[0], indices[0])
                if index >= 0 and int(index) + 1 not in seen]

    def auto_alpha(self, history: list[int]):
        ids, extras = self.pad_history([history[-20:]], None, 20, self.torch.device("cpu"))
        state = self.encoder(ids, extras)
        return float(self.policy.act(state, deterministic=True)["alpha"].item())

    def select(self, candidates: list[tuple[int, float]], alpha: float, k: int):
        """Use the original selector, then reconstruct its actual marginal terms."""
        torch, np = self.torch, self.np
        ids = [item for item, _ in candidates]
        relevance = dict(candidates)
        selected, score = self.selector(
            candidates=ids, reranker_score_map=relevance, utility=self.submodular,
            slate_size=k, budget=float(k), costs=None, alpha_override=alpha, kappa=0.0,
        )
        if not selected:
            return [], float(score)
        embeddings = torch.nn.functional.normalize(
            self.submodular.item_emb(torch.tensor(selected, dtype=torch.long)), dim=-1,
        )
        similarity = embeddings @ embeddings.T
        bandwidth = torch.exp(self.submodular.log_bandwidth).clamp(min=1e-3)
        kernel = torch.exp(-(1.0 - similarity) / bandwidth).cpu().numpy()
        trace = []
        for position, item in enumerate(selected):
            penalty = float(kernel[position, :position].sum()) if position else 0.0
            trace.append({
                "item_id": item, "rank": position + 1, "relevance": relevance[item],
                "similarity_penalty": penalty,
                "marginal_gain": alpha * relevance[item] - (1.0 - alpha) * penalty,
            })
        return trace, float(score)

    def ild(self, items):
        return float(self.diversity_score([row["item_id"] for row in items],
                                         self.retriever.item_embeddings.weight))


class RecommendationService:
    def __init__(self, settings: Settings, store: SessionStore):
        self.settings, self.store = settings, store
        self.registry: dict[str, DatasetRuntime] = {}
        self.slots = BoundedSemaphore(settings.inference_slots)
        for dataset_id, (label, filename, epoch) in DATASETS.items():
            dataset = DatasetRuntime(dataset_id, label, filename, epoch)
            self.registry[dataset_id] = dataset
            try:
                dataset.load_data(settings.bundle_root)
            except Exception as exc:
                log.exception("Dataset loading failed: %s", dataset_id)
                dataset.data_error = dataset.model_error = f"{type(exc).__name__}: {exc}"
                continue
            try:
                dataset.model = ModelAdapter(settings.bundle_root, dataset, settings.torch_threads)
            except Exception as exc:
                log.exception("Model loading failed: %s", dataset_id)
                dataset.model_error = f"{type(exc).__name__}: {exc}"

    def dataset(self, dataset_id: str, require_model=False):
        dataset = self.registry.get(dataset_id)
        if dataset is None:
            raise StoreError(404, "Dataset không được hỗ trợ.")
        if dataset.data_error:
            raise StoreError(503, f"Dữ liệu chưa sẵn sàng: {dataset.data_error}")
        if require_model and dataset.model is None:
            raise StoreError(503, f"Mô hình chưa sẵn sàng: {dataset.model_error}")
        return dataset

    def list_users(self, dataset_id, cursor=0, limit=20, query="", pick_random=False):
        dataset = self.dataset(dataset_id)
        matches = [user for user in dataset.user_ids if query in user] if query else dataset.user_ids
        if pick_random:
            ids = [random.choice(matches)] if matches else []
            next_cursor = None
        else:
            ids = matches[cursor:cursor + limit]
            next_cursor = cursor + limit if cursor + limit < len(matches) else None
        return {
            "items": [{"user_id": user, "history_length": len(dataset.sequences[user]) - 1} for user in ids],
            "total": len(matches), "next_cursor": next_cursor,
        }

    def create_session(self, dataset_id, user_id):
        dataset = self.dataset(dataset_id)
        history = [] if user_id is None else dataset.history(user_id)
        return self.store.create(dataset_id, user_id, history)

    def compare(self, request: CompareRequest):
        if not self.slots.acquire(blocking=False):
            raise StoreError(429, "Máy đang xử lý gợi ý khác. Hãy thử lại sau một giây.")
        try:
            session = self.store.get(request.session_id)
            dataset = self.dataset(session["dataset"], require_model=True)
            history = session["history_ids"]
            if len(history) > 10000 or any(type(item) is not int or not 1 <= item <= dataset.n_items for item in history):
                raise StoreError(422, "Lịch sử phiên chứa ID hoặc độ dài không hợp lệ.")
            with dataset.model.torch.inference_mode():
                response = self._compare(session, dataset, request)
            encode(response)  # Reject any NaN/Infinity before storage or JSON response.
            self.store.save_impression(response)
            return response
        except StoreError:
            raise
        except Exception as exc:
            log.exception("Recommendation failed")
            raise StoreError(503, "Suy luận thất bại. Kiểm tra log backend và trạng thái mô hình.") from exc
        finally:
            self.slots.release()

    def _compare(self, session, dataset, request):
        started = perf_counter()
        model, history = dataset.model, session["history_ids"]
        popular = not history
        warnings = []
        if popular:
            candidates = sorted(dataset.popularity.items(), key=lambda pair: (-pair[1], pair[0]))[:request.candidate_count]
            warnings.append("Gợi ý phổ biến từ phần train; chưa có lịch sử để cá nhân hóa bằng SRS.")
        else:
            candidates = model.retrieve(history, request.candidate_count)
        retrieved = perf_counter()
        baseline = [{"item_id": item, "rank": rank + 1, "relevance": float(score),
                     "similarity_penalty": None, "marginal_gain": None}
                    for rank, (item, score) in enumerate(candidates[:request.k])]
        if popular:
            alpha, slate_score = None, None
            selected = [dict(item) for item in baseline]
        else:
            alpha = request.alpha if request.alpha_mode == "manual" else model.auto_alpha(history)
            selected, slate_score = model.select(candidates, alpha, request.k)
        baseline_ild, srs_ild = model.ild(baseline), model.ild(selected)
        finished = perf_counter()
        if len(candidates) < request.k:
            warnings.append(f"Sau khi lọc item đã xem chỉ còn {len(candidates)} ứng viên; trả số item thực có.")
        baseline_ids = {item["item_id"] for item in baseline}
        return {
            "request_id": str(uuid4()), "session_id": session["session_id"],
            "session_revision": session["revision"], "dataset": dataset.id,
            "model_version": model.version, "mode": "popular" if popular else "personalized",
            "k": request.k, "history_length_used": min(20, len(history)),
            "candidate_count_after_filter": len(candidates), "alpha_used": alpha,
            "baseline_items": baseline, "srs_items": selected, "slate_score": slate_score,
            "baseline_ild": baseline_ild, "srs_ild": srs_ild,
            "shared_item_ids": [item["item_id"] for item in selected if item["item_id"] in baseline_ids],
            "timing_ms": {"retrieval": (retrieved - started) * 1000,
                          "selection": (finished - retrieved) * 1000,
                          "total": (finished - started) * 1000},
            "warnings": warnings,
        }

    def benchmarks(self):
        records = []
        for dataset in self.registry.values():
            path = self.benchmark_path(dataset.id)
            metrics = read_json(path)
            encode(metrics)
            records.append({"dataset": dataset.id, "label": dataset.label, "epoch": dataset.epoch,
                            "source": "kaggle_saved", "metrics": metrics})
        return {"benchmarks": records}

    def benchmark_path(self, dataset_id):
        if dataset_id not in DATASETS:
            raise StoreError(404, "Dataset không được hỗ trợ.")
        path = self.settings.bundle_root / "results" / dataset_id / f"results_{dataset_id}.json"
        if not path.is_file():
            raise StoreError(404, "Chưa có tệp kết quả Kaggle đã lưu cho dataset này.")
        return path
