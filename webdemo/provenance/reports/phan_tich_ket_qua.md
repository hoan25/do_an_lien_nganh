# Phân tích & Đánh giá các kết quả (Outputs) của Đồ án

Sau khi trích xuất và đọc dữ liệu từ file `KetQua_Outputs.zip` (bao gồm các file log và file `results.json`), dưới đây là báo cáo tổng hợp để phân loại rõ ràng đâu là kết quả chính thức dùng cho báo cáo, và đâu là các bản nháp chạy thử nghiệm.

---

## 1. Các kết quả CHÍNH THỨC (Dùng cho Báo cáo / Khóa luận)

Đây là các lượt chạy (runs) hoàn chỉnh và thành công nhất, được train đủ số vòng lặp (100 epochs) trên toàn bộ dữ liệu thực tế.

### A. Bộ dữ liệu Beauty (`beauty_alpha09_final_stdout.log`)
*   **Số lượng người dùng test (n_samples):** 22.363 (Toàn bộ dataset)
*   **Checkpoint tốt nhất:** Đạt được ở Epoch 22.
*   **Chỉ số đánh giá chính:**
    *   `Hit@10`: 0.0890
    *   `NDCG@10`: 0.0517
    *   `MRR@10`: 0.0403
    *   `Coverage`: 0.8444
    *   `ILD` (Độ đa dạng): 0.5660

### B. Bộ dữ liệu Sports (`sports_alpha09_full_stdout.log`)
*   **Số lượng người dùng test (n_samples):** 35.598 (Toàn bộ dataset)
*   **Checkpoint tốt nhất:** Đạt được ở Epoch 57.
*   **Chỉ số đánh giá chính:**
    *   `Hit@10`: 0.0519
    *   `NDCG@10`: 0.0296
    *   `MRR@10`: 0.0228
    *   `Coverage`: 0.8188
    *   `ILD` (Độ đa dạng): 0.5736

> [!IMPORTANT]
> **Tài sản quan trọng:** Hai thư mục `output_beauty_icsr_alpha09_FINAL` và `output_sports_icsr_alpha09_FINAL` chính là nơi lưu trữ trọng số (weights/checkpoints) tương ứng với 2 file log thành công này. Đây là dữ liệu không thể thiếu nếu bạn muốn biểu diễn hoặc báo cáo kết quả.

---

## 2. Các kết quả NHÁP / THỬ NGHIỆM (Không dùng để báo cáo)

Tất cả các thư mục output khác đều là các phiên bản chạy thử (test code) trong quá trình phát triển (development). Chúng không có sai sót về mặt thuật toán, nhưng bị dừng sớm hoặc cố ý giới hạn lượng dữ liệu để code chạy nhanh hơn.

### A. Các thư mục đuôi `_icsr` (Smoke Test)
*   **File:** `output_beauty_icsr`, `output_sports_icsr`
*   **Tình trạng:** Chỉ chạy thử nghiệm trên **đúng 200 users**.
*   **Mục đích:** Đây là chế độ "smoke test" (như được ghi chú trong code `run_icsr.py`) dùng để kiểm tra nhanh xem code có bị lỗi cú pháp hay không.

### B. Các thư mục đuôi `_full` (Mini Test)
*   **File:** `output_beauty_full`, `output_sports_full`
*   **Tình trạng:** Giới hạn chạy thử trên **500 users**.
*   **Mục đích:** Thử nghiệm xem các chỉ số có tăng trưởng đúng hướng sau vài epochs hay không trước khi cắm máy chạy thật.

### C. Thư mục `output_beauty_paper`
*   **Tình trạng:** Chạy với cấu hình lớn hơn một chút nhưng cũng bị ngắt giữa chừng ở mức **2.000 users**. 
*   **Kết quả:** Chỉ số `Hit@10` chỉ đạt khoảng 0.04 (thấp hơn nhiều so với bản chính thức 0.0890).

---

## 3. Tổng kết

1. **Giữ lại và sử dụng:** Chỉ cần quan tâm đến 2 file `.log` chứa kết quả chạy và 2 thư mục có chữ `_FINAL` chứa mô hình.
2. **Lưu trữ:** Mọi thứ kể trên (cả bản chính thức lẫn bản nháp) hiện đã được nén an toàn trong file `KetQua_Outputs.zip` nằm tại thư mục `Documents`. Bạn không cần phải xóa chúng, nhưng khi viết báo cáo thì chỉ lấy số liệu từ Mục 1.
