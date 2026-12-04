# Chạy SRS Recommendation Lab

Ứng dụng local gồm React/TypeScript, FastAPI, PyTorch/FAISS CPU và SQLite. Hai bộ trọng số Beauty/Sports được giữ nguyên. Frontend gọi API thật, không huấn luyện lại. Tên Beauty lấy nguyên văn từ dataset; ảnh được trình duyệt tải từ URL ảnh trong metadata. Checkpoint, truy vấn tìm kiếm và lịch sử phiên được xử lý tại máy.

## Chạy bản đã build

Mở PowerShell tại thư mục dự án:

```powershell
cd '.\webdemo'
.\Start-Demo.ps1
```

Chờ dòng `Application startup complete`, mở **http://127.0.0.1:8000**. Swagger API ở **http://127.0.0.1:8000/docs**. Nhấn `Ctrl+C` trong terminal để dừng. Có thể dùng `.\Start-Demo.ps1 -Port 8001` nếu cổng 8000 đang bận.

Nếu PowerShell chặn script, chỉ áp dụng bypass cho tiến trình đang chạy script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-Demo.ps1
```

Không cần thay đổi execution policy toàn máy.

## Cài đặt hoặc build lại

Máy cần CPython có PyTorch/FAISS tương thích và Node.js 22 trở lên. Máy đã kiểm tra dùng Python 3.13.5 và Node.js 24.11.1. Lần đầu cài phụ thuộc cần kết nối mạng; sau đó phần demo dùng tài nguyên local.

```powershell
cd '.\webdemo'
.\Setup-Demo.ps1
.\Start-Demo.ps1
```

Nếu Python nằm ở vị trí khác:

```powershell
.\Setup-Demo.ps1 -PythonPath 'C:\path\to\python.exe'
```

Setup tạo `.venv` với `--system-site-packages` để tái sử dụng PyTorch đã cài, cài các phụ thuộc thiếu trong môi trường local, rồi build frontend. Không sử dụng Python MSYS2 trên PATH. Frontend có `package-lock.json`; cài lại dùng `npm ci`.

## Phát triển với tự tải lại

Terminal backend, từ `webdemo`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

Terminal frontend, từ `webdemo/frontend`:

```powershell
npm.cmd run dev
```

Mở **http://127.0.0.1:5173**; Vite chuyển tiếp `/api` sang backend. Bản một cổng qua `Start-Demo.ps1` cần `npm run build` sau khi đổi frontend. Không dùng nhiều worker vì mỗi worker sẽ nạp thêm một bản model.

## Cấu hình và dữ liệu phiên

Sao chép `.env.example` thành `.env` khi cần tùy chỉnh. Backend hỗ trợ `SRS_DATABASE_PATH`, `SRS_INFERENCE_SLOTS`, `SRS_TORCH_THREADS`, `SRS_CORS_ORIGINS`. Đường dẫn DB tương đối tính từ `webdemo`. Mặc định giới hạn một lượt suy luận đồng thời, hai luồng PyTorch.

Session, impression và click lưu trong `runtime/demo.sqlite3`. Mỗi lần gợi ý gắn với revision của lịch sử; click/reset làm các danh sách cũ hết hiệu lực. `event_id` được kiểm tra trong transaction để không thêm item hai lần khi gửi lại sự kiện. DB lưu cột nguồn ICSRec/SRS cùng request đã hiển thị. Không chỉnh sửa dữ liệu gốc hoặc checkpoint khi tương tác.

## Kịch bản trình diễn 3–5 phút

**Giao diện gọn (17/10/2026):** vào **Khám phá sản phẩm**, chọn Beauty và hồ sơ mẫu ở thanh công cụ. Ô tìm kiếm hỗ trợ tên gốc, ASIN, thương hiệu, danh mục và ID; Enter hoặc “Tìm kiếm” để tìm. Catalog tự hiện trang đầu, phân trang mỗi 6 sản phẩm. Bấm “Chọn sản phẩm này” để cập nhật lịch sử và tự nhận gợi ý mới. Kết quả tìm kiếm được giữ tại chỗ và làm mới sau lựa chọn; không tự cuộn trang.

Tìm gần đây hiển thị tối đa 5 từ khóa khác nhau. “Xem tất cả” mở lịch sử đầy đủ (50 lượt gần nhất), có thời điểm tìm, tìm lại và “Xóa lịch sử tìm kiếm”. Lịch sử tương tác hiển thị một hàng ảnh nhỏ, dấu “Mới” cho sản phẩm vừa chọn; “Xem đầy đủ” mở tất cả tên và thứ tự. Tên dài trên thẻ sản phẩm giữ nguyên nhưng giới hạn 3 dòng; mở “Chi tiết” để đọc toàn bộ trên máy tính/điện thoại.

Trình duyệt nhớ session của từng dataset/người dùng mẫu; tải lại trang rồi chọn cùng hồ sơ để mở lại phiên. Menu **⋯** cạnh bộ chọn hồ sơ chứa “Khôi phục lịch sử ban đầu” (chỉ reset tương tác) và “Bắt đầu với lịch sử trống” (tạo phiên cold-start mới). “Xóa lịch sử tìm kiếm” chỉ xóa từ khóa. Tự làm mới catalog sau click/reset không tạo thêm lượt tìm kiếm.

1. Mở Tổng quan: giới thiệu hai dataset và trạng thái mô hình thật đang sẵn sàng.
2. Vào Khám phá sản phẩm, chọn Beauty và hồ sơ mẫu. Tìm sản phẩm, xem tên/ảnh và chọn một sản phẩm quan tâm.
3. Bấm “Xem gợi ý” nếu chưa có kết quả; mặc định chỉ hiện SRS. Mở “So sánh ICSRec và SRS” để xem hai danh sách, item chung/khác, ILD, alpha thực dùng và thời gian xử lý. Cả hai dùng cùng pool và cùng quy tắc lọc lịch sử.
4. Mở “Tùy chỉnh gợi ý”, chọn “Tự điều chỉnh”, thử alpha 0,5 và 0,9 rồi “Xem gợi ý”. Chọn số sản phẩm 5/10/20 ở đây; số ứng viên nằm trong “Nâng cao”. “Chi tiết” trên thẻ chứa “Chi tiết điểm gợi ý” để xem relevance và marginal gain thật. Không khẳng định ILD thay đổi đơn điệu theo alpha.
5. Chọn sản phẩm từ một danh sách để nhận gợi ý mới; trọng số không đổi. Mở menu ⋯ và “Khôi phục lịch sử ban đầu” để quay lại đầu vào gốc.
6. Chuyển Sports hoặc mở menu ⋯ → “Bắt đầu với lịch sử trống”. Cold-start dùng thống kê train và được ghi rõ là chưa cá nhân hóa.
7. Mở Kết quả đánh giá: phân biệt số Kaggle toàn tập đã lưu với chỉ số của phiên hiện tại; tải JSON gốc nếu cần.

## Kiểm tra

Từ `webdemo`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements-dev.txt
.\.venv\Scripts\python.exe .\validate_bundle.py --output .\runtime\bundle_validation.json
.\.venv\Scripts\python.exe -m pytest .\tests -q
cd frontend
npm.cmd run build
```

