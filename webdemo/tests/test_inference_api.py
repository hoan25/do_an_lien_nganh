"""Check real checkpoint inference, dataset protocol, and request isolation."""
from concurrent.futures import ThreadPoolExecutor
import json
import math

import pytest


def stable_result(response):
    """Exclude only request identity and elapsed wall-clock time."""
    return {key: value for key, value in response.items() if key not in ("request_id", "timing_ms")}


def assert_finite_tree(value):
    if isinstance(value, float):
        assert math.isfinite(value)
    elif isinstance(value, dict):
        for child in value.values():
            assert_finite_tree(child)
    elif isinstance(value, list):
        for child in value:
            assert_finite_tree(child)


def test_dataset_statistics_and_user_pagination(client, data_reference):
    response = client.get("/api/datasets")
    assert response.status_code == 200
    datasets = {item["id"]: item for item in response.json()["datasets"]}
    assert set(datasets) == {"beauty", "sports"}
    for name, expected in data_reference.items():
        info = datasets[name]
        assert info["model_status"] == "ready"
        assert info["model_error"] is None
        assert info["model_version"]
        assert info["users"] == len(expected["sequences"])
        assert info["items"] == expected["items"]
        assert info["interactions"] == expected["interactions"]
        first = client.get("/api/users", params={"dataset": name, "limit": 3}).json()
        assert len(first["items"]) == 3
        assert first["total"] == len(expected["sequences"])
        second = client.get("/api/users", params={
            "dataset": name, "limit": 3, "cursor": first["next_cursor"],
        }).json()
        assert not {x["user_id"] for x in first["items"]} & {x["user_id"] for x in second["items"]}
        for item in first["items"] + second["items"]:
            assert item["history_length"] == len(expected["sequences"][item["user_id"]]) - 1
        random_user = client.get("/api/users", params={"dataset": name, "random": True}).json()
        assert len(random_user["items"]) == 1
        assert random_user["items"][0]["user_id"] in expected["sequences"]
        searched = client.get("/api/users", params={"dataset": name, "q": "123"}).json()
        assert searched["items"]
        assert all("123" in item["user_id"] for item in searched["items"])


@pytest.mark.parametrize("dataset", ["beauty", "sports"])
def test_real_checkpoint_matches_saved_smoke_reference(
    client, make_session, compare, saved_validation, data_reference, dataset,
):
    reference = saved_validation["datasets"][dataset]["examples"][0]
    user_id = str(reference["user_id"])
    sequence = data_reference[dataset]["sequences"][user_id]
    history = client.get(f"/api/users/{user_id}/history", params={"dataset": dataset})
    assert history.status_code == 200
    assert history.json()["history_ids"] == sequence[:-1]
    session = make_session(dataset, user_id)
    assert session["history_ids"] == sequence[:-1]
    assert session["original_history_ids"] == sequence[:-1]
    assert session["added_item_ids"] == []
    result = compare(session)
    assert result["mode"] == "personalized"
    assert result["dataset"] == dataset
    assert result["session_revision"] == session["revision"]
    assert result["history_length_used"] == min(20, len(sequence) - 1)
    assert result["alpha_used"] == pytest.approx(reference["alpha"], abs=1e-6)
    assert result["candidate_count_after_filter"] == reference["candidate_count_after_seen_filter"]
    assert [x["item_id"] for x in result["baseline_items"]] == reference["icsrec_top_k"]
    assert [x["item_id"] for x in result["srs_items"]] == reference["srs_top_k"]
    assert result["baseline_ild"] == pytest.approx(reference["icsrec_ild"], abs=1e-6)
    assert result["srs_ild"] == pytest.approx(reference["srs_ild"], abs=1e-6)
    assert result["slate_score"] == pytest.approx(reference["slate_score"], abs=1e-5)
    repeated = compare(session)
    assert result["request_id"] != repeated["request_id"]
    assert stable_result(result) == stable_result(repeated)
    assert_finite_tree(result)
    assert all(value >= 0 for value in result["timing_ms"].values())


