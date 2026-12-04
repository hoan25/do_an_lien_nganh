"""Capture real report figures; no UI or recommendation data substitutions."""
import html
import json
import shutil
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
from browser_smoke import browser_path

root = Path(__file__).resolve().parents[1]
out = root / 'runtime/report-evidence' / ('2026-11-12_' + uuid4().hex[:6])
out.mkdir(parents=True)
print('OUTPUT=' + str(out), flush=True)
base = 'http://127.0.0.1:8001'
figures, errors, evidence = [], [], {'date_local': '2026-11-12', 'timezone': 'Asia/Saigon', 'config': {'k': 10, 'candidate_count_requested': 200, 'alpha_mode': 'auto'}, 'image_notes': []}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=browser_path(), headless=True)
    context = browser.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=2)
    page = context.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    def save_json():
        (out / 'evidence.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    def settle():
        # Ask the real browser to load offscreen images before element screenshots.
        page.locator('img').evaluate_all('(nodes) => nodes.forEach(n => n.loading = "eager")')
        page.evaluate('''async () => { await Promise.race([
            Promise.all([...document.images].map(img => img.complete ? Promise.resolve() : new Promise(resolve => {img.addEventListener('load', resolve, {once:true}); img.addEventListener('error', resolve, {once:true});}))),
            new Promise(resolve => setTimeout(resolve, 12000))]); }''')
        notice = page.locator('.selection-notice')
        if notice.count():
            expect(notice).to_have_count(0, timeout=7500)
        page.evaluate('document.fonts.ready')
    def shot(name, caption, locator=None, full=False, request=None):
        settle()
        if locator is None:
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(out / name), full_page=full)
        else:
            locator.screenshot(path=str(out / name))
        images = page.locator('img').evaluate_all('(nodes) => nodes.map(i => ({url:i.src, complete:i.complete, width:i.naturalWidth}))')
        evidence['image_notes'].append({'file': name, 'pending': sum(not i['complete'] for i in images), 'failed': sum(i['complete'] and not i['width'] for i in images)})
        figures.append({'file': name, 'caption': caption, 'request_id': request})
        save_json()
        print('CAPTURED ' + name, flush=True)
    def compare():
        with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
            page.get_by_test_id('compare').click()
        assert response.value.status == 200
        value = response.value.json()
        expect(page.get_by_test_id('srs-list')).to_be_visible()
        return value
    def session(value):
        return page.request.get(base + '/api/sessions/' + value['session_id']).json()

    page.goto(base)
    expect(page.get_by_test_id('compare')).to_be_enabled()
    page.get_by_test_id('user-picker-toggle').click()
    page.get_by_test_id('user-select').select_option('2')
    expect(page.get_by_test_id('compare')).to_be_enabled()
    page.get_by_test_id('history-toggle').click()
    shot('01-history.png', 'Đầu vào Beauty, hồ sơ #2: lịch sử tương tác ban đầu theo thứ tự cũ đến mới.', full=True)
    page.get_by_test_id('history-toggle').click()
    before = compare()
    evidence['beauty_before'] = before
    evidence['history_before'] = session(before)
    shot('02-comparison.png', 'Beauty #2: đủ 10 sản phẩm mỗi nhánh, ICSRec top-k và SRS trên cùng tập ứng viên; alpha tự động.', page.locator('#recommendations'), request=before['request_id'])
    # Shorter viewport image for a report body; full slate above is retained.
    page.locator('#recommendations').scroll_into_view_if_needed()
    settle()
    page.locator('#recommendations').evaluate('(e) => window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 12)')
    page.screenshot(path=str(out / '02b-comparison-detail.png'))
    figures.append({'file': '02b-comparison-detail.png', 'caption': 'Cận cảnh phần đầu hai danh sách Beauty; không phải toàn bộ top-10.', 'request_id': before['request_id']})
    page.get_by_test_id('metrics-toggle').click()
    page.locator('.inference-details > summary').click()
    shot('03-metrics.png', 'Số liệu của cùng lượt Beauty trong hình 02: ILD, alpha, số ứng viên còn lại, số sản phẩm chung và thời gian.', page.locator('.recommendation-result > .metrics-table-wrap'), request=before['request_id'])
    shot('03b-run-details.png', 'Thông tin model và request của lượt Beauty trước tương tác.', page.locator('.inference-details'), request=before['request_id'])
    shot('03c-run-summary.png', 'Alpha, số ứng viên sau lọc, sản phẩm chung và tổng thời gian của lượt Beauty trước tương tác.', page.get_by_test_id('comparison-metrics'), request=before['request_id'])
    page.get_by_test_id('metrics-toggle').click()
    page.get_by_test_id('interaction-search').locator('summary').first.click()
    catalog = json.loads((root / 'data/beauty_items_metadata.json').read_text(encoding='utf-8'))
    selected = next(row for row in catalog.values() if row['item_id'] not in evidence['history_before']['history_ids'] and row['title'])
    page.get_by_test_id('product-query').fill(selected['asin'])
    with page.expect_response(lambda r: r.url.endswith('/products/search')) as response:
        page.get_by_test_id('product-query').press('Enter')
    evidence['search_before_click'] = response.value.json()
    evidence['selected_product'] = selected
    expect(page.get_by_test_id(f'add-search-{selected["item_id"]}')).to_be_enabled()
    page.get_by_test_id('product-results').locator('summary').click()
    shot('04-add-interaction.png', 'Tìm đúng ASIN để thêm một tương tác; tìm kiếm chưa thay đổi lịch sử hay danh sách gợi ý.', page.get_by_test_id('interaction-search'), request=before['request_id'])
    with page.expect_response(lambda r: r.url.endswith('/recommendations/compare')) as response:
        page.get_by_test_id(f'add-search-{selected["item_id"]}').click()
    after = response.value.json()
    assert response.value.status == 200 and after['session_id'] == before['session_id'] and after['session_revision'] == before['session_revision'] + 1
    evidence['beauty_after'] = after
    evidence['history_after'] = session(after)
    assert evidence['history_after']['history_ids'] == evidence['history_before']['history_ids'] + [selected['item_id']]
    page.get_by_test_id('interaction-search').locator('summary').first.click()
    page.get_by_test_id('history-toggle').click()
    shot('05-after-history.png', 'Lịch sử Beauty sau khi thêm sản phẩm; marker Mới chỉ tương tác được bổ sung.', page.get_by_test_id('history'), request=after['request_id'])
    page.get_by_test_id('history-toggle').click()
    shot('05-after-interaction.png', 'Hai danh sách Beauty sau tương tác mới, cùng cấu hình với lượt trước.', page.locator('#recommendations'), request=after['request_id'])
    pair = page.get_by_test_id('before-after')
    pair.locator('summary').first.click()
    for method, key in [('icsrec','baseline_items'), ('srs','srs_items')]:
        for side, data in [('before',before),('after',after)]:
            actual = page.get_by_test_id(f'{method}-{side}').locator('li').evaluate_all('(nodes) => nodes.map(n => Number(n.dataset.itemId))')
            assert actual == [i['item_id'] for i in data[key]]
        shot(f'05-{method}-before-after.png', f'{method.upper()}: thứ tự đầy đủ trước và sau tương tác, đánh dấu sản phẩm mới và sản phẩm không còn trong danh sách.', page.get_by_test_id(f'{method}-before').locator('..').locator('..'), request=after['request_id'])
    page.get_by_test_id('before-after-metrics').locator('summary').click()
    shot('05-before-after-metrics.png', 'Đối chiếu ILD, alpha, revision và request của hai lượt Beauty trước/sau.', page.get_by_test_id('before-after-metrics'), request=after['request_id'])
    pair.locator('summary').first.click()
    page.get_by_test_id('interaction-search').locator('summary').first.click()
    page.get_by_test_id('refresh-products').click()
    expect(page.get_by_test_id('refresh-products')).to_be_enabled()
    shot('04b-refresh-products.png', 'Nút Đổi sản phẩm mở thêm lựa chọn trong catalog, không tự thêm tương tác.', page.get_by_test_id('interaction-search'))
    page.get_by_test_id('interaction-search').locator('summary').first.click()

    # Deterministic inference evidence, after the before/after screenshots are saved.
    repeated = compare()
    for key in ['baseline_items','srs_items']:
        assert repeated[key] == after[key]
    evidence['determinism_repeat'] = repeated
    page.get_by_test_id('dataset-select').select_option('sports')
    expect(page.get_by_test_id('compare')).to_be_enabled()
    page.get_by_test_id('user-picker-toggle').click()
    page.get_by_test_id('user-select').select_option('2')
    expect(page.get_by_test_id('compare')).to_be_enabled()
    sports = compare()
    evidence['sports'] = sports
    evidence['sports_history'] = session(sports)
    shot('06-sports.png', 'Sports #2: đủ hai danh sách top-10 với metadata gốc. Đây là dataset bổ sung của đồ án.', page.locator('#recommendations'), request=sports['request_id'])
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    shot('07-mobile.png', 'Giao diện mobile 390×844: hồ sơ, lịch sử và phần bắt đầu tạo gợi ý.', request=sports['request_id'])
    shot('07b-mobile-comparison.png', 'Hai danh sách Sports trên mobile, xếp theo chiều dọc.', page.locator('#recommendations'), request=sports['request_id'])
    page.set_viewport_size({'width':1440,'height':1000})
    page.get_by_test_id('nav-benchmarks').click()
    expect(page.locator('.benchmark-card')).to_have_count(2)
    shot('08-benchmarks.png', 'Kết quả Kaggle đã lưu: đánh giá toàn tập, không phải số liệu tính từ phiên chụp ảnh.', full=True)
    page.get_by_test_id('nav-methodology').click()
    shot('09-methodology.png', 'Giao diện giải thích pipeline và hàm mục tiêu; minh họa bổ sung.', full=True)
    evidence['page_errors'] = errors
    assert not errors, errors
    save_json()
    context.close()
    browser.close()

