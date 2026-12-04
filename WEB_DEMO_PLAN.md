# Kế hoạch phát triển SRS thành web demo

Ngày khảo sát: 15/10/2026. Phạm vi: thư mục dự án hiện tại. Đây là kế hoạch triển khai, chưa phải ứng dụng đã chạy.

## 1. Kết luận và phạm vi đề xuất

Xây dựng **SRS Recommendation Lab**: web demo tiếng Việt giúp người xem chọn một lịch sử tương tác, so sánh gợi ý ICSRec với SRS và quan sát đánh đổi giữa độ liên quan và độ đa dạng.

MVP dùng Beauty trước; mở rộng Sports sau khi có bộ checkpoint tương ứng. Toys và MovieLens đưa vào màn hình thống kê trước, chỉ bật suy luận khi đủ mô hình và cấu hình. Không cần huấn luyện trong mỗi lần người dùng bấm nút.

Ưu tiên một demo nghiên cứu trung thực với dữ liệu. Chưa triển khai thanh toán, tài khoản khách hàng hay danh mục sản phẩm thương mại. Có thể bổ sung trải nghiệm cửa hàng sau khi khôi phục ánh xạ ID và metadata thật.

## 2. Dữ liệu thực tế

Đã đọc và thống kê tất cả dòng trong bốn file chuỗi tương tác và toàn bộ bốn file JSON ánh xạ. Đã lập danh mục và phân tích cú pháp 41 file Python, đọc các luồng suy luận, huấn luyện, đánh giá và kiểm thử liên quan. Ảnh trong ICSRec/pics là tài sản minh họa của repository; chưa kiểm chứng chúng là ảnh sản phẩm gắn với các ID dữ liệu.

| Tập dữ liệu | Người dùng | Item phân biệt | Tương tác | Độ dài chuỗi min–max |
|---|---:|---:|---:|---:|
| Beauty | 22.363 | 12.101 | 198.502 | 5–204 |
| Sports_and_Outdoors | 35.598 | 18.357 | 296.337 | 5–296 |
| Toys_and_Games | 19.412 | 11.924 | 167.597 | 5–550 |
| ml-1m | 6.040 | 3.416 | 999.611 | 18–2.277 |

Kiểm tra toàn bộ file không phát hiện dòng sai định dạng số, dòng thiếu item hoặc ID người dùng trùng trong cùng tập. Đây là kiểm tra cấu trúc, không xác minh lại nguồn gốc hay thứ tự thời gian với dữ liệu gốc.

Định dạng mỗi dòng: `user_id item_id_1 item_id_2 ...`. File không chứa timestamp, rating, tên, giá, danh mục hay URL ảnh. ID chỉ có ý nghĩa trong tập dữ liệu tương ứng.

Các map Beauty có 12.101 phần tử; Sports có 18.357 phần tử. Cả bốn map đều là identity mapping, ví dụ `"1": 1` hoặc `"1": "1"`, không phải mã ASIN Amazon thật. Toys và MovieLens chưa có map JSON trong thư mục.

Số item MovieLens thực tế là 3.416, khác `expected_items=3706` trong `run_icsr.py`. Số liệu giao diện phải lấy từ thống kê file, không lấy từ hằng số này.

Chưa tìm thấy checkpoint `.pt`, `.pth`, `.safetensors`, kết quả chạy `results.json` hoặc FAISS index lưu sẵn trong cây dự án đã kiểm kê. README dẫn đến Hugging Face; lần truy cập bằng công cụ web chưa đọc được nội dung, nên chưa xác minh checkpoint từ xa có đủ và tương thích.

## 3. Thành phần có thể tái sử dụng

| Thành phần | Vai trò trên web |
|---|---|
| `retrieval/icsr_retriever.py` | Mã hóa lịch sử bằng ICSRec-SAS, truy xuất ứng viên qua FAISS |
| `retrieval/two_stage_pipeline.py` | Kết nối truy xuất, policy và chọn danh sách |
| `retrieval/unified_pipeline.py` | Policy alpha/kappa và kiểu kết quả |
| `models/submodular.py` | Hàm mục tiêu độ liên quan và phạt tương đồng |
| `algorithms/greedy_selector.py` | Chọn tối đa k item theo hàm mục tiêu và ngân sách |
| `utils/encoders.py` | Mã hóa trạng thái từ lịch sử |
| `utils/metrics.py` | HR, NDCG, MRR, ILD, Coverage |
| `interaction/logger.py` | SQLite lưu session, impression, click và các sự kiện |
| `run_icsr.py` | Tham khảo cách khởi tạo và nạp thành phần mô hình |

