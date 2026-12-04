"""Supplementary failure-path checks; no screenshots mixed with report figures."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from browser_smoke import browser_path

out = Path('webdemo/runtime/report-evidence/2026-11-12_b66cdd')
checks = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=browser_path(), headless=True)
    page = browser.new_page()
    page.route('**/*', lambda route: route.abort() if route.request.resource_type == 'image' else route.continue_())
    page.goto('http://127.0.0.1:8001')
    expect(page.get_by_test_id('compare')).to_be_enabled()
    page.get_by_test_id('interaction-search').locator('summary').first.click()
    page.get_by_test_id('product-query').fill('no-item-report-20261112')
    page.get_by_test_id('product-query').press('Enter')
    expect(page.get_by_test_id('product-results').locator('article')).to_have_count(0)
    expect(page.locator('.product-search .empty-state')).to_be_visible()
    checks.append('P11: empty search shows empty state')
    page.get_by_test_id('refresh-products').click()
    expect(page.get_by_test_id('product-results').locator('.product-image > span').first).to_be_visible()
    checks.append('P11: failed external images use fallback')
    page.route('**/api/products/search', lambda route: route.fulfill(status=503, json={'detail':'QA temporary search failure'}), times=1)
    page.get_by_test_id('product-query').fill('OPI')
    page.get_by_test_id('product-query').press('Enter')
    expect(page.locator('.product-search .error-banner')).to_be_visible()
    page.locator('.product-search .error-banner button').click()
    expect(page.locator('.product-search .error-banner')).to_have_count(0)
    checks.append('P12: failed search retries successfully')
    page.route('**/api/recommendations/compare', lambda route: route.fulfill(status=429, json={'detail':'QA inference busy'}), times=1)
    page.get_by_test_id('compare').click()
    expect(page.get_by_test_id('srs-list')).to_be_visible(timeout=15000)
    checks.append('P12: temporary inference busy automatically retries')
    browser.close()
(out/'qa-extra.json').write_text(json.dumps({'checks':checks,'status':'passed'},indent=2),encoding='utf-8')
print('4 supplementary checks passed')
