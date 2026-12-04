# ĐÁNH GIÁ PHẢN BIỆN HỌC THUẬT
## Báo cáo Đồ án Liên ngành — Tái lập và Mở rộng Mô hình SRS
**(Submodularity-aided Reinforcement Learning for Product Slate Recommendation)**

*Người thực hiện: Nguyễn Như Hoàn — MSSV 23010001 — Đại học Phenikaa*
*Vai trò đánh giá: Phản biện học thuật (Recommender Systems / Reinforcement Learning)*

---

## 1. Bảng điểm theo tiêu chí

| # | Tiêu chí | Điểm /10 | Lý do chính (trích mục) |
|---|---|---|---|
| 1 | Problem Statement | **8** | Mục 1.1–1.2 có motivation rõ, trích dẫn [2,4,5,7,8], 4 mục tiêu cụ thể, phân định tái lập/mở rộng rõ ngay từ đầu. |
| 2 | Related Work | **4** | Không có chương Tổng quan tài liệu riêng — Mục 1.1 chỉ là đoạn dẫn nhập ngắn, không so sánh SRS với các hướng khác (MMR, DPP, SlateQ...), không phân tích phản biện các công trình liên quan. |
| 3 | Methodology | **6** | Chương 2 chép đầy đủ công thức (1)–(11), có trích dẫn đúng. Nhưng thiếu chi tiết kiến trúc (số lớp MLP, activation), và **Nhận xét 3.1 tự khẳng định "100% logic bảo toàn"** — mâu thuẫn trực tiếp với việc Tóm tắt gọi đây là "mở rộng **mô hình** SRS" (trang iii). Đây chỉ là mở rộng **thực nghiệm/dataset**, không phải mở rộng mô hình — cách đặt tên chưa chính xác. |
| 4 | Experimental Design | **4** | Bảng 1 mô tả dataset đầy đủ, LL2O đúng chuẩn. **Không có baseline nào cho Sports** (Bảng 4 chỉ có 1 dòng Sports, không có ICSRec-greedy đối chứng) — vi phạm trực tiếp yêu cầu "ít nhất 1 baseline trên tập mở rộng". Không đề cập số seed/lần chạy (chỉ 1 lần, không nêu là hạn chế). Thiếu Recall@m. |
| 5 | Results & Analysis | **4** | Bảng số liệu rõ ràng, % chênh lệch với bài báo gốc được tính đúng (99.7%, 99.2%). Nhưng **Mục 4.2 điểm 2 so sánh ILD trực tiếp giữa hai dataset (0.5736 > 0.5660) để kết luận "bền vững"** — so sánh không hợp lệ vì hai không gian embedding khác nhau (ICSRec-SAS riêng cho từng dataset). Không có baseline nên không thể tính trade-off HR/ILD cho Sports như đã làm với Beauty (Bảng 3). Kết luận "chứng minh cơ chế... duy trì tính hiệu quả bền vững" là diễn giải một chiều, thiếu bằng chứng đối chứng. |
| 6 | Engineering Contribution | **5** | 4 đóng góp hạ tầng liệt kê rõ (Mục 3.3). Không có link repo/GitHub, không có hướng dẫn cài đặt/README, không pin phiên bản thư viện cụ thể. `run_icsr.py` được mô tả chỉ như "nhận tham số linh hoạt" — thực tế đây là script triển khai toàn bộ vòng lặp huấn luyện/đánh giá (không chỉ là wrapper mỏng), mô tả hiện tại hơi đơn giản hóa quy mô thật của nó. |
| 7 | Limitations & Future Work | **3** | Mục 5.2 chỉ nêu 2 hạn chế rất hẹp (chưa tinh chỉnh λrank, chưa thử kiến trúc mã hóa khác). **Không hề nhắc đến**: thiếu baseline Sports, một seed duy nhất, thiếu Recall@m, so sánh ILD chéo dataset không hợp lệ. Đây là những hạn chế quan trọng nhất của chính đồ án nhưng không được tự nhận diện — khiến phần kết quả trông chắc chắn hơn thực tế. |
| 8 | Presentation | **5** | Cấu trúc 5 chương mạch lạc, bảng biểu định dạng tốt, trích dẫn IEEE nhất quán. **Danh sách hình vẽ trống hoàn toàn** — không có bất kỳ hình nào (kể cả sơ đồ pipeline hay biểu đồ trade-off, dù bài báo gốc có 2 hình). **Trang bìa vẫn còn để trống "ĐỀ TÀI" và tên giảng viên hướng dẫn** ("TS.") — lỗi này đã được nêu từ rất sớm và vẫn chưa sửa. |

**Điểm trung bình: ~4.9/10** — mức "cần cải thiện đáng kể trước khi bảo vệ", chủ yếu do phần phân tích Sports thiếu chặt chẽ và hình thức còn sơ sài, chứ không phải do chất lượng kỹ thuật cốt lõi (phần tái lập Beauty làm khá tốt).

---

## 2. Nhận xét tổng thể

