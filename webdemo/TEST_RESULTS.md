# Kiểm chứng bản demo local

## Cập nhật giao diện gọn — 17/10/2026

- **32 kiểm thử backend đạt trong 12,29 giây**, giữ toàn bộ kiểm tra mô hình thật và bổ sung xác nhận làm mới catalog với `record_history=false` không thêm từ khóa. Một cảnh báo deprecation Starlette/httpx như trước.
- **Build TypeScript/Vite đạt:** JS 262,41 kB (gzip 81,33 kB), CSS 42,95 kB (gzip 9,52 kB).
- **34 kiểm tra trình duyệt đạt:** 17 hồi quy (`browser_smoke.py`), 9 catalog (`browser_catalog.py`) và 8 nhóm nghiệm thu UX mới (`browser_ux.py`). Các báo cáo nằm trong `runtime/browser/`, `runtime/catalog-browser/` và `runtime/ux-browser/`; không có lỗi JavaScript trang.
- Kiểm thử UX dùng backend/model thật: thao tác bằng Enter, mở so sánh, slider alpha 0,25 bằng phím, chọn sản phẩm và tự tính gợi ý, reset tương tác không xóa từ khóa, lịch sử 5 từ khóa mở đầy đủ/xóa độc lập, tên dài nguyên văn đọc đủ trên mobile, giá thiếu, ảnh lỗi, loading, HTTP 503 và thử lại, không có kết quả. Lỗi ảnh/API được chủ động tạo trong test; dữ liệu sản phẩm và kết quả gợi ý thành công đều là dữ liệu thật.
- Viewport 390×844: vị trí ô tìm kiếm giảm từ **1.575 px xuống 299 px** tính từ đầu trang. Không tràn ngang toàn trang. Chọn sản phẩm giữ kết quả tìm kiếm và không tự cuộn; mặc định chỉ hiển thị SRS, tham số/điểm số nằm trong phần mở rộng.
- Đã xem ảnh trước/sau desktop/mobile và chế độ so sánh tại `runtime/ux-browser/`: `before-desktop.png`, `before-mobile.png`, `after-desktop.png`, `after-mobile.png`, `mobile-first-screen.png`, `compare-desktop.png`, `compare-mobile.png`. Ảnh ngoài màn hình có lazy loading; không xác nhận toàn bộ URL ảnh của dataset còn truy cập được.

Các phần bên dưới là kết quả những lần bàn giao trước.

## Cập nhật catalog sản phẩm — 17/10/2026

- **32/32 kiểm thử backend đạt** trong 32,31 giây, bao gồm 28 kiểm thử mô hình/phiên trước đây và 4 kiểm thử catalog mới. Kiểm chứng giữ nguyên tên/ASIN/giá theo metadata, phân trang và lịch sử tìm kiếm tách biệt giữa các phiên, click từ tìm kiếm đúng nguồn và idempotent, click làm thay đổi đầu vào suy luận thật, từ chối request sai và Sports không có metadata. Vẫn có một cảnh báo deprecation Starlette/httpx, không có test thất bại.
- **TypeScript và Vite build đạt.** Bản cuối: JS 262,83 kB (gzip 81,56 kB); CSS 33,13 kB (gzip 7,74 kB).
- **17 kiểm tra trình duyệt hồi quy đạt** tại `runtime/browser/report.json` ngày 17/10/2026.
- **9 kiểm tra catalog trên trình duyệt đạt** tại `runtime/catalog-browser/report.json`: tên gốc trong lịch sử/tìm kiếm, phân trang, thêm sản phẩm tìm được rồi suy luận thật, phục hồi phiên và từ khóa sau reload, tìm lại từ khóa, xóa lịch sử, không có kết quả, mobile không tràn ngang và Sports tiếp tục dùng ID đúng dataset. Không có lỗi JavaScript trang.
- Đã xem ảnh desktop/mobile tại `runtime/catalog-browser/search-desktop.png` và `search-mobile.png`; khung ảnh giữ toàn bộ hình, lịch sử tương tác cuộn ngang. Ảnh thật của các sản phẩm đang xem tải được. Một URL ảnh mẫu trả HTTP 200 và `image/jpeg` ở cả HTTP/HTTPS; chưa kiểm tra toàn bộ 12.094 URL ảnh.
- Không huấn luyện lại, không đổi trọng số hoặc thứ tự ID. Catalog được đọc từ hai JSON metadata/map mới; giá thiếu dùng null, 7 tên thay thế do script trích xuất tạo ra hiển thị bằng ID. Dữ liệu gốc được giữ nguyên.

Các mục bên dưới lưu kết quả bàn giao ban đầu ngày 15–16/10/2026; số đo hiệu năng chưa được đo lại cho endpoint tìm kiếm mới.

Kiểm tra ngày 15–16/10/2026; build và kiểm tra trình duyệt cuối cùng ngày 16/10/2026. Dùng checkpoint thật Beauty epoch 22 và Sports epoch 57; không huấn luyện lại.

## Dữ liệu và mô hình