for source in ['paper-flow-browser/report.json', 'browser/report.json']:
    path = root / 'runtime' / source
    if path.exists():
        shutil.copyfile(path, out / ('qa-' + source.split('/')[0] + '.json'))
(out / 'figures.json').write_text(json.dumps(figures, ensure_ascii=False, indent=2), encoding='utf-8')
intro = 'Bộ ảnh xem trước cho báo cáo — 12/11/2026. Mô hình và dữ liệu thật; Beauty #2 trước/sau tương tác, Sports #2. Desktop 1440×1000 và mobile 390×844, PNG ở tỷ lệ 2×. Ảnh toàn danh sách dài nên dùng phụ lục hoặc tách hình; ảnh 02b chỉ là cận cảnh một phần.'
cards = ''.join(f'<article><h2>{html.escape(f["file"])}</h2><p>{html.escape(f["caption"])}</p><a href="{f["file"]}" target="_blank"><img loading="lazy" src="{f["file"]}"></a></article>' for f in figures)
(out / 'index.html').write_text('<!doctype html><html lang="vi"><meta charset="utf-8"><title>Ảnh webdemo cho báo cáo</title><style>body{font:16px system-ui;background:#f4f7f6;color:#203b3a;max-width:1150px;margin:40px auto;padding:20px}article{background:white;padding:22px;margin:24px 0;border-radius:12px}img{max-width:100%;max-height:650px;object-fit:contain;object-position:top;border:1px solid #ddd}h2{font-size:20px}p{line-height:1.6}</style><h1>Ảnh webdemo cho báo cáo</h1><p>'+intro+'</p><p>Bấm ảnh để xem PNG gốc. Dữ liệu kiểm chứng: <a href="evidence.json">evidence.json</a>.</p>'+cards+'</html>', encoding='utf-8')
(out / 'HUONG_DAN_ANH.md').write_text('# Bộ ảnh webdemo\n\n'+intro+'\n\n'+ '\n'.join(f'- **{f["file"]}**: {f["caption"]}' for f in figures)+'\n\nCác ảnh 02 và 03 dùng cùng request. Các ảnh 05 dùng cùng phiên Beauty với revision tăng 1. Không kết luận SRS luôn tốt hơn từ phiên minh họa này. Ảnh phụ thuộc URL gốc trong dataset; tình trạng tải được ghi trong evidence.json. Không thay ảnh sản phẩm hoặc sửa số liệu.\n', encoding='utf-8')
print('DONE=' + str(out), flush=True)
