# Nghiệm thu demo — 11/11/2026

Phạm vi: demo local Beauty và Sports, mô hình đã huấn luyện, không huấn luyện lại.

## Luồng sử dụng

1. Mở http://127.0.0.1:8000. Trang Khám phá sản phẩm mở mặc định.
2. Chọn người dùng mẫu.
3. Nhập tên sản phẩm hoặc ASIN trong Beauty, nhấn Enter hoặc Tìm kiếm.
4. Kết quả khớp từ khóa xuất hiện ở bước 2; hai danh sách cuối ICSRec và SRS tự chạy và xuất hiện ở bước 3.
5. Nhấn Xem số liệu để mở bảng số sản phẩm, ILD và thông tin lượt tính. Mặc định số liệu được ẩn.
6. Nhấn Chọn sản phẩm này để thêm tương tác, tính lại cả hai danh sách. Sản phẩm đã tương tác được lọc khỏi gợi ý.

Tìm kiếm không tự thêm tương tác. Hai danh sách dựa trên lịch sử người dùng, không phải xếp hạng cá nhân hóa các kết quả khớp từ khóa. Nếu không có kết quả tìm kiếm, gợi ý theo lịch sử vẫn có thể xuất hiện. Đổi người dùng xóa danh sách cũ khỏi màn hình.

## Kiểm tra

- Backend: 32 kiểm thử đạt.
- TypeScript và Vite build thành công.
- browser_acceptance.py: chọn hồ sơ #2, tìm tên ngẫu nhiên từ metadata thật (ASIN B003BOM1ZO), tự chạy so sánh, ẩn/mở số liệu, chọn sản phẩm và kiểm tra revision mới, đổi người dùng, tìm không có kết quả, desktop/mobile.
- browser_catalog.py: 9 nhóm kiểm tra danh mục và lịch sử.
- browser_smoke.py: 17 nhóm kiểm tra hồi quy đạt. Tổng cộng 32 nhóm kiểm tra trình duyệt, không lỗi JavaScript.
- Báo cáo và ảnh: runtime/acceptance-browser, runtime/catalog-browser, runtime/browser.
- browser_ux.py ghi lại yêu cầu mặc định chỉ SRS của phiên bản trước; dùng browser_acceptance.py cho yêu cầu mới mặc định hai danh sách.

## Giới hạn nghiệm thu

- Beauty và Sports có metadata. Sports đã đối chiếu 296.337 tương tác, 18.357 ID–ASIN không xung đột. 90 sản phẩm thiếu tên dùng Item #ID; 32 sản phẩm thiếu URL ảnh. Tìm tên áp dụng với sản phẩm có tên gốc, ASIN áp dụng cho toàn catalog.
- Ảnh lấy từ URL trong dataset, phụ thuộc nguồn ngoài; có trạng thái tải ảnh và ảnh thay thế khi lỗi.
- ILD là số liệu lượt hiện tại. HR/NDCG/MRR trên trang Kết quả đánh giá là kết quả Kaggle đã lưu, không tính từ một lượt tìm kiếm.
- Khi cập nhật mã nguồn, dừng và chạy lại Start-Demo.ps1 để backend nhận phiên bản mới.

Kết luận: đủ điều kiện nghiệm thu chức năng demo trong phạm vi trên; không đồng nghĩa đã triển khai tìm kiếm cá nhân hóa theo từ khóa hoặc sẵn sàng vận hành production.
