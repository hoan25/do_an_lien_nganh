# Bộ dữ liệu và mô hình cho web demo SRS

**Bộ tài nguyên Beauty/Sports và ứng dụng SRS Recommendation Lab.** Hướng dẫn khởi động frontend/backend nằm trong [RUN_DEMO.md](RUN_DEMO.md). Các mục bên dưới mô tả nguồn gốc và kiểm tra bộ dữ liệu ban đầu.

**Giao diện gọn:** Khám phá sản phẩm ưu tiên tìm kiếm và thẻ sản phẩm, lịch sử thu gọn; cấu hình và so sánh ICSRec/SRS mở khi cần. Tên gốc giữ nguyên, đọc đầy đủ qua “Chi tiết”. Xem hướng dẫn thao tác mới trong RUN_DEMO.

**Cập nhật 17/10/2026:** đã tích hợp tên/ảnh/metadata Beauty, tìm sản phẩm, lưu/tìm lại/xóa lịch sử tìm kiếm và thêm sản phẩm từ tìm kiếm vào lịch sử mô hình. Tên giữ nguyên theo dataset. Kiểm tra ánh xạ tại [METADATA_READINESS.md](METADATA_READINESS.md), kiểm thử tại [TEST_RESULTS.md](TEST_RESULTS.md).

Đã kiểm kê 52 tệp trong `Documents`; kiểm tra 24 checkpoint bằng `torch.load(weights_only=True)`; đối chiếu đủ 33 tệp trong ZIP với bản giải nén bằng SHA-256. Đã đọc hai notebook, các log/JSON, tài liệu chữ và trích xuất văn bản toàn bộ 33 trang của bốn PDF. Các đồ thị PDF được đọc ở lớp văn bản và nguồn LaTeX; chưa kiểm tra từng chi tiết đồ họa.

## Bộ được chọn

| Dataset | Checkpoint SRS | Epoch được lưu | Test samples trong kết quả Kaggle |
|---|---|---:|---:|
| Beauty | `checkpoints/beauty/best_unified_beauty.pt` | 22 | 22.363 |
| Sports | `checkpoints/sports/best_unified_sports.pt` | 57 | 35.598 |

Mỗi dataset đi kèm checkpoint **ICSRec-SAS**, dữ liệu chuỗi và hai map ID. Hai nhóm ICSRec `src_output_do_an` và `src_output_main` giống nhau từng byte; chỉ giữ một bản. Các bản chạy thử 200/500/2.000 mẫu không được chọn làm mô hình demo chính. Toy/MovieLens có ICSRec nhưng chưa có checkpoint SRS trong Documents, nên chưa đóng gói cho so sánh SRS.

`alpha09` nghĩa là **khởi tạo bias actor để alpha gần 0,9**, không phải buộc alpha luôn bằng 0,9. Khi chạy demo, alpha mặc định lấy từ actor đã nạp trọng số.

## Cấu trúc

```text
webdemo/
  checkpoints/beauty/            # ICSRec-SAS + SRS FINAL
  checkpoints/sports/           # ICSRec-SAS + SRS FINAL
  data/                         # Beauty/Sports sequences + identity maps
  results/beauty/                # JSON kết quả Kaggle gốc
  results/sports/
  provenance/notebooks/         # Notebook gốc, chưa thực thi lại
  provenance/logs/              # Hai log hoàn chỉnh 100 epoch
  provenance/reports/           # Báo cáo/LaTeX để tham khảo
  provenance/unverified_baselines/
  provenance/documents_inventory.json
  provenance/pdf_audit.json
  source/                       # Snapshot code hiện tại phục vụ nạp mô hình
  manifest.json                 # Nguồn, cấu hình, SHA-256 của tệp đã sao chép
  validate_bundle.py            # Kiểm tra mô hình và chạy gợi ý CPU thực
  validation_report.json        # Bằng chứng kiểm tra local
  requirements-smoke.txt
```

Tệp gốc trong Documents và mã nguồn dự án được giữ nguyên. `source/` là bản sao code **hiện tại trên máy**, không khẳng định là mã nguồn Kaggle nguyên bản. Script kiểm tra dùng đường dẫn theo vị trí bundle, nên không phụ thuộc các đường dẫn Kaggle/Linux ghi cứng trong snapshot.

## Kiểm tra lại

Trong PowerShell, từ thư mục dự án:

```powershell
& 'C:\Users\20146\AppData\Local\Programs\Python\Python313\python.exe' .\webdemo\validate_bundle.py
```

Python trên PATH hiện trỏ đến MSYS2; dùng interpreter ở trên đã có PyTorch, FAISS và NumPy. Trên máy khác, tạo môi trường riêng, cài `requirements-smoke.txt`, rồi chạy `python validate_bundle.py`. Phiên bản đã thực sự kiểm tra được ghi trong `validation_report.json`; file requirements không phải lockfile của lần huấn luyện Kaggle.

