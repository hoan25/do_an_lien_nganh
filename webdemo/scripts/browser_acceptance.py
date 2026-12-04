"""Acceptance for search -> real comparison, isolated QA server only."""
import json
import argparse
import random
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from browser_smoke import browser_path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--dataset', choices=['beauty', 'sports'], default='beauty')
args = parser.parse_args()
output = root / ('runtime/acceptance-browser' if args.dataset == 'beauty' else 'runtime/sports-browser')
output.mkdir(parents=True, exist_ok=True)
catalog = json.loads((root / f'data/{args.dataset}_items_metadata.json').read_text(encoding='utf-8'))
checks, errors = [], []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=browser_path(), headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:8001')
    if args.dataset != 'beauty':
        page.get_by_test_id('dataset-select').select_option(args.dataset)
    expect(page.get_by_test_id('product-query')).to_be_visible()
    expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
    checks.append('demo opens directly; current backend accepts record_history')
    page.get_by_test_id('user-picker-toggle').click()
    expect(page.get_by_test_id('user-select')).to_be_enabled()
    page.get_by_test_id('user-select').select_option('2')
    expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
    row = random.Random(20261111).choice([v for v in catalog.values() if len(v['title']) < 150])
    page.get_by_test_id('product-query').fill(row['title'])
    with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
        page.get_by_test_id('product-query').press('Enter')
    assert response.value.status == 200
    first = response.value.json()
    assert first['dataset'] == args.dataset
    expect(page.get_by_test_id('baseline-list')).to_be_visible()
    expect(page.get_by_test_id('srs-list')).to_be_visible()
    expect(page.get_by_test_id('product-results').get_by_role('heading', name=row['title'], exact=True)).to_be_visible()
    for method, key in [('baseline-list', 'baseline_items'), ('srs-list', 'srs_items')]:
        for item in first[key]:
            expect(page.get_by_test_id(method).get_by_role('heading', name=catalog[str(item['item_id'])]['title'], exact=True)).to_be_visible()
    expect(page.get_by_test_id('metrics-toggle')).to_have_attribute('aria-expanded', 'false')
    expect(page.get_by_test_id('comparison-metrics')).to_have_count(0)
    assert page.get_by_test_id('baseline-list').get_by_test_id('item-card').count() == len(first['baseline_items'])
    checks.append('random exact dataset title triggers both final lists; metrics hidden')
    page.get_by_test_id('metrics-toggle').click()
    expect(page.locator('.metrics-table')).to_be_visible()
    expect(page.get_by_test_id('comparison-metrics')).to_be_visible()
    page.get_by_test_id('metrics-toggle').click()
    expect(page.locator('.metrics-table')).to_have_count(0)
    checks.append('metrics toggle opens and closes real comparison table')
    with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
        page.get_by_test_id(f"add-search-{row['item_id']}").click()
    second = response.value.json()
    assert second['session_revision'] == first['session_revision'] + 1
    assert row['item_id'] not in [i['item_id'] for i in second['srs_items']]
    expect(page.get_by_test_id('srs-list')).to_be_visible()
    checks.append('selecting matched product updates history and both slates at new revision')
    page.get_by_test_id('history-toggle').click()
    expect(page.get_by_test_id('history').get_by_text(row['title'], exact=True)).to_be_visible()
    page.get_by_test_id('history-toggle').click()
    expect(page.locator('.search-history-chips')).to_contain_text(row['title'])
    checks.append('original title appears in interaction history and search query history')
    page.get_by_test_id('recommendation-result').scroll_into_view_if_needed()
    page.screenshot(path=str(output / 'comparison-desktop.png'))
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=str(output / 'desktop.png'), full_page=True)
    page.set_viewport_size({'width': 390, 'height': 844})
    page.evaluate('window.scrollTo(0,0)')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(output / 'mobile.png'), full_page=True)
    checks.append('desktop and mobile have no horizontal overflow')
    page.get_by_test_id('user-picker-toggle').click()
    page.get_by_test_id('user-select').select_option('3')
    expect(page.get_by_test_id('srs-list')).to_have_count(0)
    expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
    page.get_by_test_id('product-query').fill('no-such-item-20261111')
    with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
        page.get_by_test_id('product-search-submit').click()
    assert response.value.status == 200
    expect(page.get_by_test_id('product-results').locator('article')).to_have_count(0)
    expect(page.get_by_test_id('srs-list')).to_be_visible()
    checks.append('user switch clears stale lists; empty search remains distinct from history recommendations')
    assert not errors, errors
    browser.close()
(output / 'report.json').write_text(json.dumps({'checks': checks, 'errors': errors, 'sample': row, 'first_request': first, 'after_click': second}, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'{len(checks)} acceptance groups passed; sample ASIN: {row["asin"]}')
