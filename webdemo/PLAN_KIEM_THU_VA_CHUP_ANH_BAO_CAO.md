# Kế hoạch kiểm thử mới và chụp ảnh webdemo

**Bộ ảnh xem trước đã hoàn tất ngày 12/11/2026:** `runtime/report-evidence/2026-11-12_b66cdd/index.html`. Gồm 19 PNG (18 ảnh UI thật và 1 sơ đồ kiến trúc), SVG, chú thích và evidence.json. Đã chạy 32 kiểm thử backend, 16 nhóm luồng chính, 17 nhóm hồi quy, 4 kiểm tra lỗi bổ sung; kiểm tra tất định và ID trước/sau trong phiên chụp. Xem README.md trong thư mục ảnh để biết cách chọn ảnh và giới hạn diễn giải. Các dòng trạng thái dự kiến bên dưới là kế hoạch ban đầu.

Ngày lập: 11/11/2026. Phạm vi: demo local Beauty/Sports theo **cài đặt thực nghiệm ICSRec-SAS** của bài báo SRS, không phải tìm kiếm cá nhân hóa theo từ khóa.

Trạng thái sau chỉnh UI: TypeScript/Vite build đạt; `browser_paper_flow.py` đạt 10 nhóm kiểm tra (5 nhóm × 2 dataset), không lỗi JavaScript. Đã xác nhận tìm hai ASIN khác nhau không chạy compare/đổi lịch sử, click mới tính lại, tên gốc trong cả hai danh sách, mở số liệu, reset, đổi hồ sơ và mobile. Báo cáo JSON và ảnh QA: `runtime/paper-flow-browser/`. Các kiểm thử mở rộng và bộ ảnh chính thức ở bước 3–5 bên dưới vẫn là công việc dự kiến, chưa tuyên bố hoàn tất.

## 1. Luồng được thống nhất

Chọn dataset/người dùng → xem lịch sử → Tạo gợi ý → ICSRec truy xuất ứng viên → so sánh ICSRec top-k và SRS trên cùng pool → mở số liệu khi cần → thêm tương tác → suy luận lại.

- Lịch sử là đầu vào mô hình; không đưa target được giữ lại vào lịch sử ban đầu.
- Tìm kiếm nằm trong mục thu gọn “Thêm tương tác thử nghiệm”. Tìm kiếm không gọi API compare, không thêm item vào lịch sử, không làm mất kết quả hiện có.
- Chỉ nhấn “Thêm vào lịch sử và cập nhật gợi ý” mới tạo sự kiện click, tăng revision và tính lại hai danh sách.
- Mặc định hai danh sách cùng hiển thị; số liệu và tùy chỉnh đóng.
- Không đổi checkpoint, thuật toán, hệ đánh số ID hoặc huấn luyện lại.
- Định nghĩa tổng quát ở mục 3 bài báo có contextual query q; phần thực nghiệm mục 5.1 dùng vector từ lịch sử. Báo cáo cần phân biệt hai mức này.

## 2. Môi trường và dữ liệu kiểm thử

- Dùng cổng 8001 và SQLite riêng `runtime/paper-flow-qa.sqlite3`, không dùng phiên demo của người dùng.
- Trình duyệt mới không có localStorage; dataset Beauty và Sports; người dùng #2, #3.
- Cấu hình chuẩn: k=10, yêu cầu 200 ứng viên, alpha tự động, exploration tắt.
- Cấu hình phụ: k=5/20, alpha thủ công, lịch sử trống.
- Ghi thời gian chạy, phiên bản model, request_id, session_revision, history_ids, hai danh sách và số liệu thực vào JSON.
- Ghi cả số ứng viên yêu cầu và số còn lại sau lọc; không mặc định luôn đủ 200.

## 3. Ma trận kiểm thử mới

Cập nhật 12/11/2026: mục thêm tương tác có nút **Đổi sản phẩm**, chuyển sang nhóm 6 sản phẩm tiếp theo trong dataset, quay về đầu khi hết danh sách và bỏ lọc từ khóa. Không tự thêm tương tác, không ghi thêm từ khóa, không suy luận lại. Kiểm thử browser_paper_flow đã bổ sung đổi nhóm hai lần liên tiếp và đổi nhóm sau khi tìm ASIN trên cả Beauty/Sports; tổng cộng 16 nhóm đạt, không lỗi JavaScript. Sản phẩm đã có trong lịch sử vẫn được đánh dấu và không thể thêm lại.