Luồng thực tế phù hợp cho demo là `lịch sử → ICSRec/FAISS → policy → submodular greedy → danh sách`. Không cần một reranker văn bản riêng. `search(query=...)` trong pipeline hiện không dùng nội dung query; không thiết kế ô tìm kiếm ngôn ngữ tự nhiên như thể tính năng này đã tồn tại.

## 4. Việc phải xử lý trước khi kết nối giao diện

1. **Chuẩn hóa đường dẫn.** Retriever dùng `/workspace/repos/ICSRec`; `run_icsr.py` và `create_id_maps.py` mặc định tìm ICSRec ở thư mục cha, trong khi bản hiện tại đặt ICSRec bên trong dự án. Dùng một cấu hình chung lấy mặc định từ project root; hỗ trợ biến môi trường. `run_sports_paper.py` cũng chứa đường dẫn Python và cwd gắn với một máy.
2. **Khôi phục đủ trọng số.** Cần checkpoint ICSRec và checkpoint SRS chứa submodular, state_encoder, actor. Kiểm tra dataset, kích thước embedding, số item, index padding/mask và cấu hình lịch sử. Không dùng policy ngẫu nhiên rồi gắn nhãn “SRS đã huấn luyện”.
3. **Suy luận ổn định.** `UnifiedRLPolicy.act(deterministic=True)` vẫn xuất kappa khác 0; selector dùng kappa để lấy mẫu ngẫu nhiên. Tại chế độ so sánh, đặt exploration bằng 0 và đưa các module vào `.eval()`, dùng inference mode. `StateEncoder` có dropout nên chỉ `no_grad()` chưa đủ.
4. **Thống nhất loại item đã xem.** `batch_evaluate()` có lọc seen_ids nhưng `search()` hiện chưa lọc. Tạo một đường suy luận chung, mang cả lịch sử đầy đủ để loại item và cửa sổ lịch sử để mã hóa. Truy xuất dư ứng viên trước khi lọc để hạn chế danh sách quá ngắn.
5. **Xử lý đầu vào rỗng và không hợp lệ.** Chặn ID ngoài catalog; xử lý lịch sử sau lọc trở thành rỗng trước phép gán `seq[-len(h):] = h`. Cold-start dùng phổ biến tính từ phần train và ghi rõ chế độ fallback.
6. **Không dùng cấu hình dùng chung có thể thay đổi theo request.** Alpha, k và số ứng viên là tham số request; tránh gán `pipeline.fixed_alpha` hay `slate_size` trên singleton khi phục vụ nhiều người dùng.
7. **Giải thích đúng điểm số.** Relevance là điểm inner product, không phải xác suất thích. `submodular_score` hiện là điểm toàn danh sách được lặp trên từng kết quả; cần tách `slate_score` với marginal gain của từng bước.
8. **Tách ngân sách thuật toán khỏi tiền.** Item cost hiện mặc định 1; chưa có giá thật. Không hiển thị đơn vị VND/USD cho budget. Một số loader có giá proxy từ rating, không dùng làm giá bán.
9. **Rà soát kiểm thử.** Python trên PATH là MSYS2 và thiếu pytest; lệnh `python -m pytest -q` chưa chạy được test. Một nhóm test còn import `data.amazon_v2_loader`, file không có trong bản hiện tại. Cần tạo môi trường riêng và ghi nhận các test cũ không còn phù hợp trước khi sửa.

## 5. Trải nghiệm demo

### Màn hình tổng quan

Hiển thị thống kê dữ liệu, sơ đồ pipeline, dataset đang hoạt động, trạng thái sẵn sàng của mô hình và nguồn kết quả benchmark. Số trong README chỉ ghi là kết quả được báo cáo, không trộn với số đo lại.

### Màn hình khám phá gợi ý — trọng tâm MVP