`validate_bundle.py` đạt: 50 checksum của tệp nguồn đã đóng gói khớp manifest, nạp strict các thành phần mô hình, 20 người dùng suy luận lặp lại ổn định, không có ID ngoài catalog, item trùng hoặc đã xem. Kết quả tại `runtime/bundle_validation.json`.

## API và giao dịch phiên

28 kiểm thử pytest đạt trong 10,64 giây, dùng mô hình thật và SQLite tạm. Có một cảnh báo deprecation từ Starlette/httpx; không có test thất bại.

Phạm vi: kết quả khớp bộ tham chiếu Beauty/Sports, deterministic, lọc lịch sử đầy đủ, giữ target ngoài đầu vào, alpha/k độc lập khi chạy đồng thời, cold-start từ train, click idempotent, membership đúng cột, reset và stale revision, validation đầu vào, model thiếu trả lỗi, tải đúng JSON benchmark gốc.

## Hiệu năng API

Chạy `scripts/measure_latency.py` qua HTTP loopback, một client tuần tự, CPU, k=10 và 200 ứng viên; 12 request cho mỗi dataset sau warm-up. Kết quả gốc tại `runtime/latency.json`.

| Dataset | HTTP p50 | HTTP p95 | HTTP lớn nhất |
|---|---:|---:|---:|
| Beauty | 34,0 ms | 105,5 ms | 166,9 ms |
| Sports | 32,4 ms | 36,1 ms | 36,3 ms |

Đây là phép đo nhỏ trên máy hiện tại, không phải kiểm thử tải hay cam kết thời gian đáp ứng ở môi trường khác. Không bao gồm thời gian khởi động/nạp model hoặc render trình duyệt.

## Frontend và trình duyệt

`npm.cmd run build` đạt, gồm TypeScript (`tsc -b`) và Vite 6.4.4. Bản build cuối có JS 255,27 kB (gzip 79,49 kB), CSS 31,04 kB (gzip 7,34 kB).

`scripts/browser_smoke.py` đạt **17 kiểm tra** trên Chrome headless đã cài, kết nối backend thật qua HTTP. Không có lỗi JavaScript của trang. Báo cáo có timestamp tại `runtime/browser/report.json`.

- Tổng quan, Khám phá gợi ý, Kết quả đánh giá và Phương pháp đều tải được.
- Beauty/Sports trả gợi ý từ checkpoint thật; alpha thủ công 0,35 và lựa chọn k=5/10/20 được gửi đúng qua UI.
- Click thêm item vào lịch sử server; reset phục hồi đúng lịch sử gốc.
- Phân trang, tìm ID, chọn ngẫu nhiên và thử lại khi tải danh sách người dùng lỗi hoạt động.
- Giữ lại một response Sports thật, chuyển sang Beauty rồi mới thả response cũ: kết quả Sports không ghi đè phiên Beauty.
- Cold-start được trả và ghi nhãn là gợi ý phổ biến; file JSON tải từ trang benchmark khớp kết quả Beauty gốc.
- Cả bốn trang không tràn ngang ở viewport 390×844. Đã xem ảnh desktop 1440×1050 và ảnh mobile của cả bốn trang.
- Trạng thái model không sẵn sàng hiển thị lỗi và vô hiệu hóa nút gợi ý. Riêng kiểm tra UI này thay metadata trạng thái bằng lỗi kiểm thử; trường hợp thiếu checkpoint thật đã được kiểm tra ở pytest. Kiểm tra retry cũng chủ động tạo HTTP 503. Không dùng dữ liệu gợi ý giả.

Ảnh lưu tại `runtime/browser/`: `overview-desktop.png`, `playground-desktop.png`, `benchmarks-desktop.png`, `methodology-desktop.png`, các bản `*-mobile.png` và `model-unavailable-desktop.png`. Các script PowerShell khởi động/cài đặt đã vượt kiểm tra cú pháp.

## Phạm vi còn lại

Sports chưa có metadata/ASIN sản phẩm thật; Beauty đã được bổ sung như mục cập nhật ở trên. Chưa xác minh hash input Kaggle gốc, chưa kiểm thử tải nhiều người dùng hoặc triển khai public. Các giới hạn được nêu trong giao diện và `RUN_DEMO.md`.
# Tích hợp metadata Sports — 11/11/2026

Đã xuất đủ 18.357 sản phẩm và map ASIN thật sau khi đối chiếu 296.337 tương tác, không xung đột. TypeScript/Vite build thành công. Backend: 32 passed (12,76 giây). Trình duyệt: 7 nhóm nghiệm thu Sports và 9 nhóm hồi quy catalog đạt, không lỗi JavaScript. Kiểm tra tên gốc ở tìm kiếm, lịch sử và cả hai danh sách cuối; click cập nhật revision; số liệu mặc định ẩn; desktop/mobile không tràn ngang. ASIN thử ngẫu nhiên: B0062JRUPG. Báo cáo và ảnh tại runtime/sports-browser/. Ảnh từ máy chủ ngoài có thể tải chậm hoặc không truy cập được; không có bộ ảnh offline.