| Mã | Thao tác | Điều kiện đạt |
|---|---|---|
| P01 | Mở demo/chọn hồ sơ | Lịch sử hiển thị; chưa gọi compare; tìm kiếm và số liệu đóng |
| P02 | Bấm Tạo gợi ý | Một lượt suy luận; cả hai danh sách đúng dataset/revision và tên metadata |
| P03 | Mở/đóng số liệu | Bảng đúng JSON của lượt hiện tại; không suy luận lại |
| P04 | Mở tìm kiếm, nhập hai ASIN khác nhau | Kết quả tìm thay đổi; lịch sử/revision và hai danh sách gợi ý giữ nguyên; không gọi compare |
| P05 | Thêm một kết quả tìm kiếm | Đúng một click; item nối cuối lịch sử; revision tăng 1; hai danh sách được tính lại; item đã chọn bị lọc |
| P06 | Chọn từ danh sách gợi ý | Kiểm chứng nguồn request/method; cập nhật tương tự P05 |
| P07 | Khôi phục lịch sử | Trở về lịch sử gốc; xóa kết quả cũ; chạy lại với cấu hình chuẩn |
| P08 | Đổi người dùng/dataset khi đang tải | Phản hồi cũ không ghi đè phiên mới; không lẫn metadata Beauty/Sports |
| P09 | Lịch sử trống | Ghi rõ gợi ý phổ biến, không gọi là cá nhân hóa |
| P10 | Đổi k/alpha | Kết quả cũ bị xóa; chỉ chạy lại khi bấm Tạo gợi ý; API nhận đúng cấu hình |
| P11 | Không tìm thấy/ảnh lỗi/thiếu tên hoặc giá | Thông báo rõ; không tạo dữ liệu giả; không phá gợi ý hiện có |
| P12 | Backend lỗi/model thiếu/bận | Có báo lỗi, nút thử lại; không báo thành công sai |
| P13 | Desktop 1440×1000 và mobile 390×844 | Không tràn ngang, dùng bàn phím được, thao tác chính nhìn rõ |
| P14 | Chạy lại cùng lịch sử/cấu hình | ID và thứ tự kết quả tất định; thời gian chạy có thể khác |

Không yêu cầu hai phương pháp luôn khác nhau, ILD SRS luôn cao hơn hoặc thêm tương tác luôn đổi mọi sản phẩm. Đó là kết quả mô hình, không phải điều kiện đạt UI.

## 4. Cách chạy

Từ thư mục gốc dự án, terminal QA:

```powershell
$env:SRS_DATABASE_PATH='runtime/paper-flow-qa.sqlite3'
.\webdemo\.venv\Scripts\python.exe -m uvicorn webdemo.backend.app:app --host 127.0.0.1 --port 8001
```

Terminal kiểm thử:

```powershell
.\webdemo\.venv\Scripts\python.exe -m pytest webdemo/tests -q
.\webdemo\.venv\Scripts\python.exe webdemo/scripts/browser_paper_flow.py
```

Frontend: chạy `npm.cmd run build` trong `webdemo/frontend` trước khi kiểm tra trình duyệt.

Script mới bao phủ luồng chính P01–P05 và thay người dùng/reset/mobile cho cả hai dataset; kết hợp kiểm thử backend và kiểm tra bổ sung cho các trường hợp còn lại. Không ghi tất cả P01–P14 đã đạt nếu chưa có bằng chứng tương ứng. Các báo cáo browser_acceptance/browser_ux trước đây kiểm tra luồng cũ, không dùng làm bằng chứng cho luồng mới.

## 5. Kịch bản ảnh chính thức

Đã bổ sung mục thu gọn **Xem gợi ý trước và sau tương tác** sau hai danh sách chính. Mỗi phương pháp có hai cột trước/sau, giữ nguyên thứ tự thực tế, đánh dấu sản phẩm mới/rời danh sách và thứ hạng trước đó. Có bảng ILD, alpha, revision và request của hai lượt. Dùng mục này cho hình 05. Lưu cặp của lần thêm gần nhất trong bộ nhớ trang; đổi hồ sơ/dataset, reset, đổi cấu hình, tạo gợi ý thủ công hoặc tải lại trang sẽ xóa cặp. Nếu chưa có gợi ý trước khi thêm, hệ thống tính lượt trước bằng lịch sử cũ rồi mới ghi click. Chỉ công bố cặp khi cả hai lượt thành công.

