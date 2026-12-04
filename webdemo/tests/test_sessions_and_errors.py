"""Exercise session integrity at the HTTP boundary and SQLite transaction races."""
from concurrent.futures import ThreadPoolExecutor
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest


def click_payload(session, result, item=None, method="srs", event_id=None):
    return {
        "event_id": event_id or str(uuid4()),
        "session_id": session["session_id"],
        "request_id": result["request_id"],
        "method": method,
        "item_id": item or result["srs_items"][0]["item_id"],
        "type": "click",
    }


def test_click_is_atomic_idempotent_and_reset_restores_history(client, make_session, compare):
    session = make_session()
    result = compare(session)
    payload = click_payload(session, result)
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda _: client.post("/api/events", json=payload), range(4)))
    assert all(response.status_code == 200 for response in responses), [response.text for response in responses]
    assert sorted(response.json()["duplicate"] for response in responses) == [False, True, True, True]
    current = client.get(f"/api/sessions/{session['session_id']}").json()
    assert current["history_ids"] == session["history_ids"] + [payload["item_id"]]
    assert current["added_item_ids"] == [payload["item_id"]]
    assert current["revision"] == session["revision"] + 1
    new_result = compare(current)
    assert all(payload["item_id"] != row["item_id"] for key in ("baseline_items", "srs_items") for row in new_result[key])
    stale = client.post("/api/events", json={**payload, "event_id": str(uuid4())})
    assert stale.status_code == 409
    different = client.post("/api/events", json={**payload, "item_id": result["srs_items"][1]["item_id"]})
    assert different.status_code == 409
    reset = client.post(f"/api/sessions/{session['session_id']}/reset")
    assert reset.status_code == 200
    reset_session = reset.json()
    assert reset_session["history_ids"] == session["original_history_ids"]
    assert reset_session["added_item_ids"] == []
    assert reset_session["revision"] == current["revision"] + 1
    assert client.post("/api/events", json=click_payload(reset_session, new_result)).status_code == 409
    duplicate = client.post("/api/events", json=payload)
    assert duplicate.status_code == 200
    assert duplicate.json()["duplicate"] is True
    assert duplicate.json()["session"]["history_ids"] == session["history_ids"]


def test_events_validate_membership_method_and_session(client, make_session, compare):
    session = make_session()
    result = compare(session, alpha_mode="manual", alpha=0.0)
    baseline_ids = {row["item_id"] for row in result["baseline_items"]}
    srs_ids = {row["item_id"] for row in result["srs_items"]}
    unknown_item = next(item for item in range(1, 12102) if item not in baseline_ids | srs_ids)
    assert client.post("/api/events", json=click_payload(session, result, unknown_item)).status_code == 422
    only_srs = srs_ids - baseline_ids
    assert only_srs, "The diversity-only sample should differ from the ICSRec top 10."
    assert client.post("/api/events", json=click_payload(session, result, min(only_srs), method="icsrec")).status_code == 422
    unrelated = make_session("sports")
    assert client.post("/api/events", json=click_payload(unrelated, result)).status_code == 404
    payload = {**click_payload(session, result), "request_id": "unknown-impression"}
    assert client.post("/api/events", json=payload).status_code == 404
    unchanged = client.get(f"/api/sessions/{session['session_id']}").json()
    assert unchanged == session


@pytest.mark.parametrize("options", [
    {"k": 0}, {"k": 7}, {"k": 21},
    {"alpha_mode": "manual"},
    {"alpha_mode": "manual", "alpha": -0.1},
    {"alpha_mode": "manual", "alpha": 1.1},
    {"alpha_mode": "manual", "alpha": "NaN"},
    {"alpha_mode": "unknown"},
    {"candidate_count": 19}, {"candidate_count": 501}, {"candidate_count": 20.5},
    {"history_ids": [1, 2, 3]},
])
def test_compare_rejects_invalid_parameters(client, make_session, options):
    session = make_session()
    response = client.post("/api/recommendations/compare", json={
        "session_id": session["session_id"], "k": 10, "alpha_mode": "auto", **options,
    })
    assert response.status_code == 422, response.text


@pytest.mark.parametrize("payload", [
    {"dataset": "other", "user_id": "1"},
    {"dataset": "beauty", "user_id": ""},
    {"dataset": "beauty", "user_id": "1", "history_ids": [1, 2]},
])
def test_session_rejects_unknown_fields_and_invalid_values(client, payload):
    assert client.post("/api/sessions", json=payload).status_code == 422


def test_missing_resources_and_invalid_item_ids(client, make_session, compare):
    assert client.post("/api/sessions", json={"dataset": "beauty", "user_id": "999999999"}).status_code == 404
    assert client.get("/api/users/999999999/history", params={"dataset": "beauty"}).status_code == 404
    assert client.get("/api/sessions/no-session").status_code == 404
    assert client.post("/api/sessions/no-session/reset").status_code == 404
    assert client.post("/api/recommendations/compare", json={"session_id": "no-session"}).status_code == 404
    assert client.get("/api/users", params={"dataset": "other"}).status_code == 422
    assert client.get("/api/users", params={"dataset": "beauty", "cursor": -1}).status_code == 422
    session = make_session()
    result = compare(session)
    valid_payload = click_payload(session, result)
    for item_id in (0, -1, 1.5, "12", True):
        response = client.post("/api/events", json={**valid_payload, "item_id": item_id})
        assert response.status_code == 422, response.text
    assert client.post("/api/events", json={**valid_payload, "item_id": 999999999}).status_code == 422


def test_missing_checkpoints_keep_server_available_with_clear_503(bundle, tmp_path):
    from webdemo.backend.app import create_app

    missing_bundle = tmp_path / "without-models"
    shutil.copytree(bundle / "data", missing_bundle / "data")
    shutil.copytree(bundle / "results", missing_bundle / "results")
    with TestClient(create_app(bundle_root=missing_bundle, database_path=tmp_path / "missing.sqlite3")) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "degraded"
        assert all(info["model_status"] == "error" and info["model_error"] for info in health.json()["datasets"])
        session_response = client.post("/api/sessions", json={"dataset": "beauty", "user_id": "1"})
        assert session_response.status_code in (200, 201)
        session = session_response.json()
        assert session["history_ids"]
        response = client.post("/api/recommendations/compare", json={"session_id": session["session_id"]})
        assert response.status_code == 503
        assert isinstance(response.json()["detail"], str)
        assert response.json()["detail"]
