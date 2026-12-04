# Khả năng bổ sung tìm kiếm và hiển thị sản phẩm

Cập nhật Sports: đã đối chiếu toàn bộ 296.337 tương tác của 35.598 người dùng với Sports_and_Outdoors.txt; khôi phục 18.357 ID–ASIN duy nhất, không xung đột. Metadata có đủ 18.357 sản phẩm, 18.267 tên gốc, 18.325 URL ảnh và 14.764 giá dạng số. Hai file catalog được xuất bằng `python webdemo/scripts/audit_sports_metadata.py --export`; bản gốc nằm trong `webdemo/webdemo/`. Báo cáo hash và đối chiếu: `runtime/sports_metadata_audit.json`. Không thay đổi map tương thích cũ, chuỗi tương tác hoặc checkpoint. Phần mô tả Sports chỉ có ID bên dưới là trạng thái lịch sử trước lần tích hợp này.

Kiểm tra dữ liệu ngày 16/10/2026. Kết luận: đủ dữ liệu để triển khai cho Beauty; Sports chưa có metadata và ánh xạ ASIN thật tương ứng. Cập nhật 17/10/2026: backend/frontend đã được tích hợp catalog Beauty, tìm kiếm, lịch sử từ khóa và click sản phẩm tìm được. Xem `RUN_DEMO.md` và `TEST_RESULTS.md`.

## Kiểm tra thực tế

Đã đọc toàn bộ `reviews_Beauty_5.json.gz`, `meta_Beauty.json.gz`, `data/Beauty.txt`, `data/beauty_id2asin_real.json` và `data/beauty_items_metadata.json`.

Tái dựng các chuỗi bằng thứ tự xuất hiện người dùng trong reviews, sắp xếp ổn định theo `unixReviewTime`, rồi đối chiếu từng vị trí với Beauty.txt. Kiểm tra ánh xạ theo cả hai chiều để phát hiện một ID gắn nhiều ASIN hoặc một ASIN gắn nhiều ID.

| Nội dung | Kết quả |
|---|---:|
| Người dùng đối chiếu | 22.363 |
| Tương tác đối chiếu | 198.502 |
| ID item / ASIN duy nhất | 12.101 / 12.101 |
| Xung đột ánh xạ hoặc độ dài chuỗi | 0 |
| Bản ghi metadata gốc đã đọc | 259.204 |
| Item mô hình có bản ghi metadata gốc | 12.101 |
| Item có tiêu đề gốc | 12.094 |
| Item có URL ảnh hợp lệ về cú pháp | 12.094 |
| Item có giá số hợp lệ | 11.516 |
| Item có thương hiệu khác rỗng/Unknown | 9.983 |

Map đã lưu khớp map tái dựng; metadata đủ khóa ID 1..12101. Các giá trị title, price, imUrl có nội dung trong nguồn khớp dữ liệu đã trích xuất. Có 7 tiêu đề thay thế được script tạo ra, không phải tên sản phẩm gốc. Có 585 giá null. Báo cáo số liệu và SHA-256 của năm tệp đầu vào tại `runtime/metadata_audit.json`.

Đây là kiểm chứng quan hệ giữa các file local hiện có, không phải bằng chứng về hash môi trường huấn luyện Kaggle trước đây.

## Mức sẵn sàng theo chức năng

- **Tìm sản phẩm Beauty:** đủ dữ liệu tìm theo tên, ASIN, ID, thương hiệu và danh mục. Tiêu đề chủ yếu là tiếng Anh; tìm kiếm từ khóa tiếng Việt theo nghĩa cần lớp dịch/từ đồng nghĩa hoặc một tính năng tìm kiếm riêng.
- **Lịch sử tìm kiếm:** có thể xây ngay bằng cách lưu truy vấn thực tế, dataset, phiên và thời điểm tìm trong SQLite. File reviews không có từ khóa tìm kiếm của người dùng Amazon; không thể khôi phục lịch sử tìm kiếm cũ từ file này.
- **Lịch sử tương tác:** có thể nối từng item ID với metadata để hiển thị tên và ảnh. Đây là dữ liệu khác với lịch sử từ khóa tìm kiếm.
- **Danh sách gợi ý Beauty:** nối các item ID từ ICSRec/SRS với metadata đã kiểm chứng; không cần huấn luyện lại hoặc đổi ID trong checkpoint.
- **Sports:** tiếp tục hiển thị ID. Muốn hiển thị sản phẩm thật cần metadata Sports và map ID–ASIN đúng dữ liệu đang dùng. Nếu chưa có map gốc, cần dữ liệu reviews Sports đúng phiên bản để đối chiếu/tái dựng.

## Công việc phần mềm cần bổ sung

1. Catalog service đọc metadata, chuẩn hóa trường thiếu và kiểm tra ID; API tìm kiếm có phân trang và API tra cứu sản phẩm.
2. Bảng lịch sử tìm kiếm theo phiên, chức năng xem/tìm lại/xóa lịch sử. Không tự coi từ khóa là một item đầu vào của mô hình.
3. Ghi kết quả tìm kiếm đã hiển thị và xử lý click sản phẩm tìm được bằng sự kiện riêng, có xác minh ID và nguồn kết quả. API click hiện tại chỉ chấp nhận item thuộc một lượt gợi ý đã lưu.
4. Giao diện kết quả tìm kiếm, lịch sử tìm kiếm và thẻ sản phẩm cho lịch sử tương tác/danh sách gợi ý. Giữ phần điểm số và so sánh ICSRec/SRS.
5. Kiểm thử nối đúng metadata, tìm kiếm/phân trang, lưu lịch sử và click từ tìm kiếm; giữ các kiểm thử tính đúng đắn của mô hình.

## Xử lý dữ liệu trước khi đưa lên giao diện

- Dùng `Item #ID` khi thiếu tên thật; không trình bày 7 tên thay thế là tiêu đề Amazon gốc.
- 585 sản phẩm thiếu giá cần ghi rõ chưa có giá. Giá có sẵn là giá trong dữ liệu lưu trữ, không phải giá bán hiện tại; không tự gán đơn vị VND.
- URL ảnh hiện đều dùng HTTP và trỏ đến máy chủ ngoài. Chưa kiểm tra tình trạng truy cập từng ảnh; cần ảnh dự phòng khi lỗi và cache ảnh nếu muốn demo hoàn toàn offline. Chưa có bộ ảnh local trong các file mới.
- `scripts/extract_real_metadata.py` đã được đổi từ `eval()` sang `ast.literal_eval()` và đường dẫn tương đối ngày 17/10/2026. Không chạy lại việc trích xuất hoặc ghi đè metadata đã cung cấp khi tích hợp web.
- Giữ các identity map cũ phục vụ tương thích mô hình; nạp map thật riêng cho catalog, không đổi hệ đánh số checkpoint.