Script xác minh checksum, kiểm tra toàn bộ ID dữ liệu/map, nạp strict cả retriever/submodular/encoder/actor/critic, kiểm tra trọng số hữu hạn và suy luận cho 10 người dùng phân bố trên mỗi dataset. Mỗi người dùng được truy xuất và suy luận hai lần để kiểm tra kết quả ổn định; xác nhận không có item sai ID, trùng hay đã xem.

Để kết quả demo ổn định, kiểm tra dùng `.eval()` và `kappa=0` ở bước chọn. **Đây không phải đánh giá lại toàn bộ benchmark Kaggle.** Không dùng các mẫu smoke test để kết luận chất lượng tổng thể.

## Số liệu gốc được giữ lại

| Dataset | HR@10 | NDCG@10 | MRR@10 | ILD | Coverage |
|---|---:|---:|---:|---:|---:|
| Beauty | 0,089031 | 0,051723 | 0,040324 | 0,566008 | 0,844406 |
| Sports | 0,051857 | 0,029609 | 0,022817 | 0,573561 | 0,818771 |

Đây là số đã lưu trong `results/*`, khớp log và output notebook. Một số bảng/tóm tắt trong báo cáo chứa số cũ. Sports baseline trong `provenance/unverified_baselines/` thiếu lệnh/cấu hình xác nhận phương pháp; cần chạy lại baseline cùng protocol trước khi đưa vào bảng so sánh chính thức trên web.

## Còn thiếu gì và bổ sung thế nào?

### Để demo thuật toán

Không thiếu artifact bắt buộc cho Beauty/Sports. API và giao diện đã hoàn thành, có xử lý seen-item/cold-start, eval mode và tắt exploration khi trình diễn.

### Để giao diện có sản phẩm thật

Beauty đã có `beauty_items_metadata.json` và `beauty_id2asin_real.json`, kiểm chứng đủ 12.101 ID. Sports còn thiếu metadata và map `item_id → ASIN` thật. Các JSON cũ tên `asin2id` vẫn giữ nguyên là identity map để tương thích mô hình; catalog đọc map thật riêng.

Cách bổ sung phần Sports còn thiếu:

1. Kiểm tra bản input dataset `nhhonnguyn/srs-project-data` từng gắn với notebook Kaggle, cùng các script preprocessing; tìm mapping ASIN gốc được dùng khi tạo chuỗi.
2. Nếu có map gốc, xuất map đó và metadata từ đúng nguồn Amazon/phiên bản dữ liệu đã dùng. Lưu tối thiểu `dataset, item_id, asin, title, image_url, category`; giá là tùy chọn.
3. Kiểm tra join theo ID và tỷ lệ metadata bao phủ. Item thiếu metadata vẫn hiển thị ID/placeholder, không gán nhầm tên hoặc ảnh.
4. Nếu mất mapping gốc, cần khôi phục từ đúng dữ liệu thô và thuật toán đánh số ban đầu, đối chiếu chuỗi sinh lại với chuỗi hiện tại. Không thể suy ra ASIN thật chỉ từ các số ID. Trong lúc chưa khôi phục được, tiếp tục demo thuật toán bằng ID.

### Để tái lập chính xác kết quả Kaggle

Chưa có snapshot mã nguồn/dữ liệu input Kaggle và hash gốc; notebook chỉ sao chép dataset rồi gọi script. Trọng số đã nạp khớp và chạy được với dữ liệu local, nhưng điều này chưa chứng minh mọi chuỗi và chi tiết cấu hình giống Kaggle từng byte.

Bổ sung bằng cách tải đúng phiên bản dataset input từ notebook đã lưu, đặc biệt `ICSRec/data`, code mô hình/selector và script `run_icsr.py`; kèm phiên bản phụ thuộc nếu còn log. So sánh SHA-256 với bundle trước khi thay tệp. Một số tham số như kernel `rbf`, số attention heads không lưu trong state_dict; hiện dùng cấu hình code local tương thích. Khi có nguồn gốc, cần xác nhận thêm các tham số đó.

Notebook cho thấy Python 3.12.13, NumPy 2.0.2, faiss-gpu 1.15.1 và rank_bm25 0.2.2; chưa ghi rõ PyTorch. Trọng số đủ cho suy luận nhưng không chứa đầy đủ optimizer/replay/RNG để tiếp tục huấn luyện y hệt phiên cũ.

Không cần bổ sung metadata hay khôi phục optimizer để bắt đầu web demo thuật toán; chỉ cần các phần đó khi mở rộng hiển thị sản phẩm thật hoặc yêu cầu tái lập/chạy tiếp huấn luyện chính xác.