`validate_bundle.py` xác minh checksum và chạy mô hình thật. Test API dùng DB tạm, không ghi đè DB demo. Nhật ký kiểm tra, đo hiệu năng và ảnh trình duyệt được lưu tại `runtime/` khi thực hiện. Xem `TEST_RESULTS.md` để biết các kiểm tra đã chạy trong lần bàn giao.

Kiểm tra trình duyệt dùng Playwright tùy chọn và Chrome/Edge đã cài trên máy. Từ `webdemo`, chạy backend với DB QA trong một terminal riêng:

```powershell
$env:SRS_DATABASE_PATH = 'runtime/qa.sqlite3'
.\Start-Demo.ps1
```

Terminal thứ hai, cũng từ `webdemo`:

```powershell
.\.venv\Scripts\python.exe -m pip install playwright==1.63.0
.\.venv\Scripts\python.exe .\scripts\browser_smoke.py
.\.venv\Scripts\python.exe .\scripts\browser_catalog.py
.\.venv\Scripts\python.exe .\scripts\browser_ux.py
.\.venv\Scripts\python.exe .\scripts\measure_latency.py
```

Script trình duyệt tạo phiên và click thật trong DB QA. Tham số `--browser 'C:\path\to\chrome.exe'` cho phép chỉ định browser khác vị trí mặc định; không cần tải Chromium riêng. Kết thúc kiểm tra bằng `Ctrl+C` ở terminal server và `Remove-Item Env:SRS_DATABASE_PATH` trước khi chạy lại bản demo với DB mặc định.

## Giới hạn cần trình bày đúng

- Beauty có metadata cho 12.101 item; giữ nguyên tên sản phẩm trong dataset, dùng ID khi 7 item thiếu tên gốc. 585 item thiếu giá được ghi rõ. Giá là số liệu lưu trong dataset, không được coi là giá hiện tại hoặc tự đổi sang VND. Ảnh dùng URL gốc, lỗi/thiếu ảnh thì hiển thị ký hiệu dự phòng; cần Internet để tải ảnh chưa được cache bởi trình duyệt. Sports vẫn dùng ID vì chưa có metadata tương ứng.
- Relevance cá nhân hóa là inner product, không phải xác suất. Cold-start dùng số lần xuất hiện trong phần train, được ghi nhãn khác.
- Alpha tự động lấy từ actor; “alpha09” chỉ là cách khởi tạo khi huấn luyện. Kappa được đặt bằng 0 lúc chọn danh sách demo để ổn định; các module dùng eval mode.
- Benchmark hiển thị JSON Kaggle gốc. Demo không tự chạy lại toàn bộ benchmark; số Kaggle có thể khác protocol suy luận ổn định ở local. Baseline Sports chưa rõ nguồn không được trộn vào bảng chính.
- Đã xác minh tương thích cấu trúc checkpoint và dữ liệu local; chưa có hash snapshot input Kaggle để chứng minh giống từng byte. Kernel và kiến trúc dùng cấu hình source local đã kiểm tra.
- Cold-start chưa cá nhân hóa. Click cập nhật lịch sử và tính gợi ý mới, không huấn luyện RL trực tuyến.
- Các API thiết kế cho demo loopback local, chưa có hệ thống đăng nhập, phân quyền hoặc triển khai nhiều người dùng trên Internet.
# Cập nhật luồng theo thực nghiệm bài báo

Chọn dataset và người dùng mẫu, xem lịch sử rồi bấm **Tạo gợi ý**. Hai danh sách ICSRec/SRS dùng cùng lịch sử và tập ứng viên; mở **Xem số liệu** khi cần. Mục **Thêm tương tác thử nghiệm** ở cuối trang chứa tìm kiếm. Tìm kiếm không tự chạy gợi ý; chỉ bấm **Thêm vào lịch sử và cập nhật gợi ý** mới thay đổi đầu vào và suy luận lại. Hướng dẫn dưới đây có thể chứa nhãn cũ; luồng mới và kế hoạch minh chứng nằm trong `PLAN_KIEM_THU_VA_CHUP_ANH_BAO_CAO.md`.