Đồ án tái lập được mô hình SRS trên Amazon Beauty với độ chính xác cao (99.2–99.7% các chỉ số so với bài báo gốc), là điểm mạnh cốt lõi và đáng tin cậy nhất. Tuy nhiên, phần "đóng góp cốt lõi" mà đồ án tự nhận — thực nghiệm mở rộng trên Amazon Sports — lại thiếu chính hạ tầng so sánh cần thiết (không có baseline greedy top-k, không có Recall@m), khiến các kết luận về "khả năng bền vững" và "đánh đổi hợp lý" chưa có căn cứ định lượng vững chắc, đặc biệt khi so sánh ILD trực tiếp giữa hai dataset là một sai lầm phương pháp luận. Phần Hạn chế hiện chưa phản ánh đúng các giới hạn thực sự của nghiên cứu, và hình thức trình bày (bìa, hình vẽ) cần hoàn thiện trước khi nộp. Với khối lượng sửa chữa vừa phải (chủ yếu là thêm một bảng baseline và viết lại một đoạn phân tích), đồ án hoàn toàn có thể nâng lên mức khá-tốt.

---

## 3. Top 3 điểm mạnh nhất

1. **Tái lập Beauty rất chính xác và trung thực về số liệu** — báo cáo % cụ thể (99.7%, 99.2%) thay vì chỉ nói "gần đúng" chung chung, đúng tinh thần một nghiên cứu tái lập nghiêm túc.
2. **Trình bày lý thuyết đầy đủ, công thức chính xác** — Chương 2 chép đúng và có hệ thống toàn bộ phương trình (1)–(11) từ bài báo gốc, trích dẫn rõ ràng.
3. **Nhận xét 3.1 minh bạch về bản chất đóng góp mã nguồn** — tự nhận đây là lớp vỏ hạ tầng chứ không phải đóng góp thuật toán, đây là một điểm liêm chính học thuật hiếm và đáng khen ở cấp đồ án sinh viên.

---

## 4. Top 3 điểm cần cải thiện gấp trước khi nộp/bảo vệ

1. **Bổ sung baseline ICSRec greedy top-10 cho Sports** (Bảng 4 hiện chỉ có 1 dòng Sports, không có gì để đối chứng). Nếu không kịp chạy thêm thực nghiệm, phải **viết lại toàn bộ đoạn "Khả năng bảo toàn độ đa dạng bền vững"** thành phát biểu thận trọng hơn, không khẳng định "chứng minh" khi chưa có bằng chứng.
2. **Sửa lập luận so sánh ILD trực tiếp giữa hai dataset** — đây là lỗi phương pháp luận, cần thay bằng so sánh trong-dataset hoặc bỏ hẳn câu "cao hơn cả mức 0.5660 trên tập Beauty".
3. **Hoàn thiện hình thức**: điền tên đề tài và giảng viên hướng dẫn ở trang bìa, thêm ít nhất một hình (sơ đồ pipeline hoặc biểu đồ trade-off cho Beauty — dữ liệu đã có sẵn).

---

## 5. Dự đoán câu hỏi phản biện khi bảo vệ

1. *"Bảng 4 không có baseline nào cho Sports — làm sao em biết HR@10 = 0.0519 là hợp lý cho dataset đó, chứ không phải mô hình hoạt động kém?"*
2. *"Em so sánh ILD 0.5736 (Sports) với 0.5660 (Beauty) để nói 'bền vững hơn' — hai giá trị này có cùng đơn vị đo không, khi embedding của hai retriever là khác nhau?"*
3. *"Mục 4.2 nói tổng thời gian huấn luyện+đánh giá 'gần 12 giờ' — nhưng nếu mỗi epoch chỉ mất khoảng 11-16 giây (theo log), 100 epoch chỉ cỡ 20-30 phút mỗi dataset. Con số 12 giờ đến từ đâu, có phải là thời gian chờ do gián đoạn phiên làm việc chứ không phải thời gian tính toán thuần?"*
4. *"Nhận xét 3.1 nói 100% logic thuật toán được bảo toàn nguyên vẹn — vậy vì sao Tóm tắt lại gọi đây là 'mở rộng mô hình SRS' thay vì 'mở rộng thực nghiệm/đánh giá'?"*
5. *"Em đã chạy bao nhiêu seed? Chênh lệch 0.0890 so với 0.0893 của bài báo có ý nghĩa thống kê không, hay chỉ là nhiễu của một lần chạy?"*
6. *"run_icsr.py chỉ là script nhận tham số linh hoạt, hay nó chứa cả vòng lặp huấn luyện/đánh giá mới do em viết? Nếu có, tại sao không được tính là một phần đóng góp kỹ thuật đáng kể hơn?"*
7. *"Tài liệu [3] ghi ICSRec công bố tại RecSys 2024 — em có chắc đúng venue không, hay là WSDM 2024?"*
8. *"Mã nguồn có được công khai (GitHub) để hội đồng/người đọc kiểm chứng không?"*
9. *"α₀ được khởi tạo ở 0.9 — giá trị α thực tế lúc đánh giá (tất định) là bao nhiêu? Có thực hiện ablation với α cố định như Bảng 3 của bài báo gốc không?"*

---

*Đánh giá này dựa trên nội dung file `báo_cáo_đồ_án_liên_ngành.pdf` (bản nộp gần nhất) đối chiếu với bài báo gốc SRS (Nguyen & Ha, 2025) và log thực nghiệm thực tế của đồ án.*