- Chọn người dùng mẫu hoặc dựng chuỗi lịch sử bằng ID hợp lệ.
- Hiển thị lịch sử theo thứ tự và nút đặt lại phiên.
- Chọn k trong các mức 5/10/20; mặc định lấy 200 ứng viên, k=10.
- Chọn “Alpha do mô hình quyết định” hoặc “Tự điều chỉnh”; alpha cao ưu tiên relevance, alpha thấp tăng mức phạt tương đồng.
- Hai cột: ICSRec top-k và SRS, dùng cùng pool ứng viên và quy tắc loại item đã xem.
- Thẻ item hiển thị ID, thứ hạng, điểm relevance và dấu nhận biết item chung/khác giữa hai danh sách.
- Hiển thị alpha thực dùng, ILD và thời gian xử lý; mở bảng giải thích từng bước chọn khi cần.
- Click một item thêm nó vào lịch sử phiên và tạo gợi ý tiếp theo. Đây là cập nhật đầu vào, chưa phải huấn luyện RL trực tuyến.

Khi thiếu metadata, dùng nhãn “Item #123” và ảnh placeholder trung tính. Chỉ dùng tên/ảnh thật sau khi chứng minh được ánh xạ item; không ghép ngẫu nhiên ảnh sản phẩm vào ID.

### Màn hình đánh giá

So sánh ICSRec, greedy alpha cố định và SRS trên cùng tập người dùng, cùng split, k và chính sách seen-item. Hiển thị HR@k, NDCG@k, MRR@k, ILD và Coverage; cho tải kết quả cùng cấu hình chạy.

Giữ quy tắc leave-last-2-out: train bỏ hai item cuối, validation dự đoán item áp chót, test dự đoán item cuối. Target chỉ phục vụ đánh giá, không đưa vào lịch sử hay chèn vào pool khi đánh giá.

ILD giữa các phương pháp phải dùng cùng embedding tham chiếu, ví dụ embedding ICSRec. Coverage là chỉ số tổng hợp trên nhiều danh sách, mẫu số là số item thật, loại padding/mask. Không trình bày Coverage của một phiên như benchmark toàn tập. Tăng diversity không bảo đảm tăng HR; không chọn ví dụ thuận lợi rồi kết luận chất lượng toàn hệ thống.

## 6. Kiến trúc đề xuất

Frontend React + TypeScript; backend Python FastAPI; tái sử dụng PyTorch và FAISS; SQLite lưu phiên và tương tác. React phù hợp màn hình so sánh nhiều trạng thái; FastAPI giữ phần ML trong Python và cung cấp API có schema. Tài liệu chính thức: https://react.dev/ và https://fastapi.tiangolo.com/.

```mermaid
flowchart LR
    UI[Web React] --> API[FastAPI]
    API --> S[Recommendation service]
    S --> R[ICSRec + FAISS]
    R --> G[Policy + submodular greedy]
    G --> API
    API --> DB[(SQLite sessions và events)]
    DATA[Chuỗi tương tác và checkpoints] --> S
    JOB[Đánh giá offline] --> RESULT[Kết quả kèm cấu hình]
    RESULT --> API
```

Nạp model một lần lúc khởi động và cache theo dataset/checkpoint; không nạp lại mỗi request. Ban đầu chạy một dataset, một backend process để đơn giản hóa bộ nhớ và kiểm thử. Đánh giá tập lớn chạy ngoài request suy luận. MVP chạy local; triển khai public sau khi đo RAM, thời gian khởi động và latency thực tế.

Cấu trúc bổ sung dự kiến:

```text
backend/
  app.py
  config.py
  schemas.py
  services/recommendation.py
  services/catalog.py
  services/evaluation.py
frontend/
  src/pages/
  src/components/
  src/api/
scripts/
  audit_demo_data.py
  prepare_demo.py
artifacts/
  manifest.json
  benchmarks/
tests/
  test_inference_contract.py
  test_api.py
```

Manifest ghi dataset, hash dữ liệu/map/checkpoint, kiến trúc, history length, số item, phiên bản phụ thuộc và nguồn artifact. Giữ mã nghiên cứu hiện có; chỉ refactor các điểm tích hợp cần thiết.

## 7. API dự kiến

