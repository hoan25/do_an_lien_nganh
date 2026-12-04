"""Integration fixtures use the real, immutable Beauty/Sports model bundle."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

PROJECT = Path(__file__).resolve().parents[2]
BUNDLE = PROJECT / "webdemo"
sys.path.insert(0, str(PROJECT))


@pytest.fixture(scope="session")
def bundle():
    return BUNDLE


@pytest.fixture(scope="session")
def data_reference(bundle):
    result = {}
    for dataset, filename in (("beauty", "Beauty.txt"), ("sports", "Sports_and_Outdoors.txt")):
        sequences = {}
        for line in (bundle / "data" / filename).read_text(encoding="utf-8").splitlines():
            user_id, *items = line.split()
            sequences[user_id] = list(map(int, items))
        counts = Counter(item for sequence in sequences.values() for item in sequence[:-2])
        result[dataset] = {
            "sequences": sequences,
            "counts": counts,
            "items": max(item for sequence in sequences.values() for item in sequence),
            "interactions": sum(map(len, sequences.values())),
        }
    return result


@pytest.fixture(scope="session")
def saved_validation(bundle):
    return json.loads((bundle / "validation_report.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def client(bundle, tmp_path_factory):
    from webdemo.backend.app import create_app

    database = tmp_path_factory.mktemp("srs-api") / "test.sqlite3"
    # Exercise genuinely simultaneous requests; the deployed default stays one slot.
    with pytest.MonkeyPatch.context() as environment:
        environment.setenv("SRS_INFERENCE_SLOTS", "4")
        app = create_app(bundle_root=bundle, database_path=database)
    with TestClient(app) as active:
        health = active.get("/api/health")
        assert health.status_code == 200, health.text
        assert health.json()["status"] == "ok", health.text
        yield active


@pytest.fixture
def make_session(client):
    def create(dataset="beauty", user_id="1"):
        response = client.post("/api/sessions", json={"dataset": dataset, "user_id": user_id})
        assert response.status_code in (200, 201), response.text
        return response.json()
    return create


@pytest.fixture
def compare(client):
    def run(session, **options):
        response = client.post("/api/recommendations/compare", json={
            "session_id": session["session_id"], "k": 10, "alpha_mode": "auto", **options,
        })
        assert response.status_code == 200, response.text
        return response.json()
    return run
