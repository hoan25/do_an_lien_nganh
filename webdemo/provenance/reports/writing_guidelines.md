# Quy Tắc Viết Báo Cáo Cuối Cùng

## 1. Định Dạng Chung

- Viết bằng **LaTeX**. Không dùng Word.
- Template: chuẩn báo cáo đồ án / khóa luận của trường (nếu có), hoặc dùng `report` class.
- Font: Times New Roman hoặc tương đương LaTeX (`mathptmx`, `newtxtext`).
- Cỡ chữ: 13pt (theo chuẩn trường) hoặc 12pt.
- Line spacing: 1.5.
- Lề: trên 3.5cm, dưới 3.0cm, trái 3.5cm, phải 2.0cm.
- Đánh số trang ở dưới, chính giữa, không đánh số trang ở trang bìa và trang title abstract.
- Chương định dạng ở chính giữa trang.
- các phần như mục lục, bảng phân công công việc, danh sách hình ảnh, danh sách bảng không đánh số thứ tự mà đánh số la mã dạng thường (không phải dạng viết hoa)
- trong phần mục lục cũng phải có bảng phân công công việc, danh sách hình ảnh, danh sách bảng.
- trang bìa sử dụng logo.png, không đánh số, chi tiết xem phenikaa_template_cover.tex
- nếu có từ 2 đoạn văn trở lên trong 1 section/subsection/... thì phải \medskip giữa các đoạn văn.
- để huấn luyện được dataset cần khá nhiều kỹ thuật nên báo cáo hãy nói chi tiết được mấy kỹ thuật đó nhé.
- Label các section


## 2. Ngôn Ngữ Và Văn Phong

- Viết bằng **tiếng Việt**. Thuật ngữ kỹ thuật giữ nguyên tiếng Anh kèm chú thích tiếng Việt lần đầu xuất hiện.
  - Ví dụ: "Tối ưu hóa chính sách cận kề (Proximal Policy Optimization, PPO)"
- Văn phong **học thuật, khách quan**. Không dùng ngôi thứ nhất ("tôi", "em"). Dùng "nghiên cứu này", "hệ thống", "phương pháp đề xuất".
- Viết **đoạn văn liền mạch** (paragraph-based). Mỗi đoạn có câu chủ đề, triển khai, và kết nối sang đoạn tiếp.
- Câu đủ chủ-vị-bổ. Không viết câu cụt, câu quá dài (>3 dòng nên tách).
bỏ ngoặc tiếng anh(ví dụ: các hệ thống gợi ý (Recommender Systems, RS) chỉ viết 1 lần ở DANH MỤC THUẬT NGỮ VÀ VIẾT TẮT)
## 3. Không Lạm Dụng Itemize / Enumerate

- **Không dùng bullet list để thay thế đoạn văn.** Báo cáo học thuật viết bằng prose, không phải slide.
- Chỉ dùng `itemize` / `enumerate` khi:
  - Liệt kê ≥3 phần tử ngắn, song song về cấu trúc (ví dụ: danh sách metric, danh sách module).
  - Liệt kê bước tuần tự mà đoạn văn sẽ gây rối.
- Nếu mỗi item dài hơn 2 dòng → viết thành đoạn văn riêng, không dùng bullet.
- **Tuyệt đối không** lồng bullet quá 2 cấp.

## 4. Hình Ảnh (Figures)

- Mọi hình phải nằm trong `figure` environment với `\caption{}` và `\label{}`.
- Đánh số tự động: `Hình 3.1`, `Hình 4.2`, v.v.
- Caption mô tả đủ ý, người đọc hiểu hình mà không cần đọc bài.
- Hình phải được **tham chiếu trong văn bản** trước khi xuất hiện: "Hình~\ref{fig:architecture} minh họa..."
- Hình vector (PDF/SVG) ưu tiên hơn raster (PNG/JPG). Nếu dùng PNG, resolution ≥ 300 DPI.
- Không để hình trôi nổi quá xa đoạn văn tham chiếu. Dùng `[htbp]` hoặc `[H]` (package `float`).

