"""End-to-end browser checks against the running real local backend.

Requires the optional playwright package and an installed Chrome/Edge browser.
Run only against a QA database: these checks create sessions and click events.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError, expect, sync_playwright


def browser_path():
    for variable, suffix in (
        ("PROGRAMFILES", "Google/Chrome/Application/chrome.exe"),
        ("PROGRAMFILES(X86)", "Microsoft/Edge/Application/msedge.exe"),
    ):
        path = Path(os.environ.get(variable, "")) / suffix
        if path.is_file():
            return str(path)
    raise RuntimeError("Pass --browser with an installed Chrome or Edge executable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--browser")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parents[1] / "runtime/browser")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "report.json").unlink(missing_ok=True)
    checks, errors = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.browser or browser_path(), headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1050}, device_scale_factor=1)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until="networkidle")
        expect(page.get_by_test_id("nav-playground")).to_be_visible()
        page.screenshot(path=str(args.output_dir / "overview-desktop.png"), full_page=True)
        checks.append("overview loads with real backend")
        page.get_by_test_id("nav-playground").click()
        expect(page.get_by_test_id("dataset-select")).to_be_visible()

        def open_users():
            if not page.get_by_test_id("user-select").is_visible():
                page.get_by_test_id("user-picker-toggle").click()

        def open_session_menu():
            if not page.get_by_test_id("reset-session").is_visible():
                page.get_by_test_id("session-menu-toggle").click()

        def compare():
            with page.expect_response(lambda response: "/api/recommendations/compare" in response.url
                                      and response.request.method == "POST") as response:
                page.get_by_test_id("compare").click()
            actual = response.value
            assert actual.status == 200, actual.text()
            result = actual.json()
            expect(page.get_by_test_id("srs-list")).to_be_visible()
            return result

        open_users()
        page.get_by_test_id("user-select").select_option("1")
        expect(page.get_by_test_id("compare")).to_be_enabled()
        result = compare()
        assert result["dataset"] == "beauty" and result["mode"] == "personalized"
        assert len(result["srs_items"]) == 10
        page.screenshot(path=str(args.output_dir / "playground-desktop.png"), full_page=True)
        checks.append("Beauty real recommendations render")

        page.get_by_test_id("recommendation-settings").locator("summary").first.click()
        page.get_by_test_id("alpha-manual").click()
        slider = page.get_by_test_id("alpha-slider")
        slider.focus()
        slider.press("Home")
        for _ in range(35):
            slider.press("ArrowRight")
        manual = compare()
        assert abs(manual["alpha_used"] - 0.35) < 1e-6
        checks.append("manual alpha reaches inference through UI")

        selected = manual["srs_items"][0]["item_id"]
        with page.expect_response(lambda response: response.url.endswith("/api/events")) as event:
            page.get_by_test_id(f"add-item-srs-{selected}").click()
        assert event.value.status == 200
        updated = event.value.json()["session"]
        assert updated["history_ids"][-1] == selected
        expect(page.get_by_test_id("compare")).to_be_enabled()
        checks.append("click appends item in the server session")

        open_session_menu()
        with page.expect_response(lambda response: "/reset" in response.url) as reset:
            page.get_by_test_id("reset-session").click()
        restored = reset.value.json()
        assert restored["history_ids"] == restored["original_history_ids"]
        checks.append("reset restores original history")

        open_users()
        with page.expect_response(lambda response: "/api/users?" in response.url) as next_users:
            page.get_by_role("button", name="Trang người dùng tiếp", exact=True).click()
        assert next_users.value.json()["items"][0]["user_id"] == "21"
        checks.append("user pagination loads the next server page")

        # Inject a transport error only; all successful data and recommendations
        # in this script continue to come from the real backend.
        page.route("**/api/users?**", lambda route: route.fulfill(
            status=503, content_type="application/json",
            body=json.dumps({"detail": "QA: danh sách người dùng tạm thời không tải được"})), times=1)
        page.get_by_test_id("user-search").fill("123")
        expect(page.get_by_role("button", name="Thử tải người dùng")).to_be_visible()
        with page.expect_response(lambda response: "/api/users?" in response.url) as retried_users:
            page.get_by_role("button", name="Thử tải người dùng").click()
        found = retried_users.value.json()["items"]
        assert found and all("123" in user["user_id"] for user in found)
        expect(page.get_by_role("button", name="Thử tải người dùng")).to_have_count(0)
        page.get_by_test_id("user-select").select_option(found[0]["user_id"])
        expect(page.get_by_test_id("compare")).to_be_enabled()
        checks.append("user search and user-list error retry work")

        open_users()
        with page.expect_response(lambda response: response.url.endswith("/api/sessions")
                                  and response.request.method == "POST") as random_session:
            page.get_by_test_id("random-user").click()
        assert random_session.value.json()["user_id"] is not None
        expect(page.get_by_test_id("compare")).to_be_enabled()
        for size in (5, 20):
            page.get_by_test_id("slate-size").select_option(str(size))
            sized = compare()
            assert sized["k"] == size and len(sized["srs_items"]) == size
        page.get_by_test_id("slate-size").select_option("10")
        checks.append("random user and top-5/top-20 options reach real inference")

        page.get_by_test_id("dataset-select").select_option("sports")
        open_users()
        expect(page.get_by_test_id("user-select")).to_be_enabled()
        page.get_by_test_id("user-select").select_option("1")
        expect(page.get_by_test_id("compare")).to_be_enabled()
        sports = compare()
        assert sports["dataset"] == "sports"
        checks.append("Sports real recommendations render")

        # Hold a genuine Sports response until the user has switched to Beauty.
        # This exercises cancellation/generation checks with a late response.
        held = []

        def hold_response(route):
            response = route.fetch()
            assert response.status == 200
            held.append((route, response))

        page.route("**/api/recommendations/compare", hold_response, times=1)
        page.get_by_test_id("compare").click()
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        assert held, "Did not intercept the in-flight comparison"
        expect(page.get_by_test_id("compare")).to_be_disabled()
        page.get_by_test_id("dataset-select").select_option("beauty")
        expect(page.get_by_test_id("compare")).to_be_enabled()
        for route, response in held:
            try:
                route.fulfill(response=response)
            except PlaywrightError as error:
                # AbortController may already have cancelled the old request.
                if not any(word in str(error).lower() for word in ("invalid interception", "cancel", "closed")):
                    raise
        page.wait_for_timeout(150)
        expect(page.get_by_test_id("srs-list")).to_have_count(0)
        fresh = compare()
        assert fresh["dataset"] == "beauty" and fresh["session_id"] != sports["session_id"]
        expect(page.get_by_test_id("dataset-select")).to_have_value("beauty")
        checks.append("late Sports response cannot overwrite the new Beauty session")

        open_session_menu()
        page.get_by_test_id("cold-start").click()
        expect(page.get_by_test_id("compare")).to_be_enabled()
        cold = compare()
        assert cold["mode"] == "popular" and cold["alpha_used"] is None
        checks.append("cold start is labelled and served as popularity")

        page.get_by_test_id("nav-benchmarks").click()
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(args.output_dir / "benchmarks-desktop.png"), full_page=True)
        checks.append("saved benchmarks page loads")
        with page.expect_download() as download:
            page.get_by_role("link", name="Tải JSON gốc").first.click()
        downloaded = json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
        original = next((Path(__file__).resolve().parents[1] / "results/beauty").glob("*.json"))
        assert downloaded == json.loads(original.read_text(encoding="utf-8"))
        checks.append("benchmark download matches saved Beauty JSON")
        page.get_by_test_id("nav-methodology").click()
        page.screenshot(path=str(args.output_dir / "methodology-desktop.png"), full_page=True)
        checks.append("methodology page loads")

        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_test_id("nav-playground").click()
        expect(page.get_by_test_id("dataset-select")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Horizontal overflow on mobile"
        page.screenshot(path=str(args.output_dir / "playground-mobile.png"), full_page=True)
        checks.append("mobile playground has no horizontal page overflow")
        for destination in ("overview", "benchmarks", "methodology"):
            page.get_by_test_id(f"nav-{destination}").click()
            page.wait_for_load_state("networkidle")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), destination
            page.screenshot(path=str(args.output_dir / f"{destination}-mobile.png"), full_page=True)
        checks.append("all other mobile pages have no horizontal page overflow")

        # Render the model-unavailable contract without moving real checkpoints.
        # The backend's actual missing-checkpoint path is covered by pytest.
        def unavailable_model(route):
            response = route.fetch()
            payload = response.json()
            payload["datasets"][0].update(model_status="error", model_error="QA: Thiếu checkpoint Beauty")
            route.fulfill(response=response, json=payload)

        failed_model = browser.new_page(viewport={"width": 1440, "height": 1050})
        failed_model.on("pageerror", lambda error: errors.append(str(error)))
        failed_model.route("**/api/datasets", unavailable_model)
        failed_model.goto(args.url, wait_until="networkidle")
        expect(failed_model.get_by_role('alert').filter(has_text="QA: Thiếu checkpoint Beauty").first).to_be_visible()
        failed_model.get_by_test_id("nav-playground").click()
        expect(failed_model.get_by_test_id("compare")).to_be_disabled()
        expect(failed_model.get_by_test_id("srs-list")).to_have_count(0)
        failed_model.screenshot(path=str(args.output_dir / "model-unavailable-desktop.png"), full_page=True)
        failed_model.close()
        checks.append("model-unavailable UI shows error and disables recommendations")
        assert not errors, errors
        browser.close()

    report = {"status": "passed", "completed_at": datetime.now(timezone.utc).isoformat(),
              "checks": checks, "page_errors": errors}
    (args.output_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
