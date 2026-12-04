"""Validate the packaged files and run real CPU inference without training.

This smoke check uses eval mode, kappa=0, and a shared seen-filtered pool.
It does NOT reproduce the stochastic Kaggle benchmark protocol.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import sys

sys.dont_write_bytecode = True
BUNDLE = Path(__file__).resolve().parent
sys.path.insert(0, str(BUNDLE / "source"))


def validate(samples: int) -> dict:
    import torch
    import retrieval.icsr_retriever as ir
    from models.submodular import RerankerBackedSubmodular
    from retrieval.two_stage_pipeline import TwoStageRLPipeline
    from retrieval.unified_pipeline import UnifiedRLPolicy
    from utils.encoders import StateEncoder
    from utils.metrics import diversity_score

    manifest = json.loads((BUNDLE / "manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        path = BUNDLE / entry["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Checksum mismatch: {entry['path']}")

    torch.set_num_threads(2)
    ir.ICSREC_SRC = BUNDLE / "source/ICSRec/src"
    ir.ICSREC_DATA = BUNDLE / "data"
    report = {
        "status": "passed",
        "checksummed_source_files": len(manifest["files"]),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                name: importlib.metadata.version(name)
                for name in ("torch", "numpy", "faiss-cpu", "tqdm")
            },
        },
        "protocol": {
            "purpose": "Artifact compatibility and deterministic inference smoke check",
            "full_benchmark": False,
            "modules_eval_mode": True,
            "kappa_for_selection": 0.0,
            "history_length": 20,
            "retrieve_before_seen_filter": 200,
            "slate_size": 10,
            "submodular_kernel": "rbf (current source default, not checkpoint metadata)",
            "original_kaggle_data_hash_verified": False,
        },
        "datasets": {},
    }

    for dataset, filename in (("beauty", "Beauty"), ("sports", "Sports_and_Outdoors")):
        rows = [list(map(int, line.split())) for line in
                (BUNDLE / "data" / f"{filename}.txt").read_text().splitlines()]
        items = {item for row in rows for item in row[1:]}
        n_items = max(items)
        assert items == set(range(1, n_items + 1)), "Catalog is not contiguous"
        assert len({row[0] for row in rows}) == len(rows), "Duplicate user IDs"
        id_map = json.loads((BUNDLE / "data" / f"{dataset}_asin2id.json").read_text())
        inverse = json.loads((BUNDLE / "data" / f"{dataset}_id2asin.json").read_text())
        assert set(id_map.values()) == items
        assert all(inverse[str(index)] == key for key, index in id_map.items())

        checkpoint = torch.load(
            BUNDLE / "checkpoints" / dataset / f"best_unified_{dataset}.pt",
            map_location="cpu", weights_only=True,
        )
        assert checkpoint["dataset"] == dataset
        sub = RerankerBackedSubmodular(n_items + 1, embed_dim=64, kernel="rbf")
        encoder = StateEncoder(n_items, embed_dim=128, hidden_dim=256)
        policy = UnifiedRLPolicy(128, hidden_dim=256)
        for model, key in ((sub, "submodular"), (encoder, "state_encoder"),
                           (policy.actor, "rl_actor"), (policy.critic, "rl_critic")):
            model.load_state_dict(checkpoint[key], strict=True)
            model.eval()
            assert all(torch.isfinite(t).all() for t in model.state_dict().values())
        policy.eval()

        retriever = ir.ICSRecRetriever(
            dataset, id_map_inv={int(k): v for k, v in inverse.items()},
            ckpt_path=str(BUNDLE / "checkpoints" / dataset / f"ICSRec-SAS-{filename}-0.pt"),
        )
        assert retriever.item_num == n_items
        assert all(torch.isfinite(t).all() for t in retriever.model.state_dict().values())
        pipeline = TwoStageRLPipeline(retriever, sub, policy, encoder, id_map)
        count = min(samples, len(rows))
        positions = [i * (len(rows) - 1) // max(count - 1, 1) for i in range(count)]
        examples = []

        with torch.inference_mode():
            for position in positions:
                user_id, *sequence = rows[position]
                seen = set(sequence[:-1])
                history = sequence[:-1][-20:]

                def infer_once():
                    candidates = [c for c in pipeline._retrieve(history) if c.item_idx not in seen]
                    _, alpha, kappa, _ = pipeline._run_policy(history, None, True)
                    slate, score = pipeline._build_slate(candidates, alpha, 0.0, 10.0)
                    return candidates, alpha, kappa, slate, score

                candidates, alpha, kappa, slate, score = infer_once()
                again = infer_once()
                assert slate == again[3] and alpha == again[1] and score == again[4]
                assert candidates and len(slate) == min(10, len(candidates))
                assert len(set(slate)) == len(slate) and not seen.intersection(slate)
                assert all(item in items for item in slate)
                assert all(math.isfinite(v) for v in (alpha, kappa, score))
                baseline = [c.item_idx for c in candidates[:10]]
                embeddings = retriever.model.item_embeddings.weight
                examples.append({
                    "user_id": user_id,
                    "history_ids": history,
                    "held_out_target": sequence[-1],
                    "alpha": alpha,
                    "learned_kappa_not_used_for_selection": kappa,
                    "candidate_count_after_seen_filter": len(candidates),
                    "icsrec_top_k": baseline,
                    "srs_top_k": slate,
                    "slate_score": score,
                    "icsrec_ild": diversity_score(baseline, embeddings),
                    "srs_ild": diversity_score(slate, embeddings),
                })

        report["datasets"][dataset] = {
            "strict_load": True,
            "all_weights_finite": True,
            "selected_epoch": checkpoint["epoch"],
            "checkpoint_validation_hit": checkpoint["best_hit"],
            "users": len(rows),
            "items": n_items,
            "interactions": sum(len(row) - 1 for row in rows),
            "identity_mapping_only": all(str(k) == str(v) for k, v in id_map.items()),
            "stable_inference_samples": count,
            "examples": examples,
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=10, help="Sample users per dataset")
    parser.add_argument("--output", type=Path, default=BUNDLE / "validation_report.json")
    args = parser.parse_args()
    if not 1 <= args.samples <= 100:
        parser.error("--samples must be between 1 and 100")
    result = validate(args.samples)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"PASS: {result['checksummed_source_files']} checksums; "
          f"{sum(d['stable_inference_samples'] for d in result['datasets'].values())} users; "
          "strict checkpoint load, real retrieval, stable slates, valid IDs, no repeats/seen items.")
