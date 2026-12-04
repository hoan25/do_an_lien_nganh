"""Acceptance checks for the compact product-first UI against real models."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from browser_smoke import browser_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = root / 'runtime/ux-browser'
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((root / 'data/beauty_items_metadata.json').read_text(encoding='utf-8'))
    checks, errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_path(), headless=True)
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until='domcontentloaded')
        page.get_by_test_id('nav-playground').click()
        expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
        search_y = page.get_by_test_id('product-query').bounding_box()['y']
        assert search_y < 500, search_y
        assert page.get_by_test_id('recommendation-settings').get_attribute('open') is None
        expect(page.get_by_test_id('alpha-manual')).not_to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / 'after-mobile.png'), full_page=True)
        checks.append('mobile search appears within first viewport; settings and full history are collapsed')

        def search(query):
            expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
            page.get_by_test_id('product-query').fill(query)
            with page.expect_response(lambda r: r.url.endswith('/api/products/search')) as response:
                page.get_by_test_id('product-query').press('Enter')
            assert response.value.status == 200, response.value.text()
            expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
            return response.value.json()

        selected = search(metadata['5']['asin'])
        assert [item['item_id'] for item in selected['items']] == [5]
        button = page.get_by_test_id('add-search-5')
        button.scroll_into_view_if_needed()
        scroll_before = page.evaluate('scrollY')
        with page.expect_response(lambda r: r.url.endswith('/api/recommendations/compare')) as generated:
            button.focus()
            button.press('Enter')
        result = generated.value.json()
        assert result['dataset'] == 'beauty' and result['mode'] == 'personalized'
        expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        expect(page.get_by_test_id('baseline-list')).to_have_count(0)
        expect(page.get_by_test_id('comparison-metrics')).to_have_count(0)
        expect(page.get_by_test_id('add-search-5')).to_be_disabled()
        assert abs(page.evaluate('scrollY') - scroll_before) < 150
        expect(page.locator('.selection-notice')).to_contain_text('Đã chọn sản phẩm. Gợi ý đã được cập nhật.')
        checks.append('keyboard search and selection update real SRS only, preserve search grid and scroll position')

        page.get_by_test_id('comparison-toggle').focus()
        page.get_by_test_id('comparison-toggle').press('Enter')
        expect(page.get_by_test_id('baseline-list')).to_be_visible()
        expect(page.get_by_test_id('comparison-metrics')).to_be_visible()
        page.get_by_test_id('recommendation-settings').locator('summary').first.click()
        page.get_by_test_id('alpha-manual').click()
        slider = page.get_by_test_id('alpha-slider')
        slider.focus(); slider.press('Home')
        for _ in range(25): slider.press('ArrowRight')
        with page.expect_response(lambda r: r.url.endswith('/api/recommendations/compare')) as adjusted:
            page.get_by_test_id('compare').click()
        assert abs(adjusted.value.json()['alpha_used'] - .25) < 1e-6
        page.get_by_test_id('recommendation-settings').locator('summary').first.click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / 'compare-mobile.png'), full_page=True)
        page.set_viewport_size({'width': 1440, 'height': 1000})
        page.get_by_test_id('recommendation-result').scroll_into_view_if_needed()
        page.screenshot(path=str(output / 'compare-desktop.png'), full_page=True)
        checks.append('mobile and desktop comparison expose both methods and actual manual alpha')

        page.get_by_test_id('session-menu-toggle').click()
        with page.expect_response(lambda r: '/reset' in r.url) as reset:
            page.get_by_test_id('reset-session').click()
        restored = reset.value.json()
        assert restored['history_ids'] == restored['original_history_ids']
        expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
        history_url = f"{args.url}/api/sessions/{restored['session_id']}/search-history"
        history = page.request.get(history_url).json()['items']
        assert [entry['query'] for entry in history] == [metadata['5']['asin']]
        checks.append('automatic search refresh and interaction reset do not add or erase search keywords')

        for query in ['OPI', 'cream', 'skin', 'nail', 'lip', 'soap']:
            search(query)
        expect(page.locator('.search-history-chips button')).to_have_count(5)
        page.get_by_test_id('search-history-toggle').focus()
        page.get_by_test_id('search-history-toggle').press('Enter')
        expect(page.locator('.search-history-all li')).to_have_count(7)
        page.get_by_test_id('clear-search-history').click()
        expect(page.locator('.search-history-chips button')).to_have_count(0)
        assert page.request.get(f"{args.url}/api/sessions/{restored['session_id']}").json()['history_ids'] == restored['history_ids']
        checks.append('five recent keywords expand via keyboard; clearing search history leaves interactions intact')

        longest = max(metadata.values(), key=lambda item: len(item['title']))
        search(longest['asin'])
        card = page.get_by_test_id('product-results').locator('.catalog-card').first
        expect(card.locator('.product-title')).to_have_text(longest['title'])
        assert card.locator('.product-title').evaluate("e => getComputedStyle(e).webkitLineClamp") == '3'
        page.set_viewport_size({'width': 390, 'height': 844})
        card.locator('.product-details > summary').click()
        expect(card.locator('.full-product-title')).to_have_text(longest['title'])
        expect(card.locator('.full-product-title')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.set_viewport_size({'width': 1440, 'height': 1000})
        checks.append('long dataset names remain unchanged and can be read in full using Details')

        no_price = next(item for item in metadata.values() if item['price'] is None)
        search(no_price['asin'])
        expect(page.get_by_test_id('product-results').get_by_text('Chưa có giá', exact=True).first).to_be_visible()
        page.route(metadata['1']['imUrl'], lambda route: route.abort())
        search(metadata['1']['asin'])
        expect(page.get_by_test_id('product-results').get_by_label('Chưa có ảnh')).to_be_visible()
        page.unroute(metadata['1']['imUrl'])
        checks.append('missing price and failed external image use honest fallbacks')

        held = []
        def hold(route):
            held.append((route, route.fetch()))
        page.route('**/api/products/search', hold, times=1)
        page.get_by_test_id('product-query').fill('cream')
        page.get_by_test_id('product-query').press('Enter')
        for _ in range(100):
            if held: break
            page.wait_for_timeout(50)
        assert held
        expect(page.get_by_test_id('product-search-submit')).to_be_disabled()
        expect(page.get_by_text('Đang tìm sản phẩm…', exact=True)).to_be_visible()
        held[0][0].fulfill(response=held[0][1])
        expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
        page.route('**/api/products/search', lambda route: route.fulfill(status=503,
                   content_type='application/json', body=json.dumps({'detail': 'QA search unavailable'})), times=1)
        page.get_by_test_id('product-query').fill('nail')
        page.get_by_test_id('product-query').press('Enter')
        expect(page.get_by_role('alert').filter(has_text='QA search unavailable')).to_be_visible()
        page.get_by_role('button', name='Thử lại tìm kiếm').click()
        expect(page.get_by_role('alert').filter(has_text='QA search unavailable')).to_have_count(0)
        expect(page.get_by_test_id('product-search-submit')).to_be_enabled()
        assert page.request.get(history_url).json()['items'][0]['query'] == 'nail'
        assert search('no-such-product-123456789')['total'] == 0
        expect(page.get_by_text('Không tìm thấy sản phẩm. Hãy thử tên khác hoặc ASIN.')).to_be_visible()
        checks.append('loading, API error retry, and empty results are usable')

        search('OPI')
        if page.get_by_test_id('search-history-toggle').get_attribute('aria-expanded') == 'true':
            page.get_by_test_id('search-history-toggle').click()
        page.get_by_test_id('comparison-toggle').click()
        with page.expect_response(lambda r: r.url.endswith('/api/recommendations/compare')):
            page.get_by_test_id('compare').click()
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        page.locator('img').evaluate_all("images => images.forEach(image => image.loading = 'eager')")
        page.evaluate('window.scrollTo(0, 0)')
        page.wait_for_timeout(500)
        page.screenshot(path=str(output / 'after-desktop.png'), full_page=True)
        page.set_viewport_size({'width': 390, 'height': 844})
        page.evaluate('window.scrollTo(0, 0)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / 'after-mobile.png'), full_page=True)
        page.screenshot(path=str(output / 'mobile-first-screen.png'))
        assert not errors, errors
        browser.close()
    report = dict(status='passed', completed_at=datetime.now(timezone.utc).isoformat(),
                  mobile_search_y=search_y, checks=checks, page_errors=errors)
    (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
