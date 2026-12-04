"""New history-first flow smoke test, real models on isolated QA port 8001."""
import json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from browser_smoke import browser_path

root = Path(__file__).resolve().parents[1]
output = root / 'runtime/paper-flow-browser'
output.mkdir(parents=True, exist_ok=True)
checks, errors, evidence = [], [], {}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=browser_path(), headless=True)
    for dataset in ['beauty', 'sports']:
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        calls = []
        page.on('request', lambda r: calls.append(r.post_data_json) if r.url.endswith('/recommendations/compare') else None)
        page.goto('http://127.0.0.1:8001')
        page.get_by_test_id('dataset-select').select_option(dataset)
        expect(page.get_by_test_id('compare')).to_be_enabled()
        page.get_by_test_id('user-picker-toggle').click()
        expect(page.get_by_test_id('user-select')).to_be_enabled()
        page.get_by_test_id('user-select').select_option('2')
        expect(page.get_by_test_id('compare')).to_be_enabled()
        assert not calls
        expect(page.get_by_test_id('product-query')).not_to_be_visible()
        expect(page.get_by_test_id('srs-list')).to_have_count(0)
        checks.append(f'{dataset}: history first, no inference before explicit action')
        with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
            page.get_by_test_id('compare').click()
        assert response.value.status == 200
        before = response.value.json()
        expect(page.get_by_test_id('baseline-list')).to_be_visible()
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        expect(page.get_by_test_id('comparison-metrics')).to_have_count(0)
        catalog = json.loads((root / f'data/{dataset}_items_metadata.json').read_text(encoding='utf-8'))
        for method, key in [('baseline-list', 'baseline_items'), ('srs-list', 'srs_items')]:
            for item in before[key]:
                expect(page.get_by_test_id(method).get_by_role('heading', name=catalog[str(item['item_id'])]['title'], exact=True)).to_be_visible()
        page.get_by_test_id('metrics-toggle').click()
        expect(page.locator('.metrics-table')).to_be_visible()
        page.get_by_test_id('metrics-toggle').click()
        assert len(calls) == 1
        checks.append(f'{dataset}: both actual slates, original titles and on-demand metrics')
        session = page.request.get(f'http://127.0.0.1:8001/api/sessions/{before["session_id"]}').json()
        rows = [row for row in catalog.values() if row['item_id'] not in session['history_ids']][:2]
        slate_text = page.get_by_test_id('srs-list').inner_text()
        page.get_by_test_id('interaction-search').locator('summary').first.click()
        def visible_ids():
            return page.get_by_test_id('product-results').locator('button[data-testid^="add-search-"]').evaluate_all('(nodes) => nodes.map(n => n.dataset.testid)')
        expect(page.get_by_test_id('refresh-products')).to_be_enabled()
        for _ in range(2):
            old_ids = visible_ids()
            with page.expect_response(lambda r: r.url.endswith('/products/search')) as refreshed:
                page.get_by_test_id('refresh-products').click()
            assert refreshed.value.status == 200
            expect(page.get_by_test_id('refresh-products')).to_be_enabled()
            assert not set(old_ids) & set(visible_ids())
            assert refreshed.value.request.post_data_json['record_history'] is False
            assert len(calls) == 1
            assert page.get_by_test_id('srs-list').inner_text() == slate_text
        checks.append(f'{dataset}: refresh shows distinct product groups without inference or keyword logging')
        for row in rows:
            page.get_by_test_id('product-query').fill(row['asin'])
            with page.expect_response(lambda r: r.url.endswith('/products/search')) as searched:
                page.get_by_test_id('product-query').press('Enter')
            assert searched.value.status == 200
            expect(page.get_by_test_id('product-results').get_by_role('heading', name=row['title'], exact=True)).to_be_visible()
            assert len(calls) == 1
            assert page.get_by_test_id('srs-list').inner_text() == slate_text
            unchanged = page.request.get(f'http://127.0.0.1:8001/api/sessions/{before["session_id"]}').json()
            assert unchanged['history_ids'] == session['history_ids'] and unchanged['revision'] == session['revision']
        checks.append(f'{dataset}: two different searches change only catalog, no inference or history mutation')
        history_url = f'http://127.0.0.1:8001/api/sessions/{before["session_id"]}/search-history'
        keywords_before = page.request.get(history_url).json()
        with page.expect_response(lambda r: r.url.endswith('/products/search')) as refreshed:
            page.get_by_test_id('refresh-products').click()
        assert refreshed.value.json()['query'] == ''
        expect(page.get_by_test_id('product-query')).to_have_value('')
        assert page.request.get(history_url).json() == keywords_before
        assert len(calls) == 1
        # Return to the chosen ASIN to continue the existing click checks.
        page.get_by_test_id('product-query').fill(rows[-1]['asin'])
        page.get_by_test_id('product-query').press('Enter')
        expect(page.get_by_test_id(f'add-search-{rows[-1]["item_id"]}')).to_be_enabled()
        checks.append(f'{dataset}: refresh clears keyword filter and preserves saved searches')
        with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
            page.get_by_test_id(f'add-search-{rows[-1]["item_id"]}').click()
        after = response.value.json()
        assert response.value.status == 200 and len(calls) == 2
        assert after['session_revision'] == before['session_revision'] + 1
        updated = page.request.get(f'http://127.0.0.1:8001/api/sessions/{before["session_id"]}').json()
        assert updated['history_ids'] == session['history_ids'] + [rows[-1]['item_id']]
        for key in ['baseline_items', 'srs_items']:
            assert rows[-1]['item_id'] not in [item['item_id'] for item in after[key]]
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        checks.append(f'{dataset}: click appends once, updates revision and recomputes both lists')
        pair = page.get_by_test_id('before-after')
        pair.locator('summary').first.click()
        for method, key in [('icsrec', 'baseline_items'), ('srs', 'srs_items')]:
            for side, data in [('before', before), ('after', after)]:
                ids = page.get_by_test_id(f'{method}-{side}').locator('li').evaluate_all('(nodes) => nodes.map(n => Number(n.dataset.itemId))')
                assert ids == [item['item_id'] for item in data[key]]
        page.get_by_test_id('before-after-metrics').locator('summary').click()
        expect(pair).to_contain_text(before['request_id'])
        expect(pair).to_contain_text(after['request_id'])
        assert len(calls) == 2
        pair.screenshot(path=str(output / f'{dataset}-before-after.png'))
        checks.append(f'{dataset}: immutable before/after lists match both real API responses; toggle makes no inference')
        page.get_by_test_id('interaction-search').locator('summary').first.click()
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=str(output / f'{dataset}-desktop.png'))
        page.set_viewport_size({'width': 390, 'height': 844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / f'{dataset}-mobile.png'))
        page.get_by_test_id('session-menu-toggle').click()
        page.get_by_test_id('reset-session').click()
        expect(page.get_by_test_id('compare')).to_be_enabled()
        expect(page.get_by_test_id('srs-list')).to_have_count(0)
        expect(page.get_by_test_id('before-after')).to_have_count(0)
        reset = page.request.get(f'http://127.0.0.1:8001/api/sessions/{before["session_id"]}').json()
        assert reset['history_ids'] == session['original_history_ids']
        page.get_by_test_id('user-picker-toggle').click()
        page.get_by_test_id('user-select').select_option('3')
        expect(page.get_by_test_id('compare')).to_be_enabled()
        expect(page.get_by_test_id('srs-list')).to_have_count(0)
        assert len(calls) == 2
        checks.append(f'{dataset}: mobile, reset and user switch preserve explicit inference flow')
        evidence[dataset] = {'before': before, 'after': after, 'history_before': session, 'history_after': updated, 'selected': rows[-1]}
        context.close()
    browser.close()
assert not errors, errors
(output / 'report.json').write_text(json.dumps({'completed_at': datetime.now(timezone.utc).isoformat(), 'checks': checks, 'errors': errors, 'evidence': evidence}, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'{len(checks)} groups passed; no JavaScript errors')