## 5. Bảng (Tables)

- Mọi bảng phải nằm trong `table` environment với `\caption{}` và `\label{}`.
- Caption bảng đặt **phía trên** bảng (khác với hình đặt phía dưới).
- Dùng `booktabs` package (`\toprule`, `\midrule`, `\bottomrule`). Không dùng đường kẻ dọc.
- Căn phải cho số, căn trái cho text.
- Bảng phải được tham chiếu trong văn bản.

## 6. Công Thức Toán

- Công thức quan trọng dùng `equation` environment có đánh số.
- Công thức phụ hoặc inline dùng `$...$`.
- Giải thích ký hiệu ngay sau công thức: "trong đó $r_t(\theta)$ là tỷ số xác suất..."
- Ký hiệu nhất quán xuyên suốt báo cáo. Định nghĩa một lần, dùng lại.
- cuối công thức phải có dấu "."
## 7. Trích Dẫn Và Tài Liệu Tham Khảo

- Tập trung trích dẫn ở phần mô hình hoá.
- Dùng BibTeX. Style: `IEEEtran` hoặc theo yêu cầu trường.
- Trích dẫn trong văn bản: `\cite{key}` hoặc `\citep{key}`.
- Mọi hình/số liệu lấy từ nguồn khác phải ghi nguồn rõ ràng.
- Tối thiểu 15–20 tài liệu tham khảo cho báo cáo đồ án.

## 8. Code Và Thuật Toán

- Không paste code dài vào báo cáo. Chỉ trích đoạn ngắn minh họa (≤20 dòng).
- Dùng `algorithm2e` hoặc `algorithmic` package cho pseudocode.
- Pseudocode phải có caption, label, và tham chiếu trong văn bản.
- Code lớn đặt trong phụ lục hoặc link đến repository.

## 9. Cấu Trúc Chương

Mỗi chương tuân theo:
- Mở đầu chương: 1–2 đoạn giới thiệu nội dung chương, tại sao chương này cần thiết.
- Thân chương: chia thành section/subsection logic.
- Kết chương (tùy chọn): 1 đoạn tóm tắt chương, dẫn sang chương tiếp.
- Không để section chỉ có 1 subsection (nếu có 3.1 thì phải có 3.2).
- Không để subsection chỉ có 1 đoạn văn ngắn.mỗi subsection phải có ít nhất 2 đoạn văn.

## 10. Lỗi Thường Gặp Cần Tránh

| Lỗi | Cách tránh |
| --- | --- |
| Bullet list thay đoạn văn | Viết prose, chỉ dùng list khi liệt kê ngắn |
| Hình không có caption | Luôn dùng `\caption` + `\label` |
| Hình không được tham chiếu | Viết "như Hình X" trước khi hình xuất hiện |
| Copy-paste bảng số không giải thích | Phân tích ý nghĩa sau mỗi bảng |
| Viết "chúng em", "em" | Dùng "nghiên cứu này", "hệ thống" |
| Thuật ngữ Anh không giải thích | Chú thích tiếng Việt lần đầu |
| Section quá ngắn (<0.5 trang) | Gộp vào section khác hoặc mở rộng |
| Kết luận lặp lại giới thiệu | Kết luận nhấn mạnh đóng góp + hạn chế + hướng phát triển |

## 11. Checklist Trước Khi Nộp

- [ ] Mục lục tự động, đúng số trang
- [ ] Danh mục hình, bảng, thuật ngữ
- [ ] Mọi hình/bảng có caption, label, và tham chiếu
- [ ] Mọi trích dẫn có entry trong bibliography
- [ ] Không có trang trắng thừa
- [ ] Đánh số chương/section nhất quán
- [ ] Spell check tiếng Việt + tiếng Anh
- [ ] In thử PDF kiểm tra layout
