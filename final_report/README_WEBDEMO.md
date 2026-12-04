# Báo cáo có phần webdemo

Mở **main.pdf** để xem bản đã biên dịch. Nguồn chính là **main.tex**; chạy lệnh biên dịch từ thư mục `final_report` để các đường dẫn tương đối hoạt động đúng.

## Nội dung đã bổ sung

- Mục 4.6, nguồn `chapters/04_webdemo.tex`: phạm vi demo, sự khác nhau giữa vector truy vấn từ lịch sử và tìm kiếm văn bản, kiến trúc React–FastAPI–PyTorch–FAISS–SQLite, quy trình suy luận, giao diện và so sánh trước/sau.
- Mục 5.7, nguồn `chapters/05_webdemo.tex`: kịch bản kiểm thử với thao tác và kết quả cần quan sát, kịch bản Beauty trước/sau, giải thích trường hợp cùng tập sản phẩm nhưng khác thứ tự, minh họa Sports, tính lặp lại và giới hạn nghiệm thu cục bộ.
- Chương 6: bổ sung đóng góp webdemo và hướng phát triển ứng dụng.
- Chèn 10 hình trong `figures/webdemo`. Ảnh Sports được LaTeX trích vùng đầu để dễ đọc; PNG gốc được giữ nguyên. Không sử dụng hai ảnh mobile đã bỏ.
- Nguồn minh chứng tại `evidence/webdemo`: phản hồi API của phiên chụp, ba báo cáo QA và kế hoạch. Các trạng thái dự kiến trong bản kế hoạch được đối chiếu với JSON/README của lần chụp, không tự coi tất cả là kiểm thử đã chạy.

Ảnh xuất phát từ `../webdemo/runtime/report-evidence/2026-11-12_b66cdd/`. Sơ đồ dùng bản `00-architecture.drawio.png` có sẵn, không phải hình trích từ bài báo. Các ảnh trước/sau và số liệu đều thuộc cùng phiên Beauty. Các kiểm thử webdemo được dẫn lại từ bằng chứng đã lưu; lượt chỉnh báo cáo này không chạy lại hay thay đổi thuật toán của ứng dụng.

## Bảng 5.1 và 5.2: nguyên nhân và cách sửa

1. Nguồn ban đầu đã có `\textbf`; sau khi sửa lỗi biên dịch trên bản sao, font nhúng trong PDF xác nhận lệnh này xuất đúng **TeXGyreTermesX-Bold**. Không có bằng chứng font không hỗ trợ chữ đậm.
2. Biên dịch nguyên trạng bằng Tectonic/XeTeX dừng ở lỗi **Command `\Bbbk` already defined**: `newtxmath` được nạp trước `amssymb`. Đã chuyển `newtxmath` xuống sau nhóm gói AMS. Lỗi này ngăn tạo PDF mới; trình xem có thể tiếp tục hiển thị PDF cũ. Không có log lần biên dịch trước của người dùng để xác nhận đó là nguyên nhân duy nhất của hiện tượng đã gặp.
3. Hai đường dẫn `final_report/figures/...` trong trang bìa và hình đường cong huấn luyện bị lặp thư mục khi biên dịch từ `final_report`. Đã thống nhất thành `figures/...`.
4. Nguồn cũ in đậm toàn bộ dòng SRS tái lập/mở rộng, bao gồm cả các chỉ số không lớn nhất. Đã dùng macro `\best{...}` (định nghĩa bằng `\textbf`) cho đúng từng ô, bổ sung chú giải, điều chỉnh độ rộng cột đầu để bảng dễ đọc. Không thay đổi các giá trị số liệu gốc.

