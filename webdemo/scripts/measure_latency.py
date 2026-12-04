"""Measure the running local API with real models; not an accuracy benchmark."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics
import time
import urllib.request


def request(base, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)


def percentile(values, p):
    ordered = sorted(values)
    index = (len(ordered) - 1) * p
    lo = int(index)
    return ordered[lo] + (ordered[min(lo + 1, len(ordered) - 1)] - ordered[lo]) * (index - lo)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=12)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "runtime/latency.json")
    args = parser.parse_args()
    if not 2 <= args.requests <= 100:
        parser.error("--requests must be 2..100 per dataset")
    report = {"scenario": "One client, sequential requests, CPU, k=10, candidates=200, after warm-up", "datasets": {}}
    for dataset in ("beauty", "sports"):
        sessions = [request(args.url, "/api/sessions", {"dataset": dataset, "user_id": str(i)})
                    for i in range(1, args.requests + 1)]
        request(args.url, "/api/recommendations/compare", {"session_id": sessions[0]["session_id"], "k": 10})
        timings, backend = [], []
        for session in sessions:
            started = time.perf_counter()
            result = request(args.url, "/api/recommendations/compare", {"session_id": session["session_id"], "k": 10})
            timings.append((time.perf_counter() - started) * 1000)
            backend.append(result["timing_ms"]["total"])
            assert len(result["srs_items"]) == 10
        report["datasets"][dataset] = {
            "requests": len(timings), "model_version": result["model_version"],
            "http_p50_ms": statistics.median(timings), "http_p95_ms": percentile(timings, .95),
            "http_max_ms": max(timings), "backend_p50_ms": statistics.median(backend),
            "samples_ms": timings,
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
