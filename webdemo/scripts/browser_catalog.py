"""Exercise catalog UI using real local models; use a QA database."""
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from browser_smoke import browser_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = root / 'runtime/catalog-browser'
    output.mkdir(parents=True, exist_ok=True)
    original = json.loads((root / 'data/beauty_items_metadata.json').read_text(encoding='utf-8'))
    errors, checks = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_path(), headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(args.url, wait_until='domcontentloaded')
        page.get_by_test_id('nav-playground').click()
        expect(page.get_by_test_id('product-query')).to_be_visible()
        page.get_by_test_id('history-toggle').click()
        expect(page.get_by_test_id('history').get_by_text(original['1']['title'], exact=True)).to_be_visible()
        checks.append('interaction history displays exact dataset title')

        def search(query):
            page.get_by_test_id('product-query').fill(query)
            with page.expect_response(lambda r: r.url.endswith('/api/products/search')) as response:
                page.get_by_test_id('product-search-submit').click()
            assert response.value.status == 200
            result = response.value.json()
            expect(page.get_by_test_id('product-results')).to_have_count(1)
            return result

        result = search('OPI')
        assert result['total'] > 6
        for item in result['items']:
            expect(page.get_by_test_id('product-results').get_by_role('heading', name=original[str(item['item_id'])]['title'], exact=True).first).to_be_visible()
        checks.append('search displays original product names without translation')
        page.get_by_test_id('product-results').scroll_into_view_if_needed()
        page.wait_for_timeout(1000)
        page.screenshot(path=str(output / 'search-desktop.png'), full_page=True)
        with page.expect_response(lambda r: r.url.endswith('/api/products/search')) as next_page:
            page.get_by_role('button', name='Trang sản phẩm tiếp').click()
        assert next_page.value.json()['cursor'] == 6
        checks.append('product pagination works')
        selected = next(i for i in next_page.value.json()['items'] if i['item_id'] not in [1,2,3,4])
        with page.expect_response(lambda r: r.url.endswith('/api/events')) as event:
            page.get_by_test_id(f"add-search-{selected['item_id']}").click()
        session = event.value.json()['session']
        assert session['history_ids'][-1] == selected['item_id']
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        expect(page.get_by_test_id('history').get_by_text(selected['title'], exact=True)).to_be_visible()
        recommendation = page.get_by_test_id('srs-list').locator('.product-title').first
        expect(recommendation).not_to_have_text('')
        assert recommendation.inner_text() in [r['title'] for r in original.values()]
        checks.append('search click updates history and real personalized recommendations with metadata')
        page.reload(wait_until='domcontentloaded')
        page.get_by_test_id('nav-playground').click()
        page.get_by_test_id('history-toggle').click()
        expect(page.get_by_test_id('history').get_by_text(selected['title'], exact=True)).to_be_visible()
        expect(page.locator('.search-history-chips').get_by_role('button', name='OPI', exact=True)).to_be_visible()
        checks.append('session and search history survive reload')
        page.locator('.search-history-chips').get_by_role('button', name='OPI', exact=True).click()
        expect(page.get_by_test_id('product-results')).to_be_visible()
        checks.append('saved keyword can be searched again')
        page.set_viewport_size({'width': 390, 'height': 844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'mobile overflow'
        page.screenshot(path=str(output / 'search-mobile.png'), full_page=True)
        checks.append('mobile search and history have no horizontal overflow')
        page.get_by_test_id('search-history-toggle').click()
        page.get_by_test_id('clear-search-history').click()
        expect(page.locator('.search-history-chips button')).to_have_count(0)
        search('no-such-product-123456789')
        expect(page.get_by_text('Không tìm thấy sản phẩm. Hãy thử tên khác hoặc ASIN.')).to_be_visible()
        checks.append('clear search history and empty results work')
        page.get_by_test_id('dataset-select').select_option('sports')
        expect(page.get_by_test_id('compare')).to_be_enabled()
        expect(page.get_by_test_id('product-search-panel')).to_be_visible()
        page.get_by_test_id('compare').click()
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        sports = json.loads((root / 'data/sports_items_metadata.json').read_text(encoding='utf-8'))
        expect(page.get_by_test_id('srs-list').locator('.product-title').first).not_to_have_text('')
        assert page.get_by_test_id('srs-list').locator('.product-title').first.inner_text() in [v['title'] for v in sports.values()]
        checks.append('Sports recommendations display original Sports metadata')
        assert not errors, errors
        browser.close()
    report = dict(status='passed', completed_at=datetime.now(timezone.utc).isoformat(), checks=checks, page_errors=errors)
    (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