| API | Chức năng |
|---|---|
| `GET /api/health` | Trạng thái dịch vụ và model sẵn sàng |
| `GET /api/datasets` | Thống kê và chế độ khả dụng từng dataset |
| `GET /api/users?dataset=beauty&cursor=...` | Danh sách người dùng mẫu, phân trang |
| `GET /api/users/{id}/history?dataset=beauty&split=test` | Lịch sử đúng split; tách target khỏi đầu vào suy luận |
| `GET /api/items?dataset=beauty&ids=1,2,3` | Nhãn hiển thị và metadata nếu có |
| `POST /api/sessions` | Tạo phiên tương tác |
| `POST /api/recommendations/compare` | Tính hai danh sách trên cùng ứng viên |
| `POST /api/events` | Ghi click/impression gắn phiên và lần gợi ý |
| `GET /api/benchmarks` | Đọc kết quả đánh giá đã chạy và provenance |

Request so sánh chứa dataset, session_id hoặc history_ids, k, candidate_count, alpha_mode và alpha khi chỉnh tay. Response chứa request_id, model_version, mode, hai danh sách, alpha_used, slate_score, ILD, latency và số ứng viên sau lọc. Kiểm tra biên alpha [0,1], giới hạn k/history/candidate_count, loại ID lặp ở pool và trả lỗi rõ khi thiếu model.

## 8. Lộ trình và đầu ra nghiệm thu

Ước lượng cho một người phát triển; chưa bao gồm thời gian huấn luyện lại hoặc khôi phục metadata.

| Giai đoạn | Công việc | Đầu ra nghiệm thu | Ước lượng |
|---|---|---|---|
| 1. Chuẩn hóa dữ liệu/môi trường | Sửa đường dẫn, môi trường Python, audit, manifest, kiểm tra checkpoint | Đọc đúng Beauty và nạp đủ model; báo rõ artifact thiếu | 1–2 ngày |
| 2. Đóng gói suy luận | Tách service, deterministic, seen filtering, cold-start, cùng candidate pool | Script chạy hai phương pháp trên một lịch sử, kết quả ổn định | 2–3 ngày |
| 3. Backend | API, schema, session, SQLite logger | Luồng tạo phiên → gợi ý → click → gợi ý mới chạy được | 1–2 ngày |
| 4. Frontend | Tổng quan, lịch sử, hai cột, alpha, biểu đồ và trạng thái lỗi | Người xem hoàn thành kịch bản demo không cần terminal | 2–3 ngày |
| 5. Đánh giá và đóng gói | Benchmark đồng nhất, kiểm thử tích hợp, hướng dẫn chạy | Bản demo local tái lập được và bảng kết quả có provenance | 1–2 ngày |

Tổng dự kiến 7–12 ngày công nếu đã có checkpoint hợp lệ. Nếu chưa có, vẫn làm được phần thống kê và giao diện bằng dữ liệu fixture ghi rõ; mốc nghiệm thu SRS thực phải chờ checkpoint hoặc huấn luyện hoàn tất. Không tự động tải dữ liệu lớn hay chạy huấn luyện dài chỉ để hoàn thành phần kế hoạch.

## 9. Tiêu chí hoàn thành

- Mô hình và ID tương thích; thiếu model báo đúng trạng thái, không trả kết quả giả dưới tên SRS.
- Cùng request và checkpoint cho cùng thứ tự kết quả trong chế độ so sánh, không cần reset random seed toàn tiến trình.
- Không có padding, ID ngoài catalog, item trùng hoặc item đã xem trong kết quả khi bật loại seen-item.
- Alpha của hai phiên đồng thời không ảnh hưởng nhau.
- Cold-start và lịch sử toàn ID không hợp lệ được xử lý có chủ đích.
- Benchmark không rò target và dùng chung protocol/embedding đo ILD; file kết quả gắn model và dữ liệu cụ thể.
- Kiểm thử đầu-cuối cho luồng chọn user → so sánh → click → lịch sử thay đổi → gợi ý lại.
- Đo p50/p95 sau warm-up trên máy demo; mục tiêu ban đầu p95 dưới 2 giây với một người dùng, cần xác minh bằng đo thực tế.
- Có hướng dẫn khởi động local, vị trí artifact và kịch bản thuyết trình khoảng 3–5 phút.

## 10. Thứ tự triển khai tiếp theo

Bắt đầu bằng đường dẫn thống nhất và kiểm tra bộ checkpoint Beauty, sau đó xây dựng service suy luận có thể kiểm thử độc lập. Khi service trả được hai danh sách trung thực và ổn định, nối API và giao diện. Đây là điều kiện quan trọng nhất để demo chứng minh được đóng góp của SRS.
