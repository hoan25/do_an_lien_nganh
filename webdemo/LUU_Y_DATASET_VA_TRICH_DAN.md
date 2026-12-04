# TÀI LIỆU LƯU Ý VỀ NGUỒN GỐC DỮ LIỆU, ÁNH XẠ VÀ TRÍCH DẪN ĐỒ ÁN

Tài liệu này tổng hợp toàn bộ thông tin nguồn gốc, cơ sở toán học và quy chuẩn trích dẫn của bộ dữ liệu thực nghiệm dùng trong đồ án **SRS (Submodularity-aided Reinforcement Learning for Sequential Recommendation)** và hệ thống **Web Demo (SRS Recommendation Lab)**.

---

## 1. Nguồn gốc chính thức của bộ dữ liệu

* **Tên bộ dữ liệu:** Amazon Product Review Dataset (Phiên bản Benchmark 2014, lọc 5-core).
* **Tác giả thu thập & Công bố:** 
  * **GS. Julian McAuley** (Đại học California San Diego - UCSD).
  * **GS. Jure Leskovec** (Đại học Stanford - Stanford Network Analysis Project - SNAP).
* **Trang thông tin chính thức (Landing Page để đưa vào báo cáo):**
  * 👉 **Stanford SNAP:** [https://snap.stanford.edu/data/web-Amazon.html](https://snap.stanford.edu/data/web-Amazon.html)
  * 👉 **UCSD McAuley Lab:** [https://jmcauley.ucsd.edu/data/amazon/](https://jmcauley.ucsd.edu/data/amazon/)

---

## 2. Giải thích kỹ thuật: Vì sao link thư mục bị `403 Forbidden`?

* **Đường dẫn tải file trực tiếp:**
  * File đánh giá 5-core: `http://snap.stanford.edu/data/amazon/productGraph/categoryFiles/reviews_Beauty_5.json.gz`
  * File siêu dữ liệu: `http://snap.stanford.edu/data/amazon/productGraph/categoryFiles/meta_Beauty.json.gz`
* **Lý do bị chặn 403 khi vào thư mục cha (`.../categoryFiles/`):**
  * Thư mục `categoryFiles/` nằm trên máy chủ web của Stanford được cấu hình **tắt tính năng xem danh sách cây thư mục (Directory Browsing / Indexing Disabled)** vì lý do bảo mật máy chủ.
  * Do đó, nếu người dùng truy cập trực tiếp vào URL thư mục, máy chủ sẽ trả về lỗi `403 Forbidden (Access Denied)`.
  * Tuy nhiên, các tệp tin bên trong là tài nguyên học thuật công khai, bất kỳ ai có đường dẫn cụ thể đến file đều được cấp quyền tải trực tiếp (`HTTP 200 OK`).
  * **Lưu ý cho báo cáo:** Luôn dẫn đường link Landing Page chính thức (`https://snap.stanford.edu/data/web-Amazon.html`), không dẫn link thư mục trần.

---

## 3. Bằng chứng toán học về tính liêm chính dữ liệu (100% Khớp thực tế)

Đồ án đã đối chiếu chéo (cross-verify) giữa tệp mã nguồn giải thuật (`Beauty.txt`) và tệp dữ liệu nguyên bản của Amazon (`reviews_Beauty_5.json.gz`), kết quả đạt độ trùng khớp tuyệt đối **100%**:

| Đặc tính đối chiếu | File nén gốc Amazon (`reviews_Beauty_5.json.gz`) | File chuỗi giải thuật (`Beauty.txt`) | Mức độ trùng khớp |
| :--- | :--- | :--- | :--- |
| **Tổng số lượt đánh giá** | 198.502 reviews | 198.502 lượt tương tác | **100.0%** |
| **Số lượng người dùng** | 22.363 users | 22.363 dòng dữ liệu | **22.363 / 22.363 (100%)** |
| **Số lượng sản phẩm** | 12.101 ASINs | 12.101 Item IDs (1..12101) | **12.101 / 12.101 (100%)** |
| **Trật tự chuỗi theo thời gian** | Sắp xếp theo `unixReviewTime` | Trật tự tương tác tuần tự | Khớp hoàn toàn từng item |

### Ví dụ giải mã cụ thể chuỗi của User 1:
Trong `Beauty.txt`, dòng 1 là: `1 1 2 3 4 5`
* **Item #1** (`B004756YJA`): Sơn móng tay *OPI Nail Lacquer, Simmer and Shimmer, 0.5-Fluid Ounce* ($12.0)
* **Item #2** (`B004ZT0SSG`): Sơn móng nứt *OPI Red Shatter Crackle Nail Polish E55 New* ($3.04)
* **Item #3** (`B0020YLEYK`): Kem nền *SKIN79 The Prestige Beblesh Balm BB Cream Diamond Collection* ($14.96)
* **Item #4** (`7806397051`): Bảng che khuyết điểm *WAWO 15 Color Makeup Palette* ($5.04)
* **Item #5** (`B002WLWX82`): Bồn ủ sáp nhiệt *Dr. Scholl's Quick Heat Paraffin Spa Bath* ($47.95)

Toàn bộ thông tin trên được trích xuất trực tiếp từ Amazon Metadata gốc, không có bất kỳ thông tin nào bị ngụy tạo.

---

## 4. Quy chuẩn trích dẫn cho Báo cáo Đồ án / Khóa luận

### A. Danh mục Tài liệu tham khảo (References)
1. R. He and J. McAuley, "Ups and downs: Modeling the visual evolution of fashion trends with one-class collaborative filtering," in *Proceedings of the 25th International Conference on World Wide Web (WWW '16)*, 2016, pp. 507–517.
2. J. McAuley, C. Targett, Q. Shi, and A. van den Hengel, "Image-based recommendations on styles and substitutes," in *Proceedings of the 38th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR '15)*, 2015, pp. 43–52.
3. Stanford Network Analysis Project (SNAP) & Julian McAuley, "Amazon Product Review Dataset (2014 Benchmark)," Stanford University. [Online]. Available: `https://snap.stanford.edu/data/web-Amazon.html`.

### B. Mẫu BibTeX (Dành cho LaTeX)
```bibtex
@inproceedings{he2016ups,
  title={Ups and downs: Modeling the visual evolution of fashion trends with one-class collaborative filtering},
  author={He, Ruining and McAuley, Julian},
  booktitle={Proceedings of the 25th International Conference on World Wide Web},
  pages={507--517},
  year={2016}
}

@inproceedings{mcauley2015image,
  title={Image-based recommendations on styles and substitutes},
  author={McAuley, Julian and Targett, Christopher and Shi, Qinfeng and Van Den Hengel, Anton},
  booktitle={Proceedings of the 38th International ACM SIGIR Conference on Research and Development in Information Retrieval},
  pages={43--52},
  year={2015}
}

@misc{snap_amazon_2014,
  author = {Julian McAuley and Stanford Network Analysis Project (SNAP)},
  title = {Amazon Product Data: Raw Review and Metadata Collection},
  year = {2015},
  howpublished = {\url{https://snap.stanford.edu/data/web-Amazon.html}}
}
```

### C. Đoạn văn mẫu viết vào Chương 3 / Chương 4 (Thực nghiệm & Đánh giá)
> *"Để đánh giá hiệu năng của giải thuật SRS so với các phương pháp cơ sở (ICSRec, Greedy), nghiên cứu sử dụng tập dữ liệu chuẩn **Amazon Beauty** trích xuất từ kho dữ liệu học thuật của GS. Julian McAuley và Dự án Phân tích Mạng lưới Stanford (Stanford SNAP) [1, 2].*
>
> *Tập dữ liệu sử dụng bản lọc **5-core** (`reviews_Beauty_5.json.gz`), đảm bảo mỗi người dùng và sản phẩm đều có ít nhất 5 tương tác. Tổng cộng có **198.502 lượt đánh giá** của **22.363 người dùng** trên **12.101 sản phẩm**. Trình tự tương tác của người dùng được sắp xếp theo nhãn thời gian thực (`unixReviewTime`) phục vụ mô hình tuần tự.*
>
> *Đồng thời, đồ án tiến hành giải mã liên kết giữa mã định danh ma trận với siêu dữ liệu gốc (`meta_Beauty.json.gz`) của Amazon để thu thập tiêu đề sản phẩm thật, danh mục phân cấp và hình ảnh đại diện, phục vụ cho giao diện trực quan hóa trên hệ thống Web Demo."*

---

## 5. Tổ chức tệp tin trong thư mục `webdemo`

* `reviews_Beauty_5.json.gz`: Tệp nén lưu trữ toàn bộ tương tác gốc người dùng Amazon Beauty.
* `meta_Beauty.json.gz`: Tệp nén lưu trữ metadata gốc (ASIN, title, imUrl, price, categories).
* `scripts/extract_real_metadata.py`: Script đọc luồng trực tiếp từ file nén để tạo từ điển sản phẩm.
* `data/beauty_items_metadata.json`: Bảng từ điển sản phẩm chuẩn hóa (12.101 items) phục vụ Backend FastAPI và Frontend React.
* `data/beauty_id2asin_real.json`: Bảng ánh xạ đối soát giữa Integer Item ID và mã ASIN Amazon thật.
