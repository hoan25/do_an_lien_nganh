"""Small, explicit configuration surface; relative paths resolve from the bundle."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    bundle_root: Path
    database_path: Path
    inference_slots: int = 1
    torch_threads: int = 2
    cors_origins: tuple[str, ...] = ("http://127.0.0.1:5173", "http://localhost:5173")


def settings_for(bundle_root=None, database_path=None) -> Settings:
    default_root = Path(__file__).resolve().parents[1]
    root = Path(bundle_root or os.getenv("SRS_BUNDLE_ROOT") or default_root).resolve()
    values = {}
    env_path = root / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip("\"'")

    def get(key, default):
        return os.getenv(key, values.get(key, default))

    db = Path(database_path or get("SRS_DATABASE_PATH", "runtime/demo.sqlite3"))
    if not db.is_absolute():
        db = root / db
    slots = int(get("SRS_INFERENCE_SLOTS", "1"))
    threads = int(get("SRS_TORCH_THREADS", "2"))
    if not 1 <= slots <= 4 or not 1 <= threads <= 16:
        raise ValueError("SRS_INFERENCE_SLOTS must be 1..4; SRS_TORCH_THREADS must be 1..16")
    origins = tuple(x.strip() for x in get(
        "SRS_CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173"
    ).split(",") if x.strip())
    return Settings(root, db.resolve(), slots, threads, origins)