Kiểm thử bổ sung đã đạt trên cả hai dataset: thứ tự ID của cả bốn danh sách đúng hai phản hồi API, bảng chứa đúng request trước/sau, mở mục không chạy lại mô hình, reset xóa cặp. Smoke mới tổng cộng 12 nhóm đạt, không lỗi JavaScript; ảnh QA `runtime/paper-flow-browser/*-before-after.png`.

Chạy trong phiên sạch sau khi hoàn tất kiểm thử. Dùng Beauty #2, k=10, m=200, alpha auto; ghi ID nếu chọn hồ sơ minh họa khác. Lưu dưới `runtime/report-evidence/<lan-chay>/` để không ghi đè các lần trước.

| File dự kiến | Nội dung | Chú thích trong báo cáo |
|---|---|---|
| 01-history.png | Hồ sơ, dataset, lịch sử mở đầy đủ | Đầu vào của lượt suy luận |
| 02-comparison.png | Hai danh sách cùng lượt, số liệu đóng | Top-k theo điểm và SRS trên cùng tập ứng viên |
| 03-metrics.png | Bảng số liệu + thông tin request | ILD và thông số của chính lượt trong hình 02 |
| 04-add-interaction.png | Tìm sản phẩm, tên/ASIN, nút thêm | Thao tác mô phỏng một tương tác mới |
| 05-after-interaction.png | Lịch sử có marker Mới và danh sách mới | Kết quả sau cập nhật, dùng JSON trước/sau để đối chiếu |
| 06-sports.png | Một lượt Sports | Minh họa dataset bổ sung của đồ án |
| 07-mobile.png | Mobile, phần chính | Phụ lục kiểm tra khả năng sử dụng |
| evidence.json | Cấu hình, lịch sử trước/sau, request và số liệu | Dữ liệu kiểm chứng ảnh |

Sơ đồ kiến trúc là hình vẽ riêng: React → FastAPI → catalog/SQLite và ICSRec–FAISS–SRS. Không dùng ảnh giao diện thay sơ đồ.

## 6. Quy tắc chụp và diễn giải

- Chờ hết tải suy luận, tên metadata và thông báo nổi. Với ảnh ngoài, chờ trong thời gian giới hạn; ảnh lỗi dùng trạng thái dự phòng, không ghép ảnh không thuộc sản phẩm.
- Ảnh chụp rõ chữ ở kích thước chèn báo cáo. Danh sách dài có thể tách thành hai hình hoặc ảnh toàn danh sách trong phụ lục; nếu chỉ hiển thị một phần top-k phải ghi rõ.
- Hình so sánh và hình số liệu phải cùng request_id. Ảnh trước/sau phải cùng session_id với revision khác nhau do click.
- Giữ tên gốc, không chỉnh số liệu hoặc lựa chọn phiên chỉ để khẳng định SRS luôn tốt hơn.
- Không đưa ảnh lỗi kiểm thử vào bộ hình chính; lưu riêng làm bằng chứng QA.
- HR/NDCG/MRR/Coverage toàn tập từ Kaggle trình bày ở phần đánh giá thực nghiệm, tách khỏi ILD/thời gian của một phiên demo.
- Sports là phần mở rộng thực nghiệm của đồ án; bài báo được cung cấp đánh giá Beauty.

## 7. Trình tự và điểm hoàn tất

1. Hoàn tất UI theo mục 1 và build.
2. Chạy backend và smoke luồng mới; sửa lỗi trước khi chụp.
3. Bổ sung kiểm tra P06/P08–P12 và tất định theo ma trận; ghi trạng thái từng mục.
4. Chốt hồ sơ/cấu hình minh họa, chạy capture riêng và lưu JSON.
5. Kiểm tra ảnh thủ công: đúng tên, đúng request, không lẫn dataset, đủ rõ để in.
6. Viết chú thích và phần mô tả triển khai dựa trên dữ liệu đã lưu.

Ảnh từ smoke chỉ là ảnh QA. Chưa coi bộ ảnh đưa vào báo cáo là hoàn thành trước khi qua bước 3–5.