| Nhóm so sánh | HR@10 | NDCG@10 | MRR@10 | ILD | Coverage |
|---|---|---|---|---|---|
| Beauty, bảng 5.1 và nhóm Beauty của 5.2 | **0,0959** — ICSRec | **0,0522** — SRS bài báo | **0,0407** — SRS bài báo | **0,5660** — SRS tái lập | **0,8444** — SRS tái lập |
| Sports, nhóm Sports của 5.2 | **0,0519** — SRS | **0,0299** — ICSRec | **0,0232** — ICSRec | **0,5736** — SRS | **0,8188** — SRS |

Chữ đậm biểu thị giá trị lớn nhất đã báo cáo trong phạm vi so sánh; không xác nhận khác biệt có ý nghĩa thống kê hoặc các kết quả từ nhiều nguồn có giao thức hoàn toàn tương đương.

## Biên dịch lại

Trong PowerShell, từ thư mục `final_report`:

```powershell
.\build.ps1
```

Script dùng bản Tectonic portable đã đặt trong dự án, tự chạy các lượt cần thiết và BibTeX. Lần đầu trên máy mới cần mạng để lấy các gói LaTeX. Không cần cài Tectonic vào hệ thống.

Nếu dùng TeX Live/MiKTeX hoặc Overleaf, đặt `main.tex` làm tài liệu chính và chọn **XeLaTeX**. Với terminal có các công cụ này:

```text
xelatex main.tex
bibtex main
xelatex main.tex
xelatex main.tex
```

Sau biên dịch phải kiểm tra tiến trình không có lỗi rồi mở lại `main.pdf`. Muốn tự in đậm một kết quả, đặt số trong `\best{0,0959}` ở chế độ văn bản như các ô hiện tại. Với công thức toán, `\textbf` không thay cho `\boldsymbol` hoặc `\mathbf`.

## Kiểm tra và lưu bản gốc

- Đã biên dịch toàn bộ báo cáo, đối chiếu font đậm trong PDF, vị trí hai bảng, ảnh và liên kết tham chiếu.
- Chi tiết tự kiểm tra nguồn, số liệu minh chứng và font PDF được lưu trong `evidence/report-validation.json`.
- Bản gốc trước sửa nằm tại `../webdemo/runtime/report-original-20261112/`. Bản sao chẩn đoán lỗi biên dịch riêng nằm tại `../webdemo/runtime/report-before-webdemo-20261112/`; file `original-first-error.log` ghi lỗi `\Bbbk`.
- Nội dung thực nghiệm có sẵn được giữ nguyên số liệu. Lượt bổ sung này không phải kiểm toán lại nguồn số liệu Kaggle và mọi trích dẫn của toàn báo cáo.

## Điều chỉnh mục 5.7.1

Đổi tên thành **Kịch bản kiểm thử**; bỏ đoạn mô tả nguồn minh chứng, tệp JSON và bảng đếm các nhóm kiểm thử. Thay bằng tám bước thao tác cụ thể trên Beauty, kết quả cần quan sát và kịch bản tạo gợi ý trên Sports. Các tệp kỹ thuật vẫn được giữ riêng để tra cứu, không trình bày thành nội dung của mục 5.7.1.

## Cỡ chữ hiện tại

Nội dung chính dùng **12 pt** qua `\documentclass[12pt, a4paper]{report}`, giãn dòng 1,5. Các bảng có `\small` dùng khoảng 11 pt; tiêu đề theo cấp mục. Đã điều chỉnh khoảng cách cột và ngắt dòng cho bố cục 12 pt. `main.pdf` / `baocao_12pt.pdf`: PDF 12 pt.


## Rút gọn cấu trúc báo cáo

Báo cáo chỉ đánh số và đưa vào mục lục đến cấp chương, mục lớn (ví dụ 4.2). Các mục con ngắn của Chương 2–5 được gộp thành đoạn văn; phần webdemo dài dùng nhãn in đậm ngay đầu đoạn. Nội dung về kịch bản kiểm thử nằm trực tiếp trong mục 5.7. Nguồn LaTeX và `main.pdf` là bản hiện hành; bản PDF thuận tiện để xem là `baocao_gon_muc.pdf`.