@pytest.mark.parametrize("dataset", ["beauty", "sports"])
def test_full_seen_history_excluded_with_long_history(make_session, compare, data_reference, dataset):
    reference = data_reference[dataset]
    user_id, sequence = max(reference["sequences"].items(), key=lambda pair: len(pair[1]))
    assert len(sequence) > 21
    session = make_session(dataset, user_id)
    assert session["history_ids"] == sequence[:-1]
    result = compare(session, k=20, candidate_count=500)
    assert result["history_length_used"] == 20
    for key in ("baseline_items", "srs_items"):
        ids = [item["item_id"] for item in result[key]]
        assert len(ids) == min(20, result["candidate_count_after_filter"])
        assert len(ids) == len(set(ids))
        assert not set(ids).intersection(sequence[:-1])
        assert all(1 <= item <= reference["items"] for item in ids)
        assert [item["rank"] for item in result[key]] == list(range(1, len(ids) + 1))
    baseline = {item["item_id"] for item in result["baseline_items"]}
    srs = {item["item_id"] for item in result["srs_items"]}
    assert set(result["shared_item_ids"]) == baseline & srs


def test_request_local_alpha_and_k_are_isolated_under_concurrency(make_session, compare):
    first, second = make_session(), make_session()
    auto_before = compare(first)
    options = [
        (first, {"alpha_mode": "manual", "alpha": 0.0, "k": 5}),
        (second, {"alpha_mode": "manual", "alpha": 1.0, "k": 20}),
    ]
    expected = [compare(session, **kwargs) for session, kwargs in options]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(compare, session, **kwargs) for session, kwargs in options * 2]
        concurrent = [future.result(timeout=30) for future in futures]
    for index, result in enumerate(concurrent):
        assert stable_result(result) == stable_result(expected[index % 2])
        assert result["alpha_used"] == options[index % 2][1]["alpha"]
        assert len(result["srs_items"]) == options[index % 2][1]["k"]
    assert stable_result(compare(first)) == stable_result(auto_before)
    relevance_only = expected[1]
    assert [x["relevance"] for x in relevance_only["baseline_items"]] == pytest.approx(
        [x["relevance"] for x in relevance_only["srs_items"]], abs=1e-6,
    )


@pytest.mark.parametrize("dataset", ["beauty", "sports"])
def test_cold_start_uses_train_only_popularity(make_session, compare, data_reference, dataset):
    session = make_session(dataset, None)
    assert session["history_ids"] == []
    result = compare(session, alpha_mode="manual", alpha=0.2)
    assert result["mode"] == "popular"
    assert result["history_length_used"] == 0
    assert result["alpha_used"] is None
    assert result["slate_score"] is None
    counts = data_reference[dataset]["counts"]
    top_counts = sorted(counts.values(), reverse=True)[:10]
    for key in ("baseline_items", "srs_items"):
        rows = result[key]
        assert len(rows) == 10
        assert len({row["item_id"] for row in rows}) == 10
        assert [counts[row["item_id"]] for row in rows] == top_counts
        for row in rows:
            assert row["relevance"] == counts[row["item_id"]]
            assert row["marginal_gain"] is None
            assert row["similarity_penalty"] is None
    assert_finite_tree(result)


def test_kaggle_metrics_and_download_preserve_original_json(client, bundle):
    response = client.get("/api/benchmarks")
    assert response.status_code == 200
    entries = {entry["dataset"]: entry for entry in response.json()["benchmarks"]}
    assert set(entries) == {"beauty", "sports"}
    for dataset, entry in entries.items():
        original = (bundle / "results" / dataset / f"results_{dataset}.json").read_bytes()
        assert entry["source"] == "kaggle_saved"
        assert entry["metrics"] == json.loads(original)
        download = client.get(f"/api/benchmarks/{dataset}/download")
        assert download.status_code == 200
        assert download.content == original
        assert "attachment" in download.headers["content-disposition"]
