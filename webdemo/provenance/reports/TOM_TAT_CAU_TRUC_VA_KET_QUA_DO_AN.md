# TỔNG HỢP TÓM TẮT CẤU TRÚC VÀ KẾT QUẢ ĐỒ ÁN LIÊN NGÀNH
## Đề tài: Tái lập và Mở rộng Mô hình Học tăng cường Hỗ trợ tính Submodular cho Gợi ý Tập hợp Sản phẩm (SRS)

---

## 1. THÔNG TIN CHUNG VÀ TÁC GIẢ

- **Bài báo nghiên cứu cơ sở:** *SRS: Học tăng cường hỗ trợ tính Submodular cho Gợi ý Tập hợp Sản phẩm* (Chuan B. Nguyen, Dung T.K. Ha — ORLab & Khoa Khoa học Máy tính, Trường Công nghệ Thông tin, Đại học Phenikaa, 2025).
- **Mục tiêu Đồ án Liên ngành:**
  1. Nắm vững lý thuyết cực đại hóa Submodular kết hợp với Học tăng cường Soft Actor-Critic (SAC).
  2. Tái lập thực nghiệm (Replication) 100 Epochs trên tập dữ liệu gốc **Amazon Beauty (2014 5-core)** trên môi trường đám mây **Kaggle GPU (NVIDIA Tesla T4)**.
  3. Thử nghiệm mở rộng (Extension) 100 Epochs trên tập dữ liệu mới **Amazon Sports & Outdoors (2014 5-core)** có quy mô lớn hơn ~1.6 lần và độ thưa thớt cao hơn.
  4. Xây dựng bộ công cụ script tự động hóa hạ tầng kỹ thuật giúp mã nguồn linh hoạt trên đa nền tảng (Windows/Linux/Kaggle).

---

## 2. CẤU TRÚC VÀ KIẾN TRÚC HỆ THỐNG SRS

Khung làm việc SRS được thiết kế theo cấu trúc mô-đun 3 giai đoạn nối tiếp nhau nhằm tách biệt quá trình truy xuất ứng viên diện rộng với quá trình tối ưu hóa danh sách gợi ý ở cấp độ tập hợp.

```
[Danh mục Sản phẩm]
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ Giai đoạn 1: Candidate Retrieval (ICSRec/SASRec Frozen) │ ──> Lấy m = 200 ứng viên
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ Giai đoạn 2: Relevance Scoring (FAISS Inner-Product)    │ ──> Điểm số phù hợp r_u(i)
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ Giai đoạn 3: Submodular Slate Optimization              │
│  - Mạng Actor-Critic (SAC): Sinh hành động (α_t, η_t)   │
│  - Hạt nhân tương đồng RBF κ_θ(i, j)                    │
│  - Bộ chọn Tham lam Submodular (Greedy Slate Builder)   │ ──> Danh sách k = 10 sản phẩm
└─────────────────────────────────────────────────────────┘
```

### 2.1. Chi tiết 3 Giai đoạn
1. **Giai đoạn 1 — Candidate Retrieval:** Bộ truy xuất tuần tự dày đặc ICSRec-SAS / SASRec rút gọn toàn bộ kho hàng thành tập $m = 200$ ứng viên dựa trên $h = 20$ sản phẩm tương tác gần nhất của người dùng. Bộ truy xuất này được đóng băng (frozen) hoàn toàn trong suốt quá trình RL.
2. **Giai đoạn 2 — Relevance Scoring:** Điểm tích vô hướng (inner-product similarity) từ chỉ mục FAISS được áp dụng trực tiếp làm điểm phù hợp $r_u(i)$ cho từng ứng viên $i \in V$, không tốn thêm chi phí xếp hạng lại riêng biệt.
3. **Giai đoạn 3 — Submodular Slate Optimization:** Mạng Actor-Critic của thuật toán Soft Actor-Critic (SAC) dự đoán hành động $(\alpha_t, \eta_t)$, truyền vào hàm mục tiêu Submodular để điều khiển bộ chọn tham lam xây dựng danh sách $k = 10$ sản phẩm cuối cùng.

### 2.2. Công thức Toán học Cốt lõi
1. **Hàm mục tiêu phạt Submodular từng cặp (Pairwise Submodular Penalty Objective):**
   $$F_\theta^{\text{sub}}(S \mid u, \alpha) = \alpha \sum_{i \in S} r_u(i) - (1 - \alpha) \sum_{\{i,j\} \subseteq S} \kappa_\theta(i, j)$$
   - $\sum_{i \in S} r_u(i)$: Tổng điểm phù hợp dạng mô-đun của các sản phẩm trong tập $S$.
   - $(1 - \alpha) \sum_{\{i,j\} \subseteq S} \kappa_\theta(i, j)$: Tổng hình phạt dư thừa tính trên tất cả các cặp sản phẩm phân biệt $\{i, j\}$ trong $S$.
   - $\alpha \in [0, 1]$: Trọng số đánh đổi giữa độ phù hợp và độ đa dạng.

2. **Hạt nhân tương đồng sản phẩm RBF (RBF-like Item Similarity Kernel):**
   $$\kappa_\theta(i, j) = \exp \left( - \frac{1 - \cos(e_i, e_j)}{\sigma} \right), \quad \sigma = \exp(\log \sigma)$$
   - $e_i, e_j \in \mathbb{R}^d$: Vector nhúng sản phẩm ($d = 64$).
   - $\cos(e_i, e_j)$: Độ tương đồng góc Cosine giữa 2 sản phẩm.
   - $\sigma > 0$: Tham số tỉ lệ độ rộng hạt nhân RBF có thể học được.

3. **Lợi ích biên và Lựa chọn Tham lam (Marginal Gain & Greedy Selection):**
   $$\Delta_{\text{sub}}(x \mid S) = \alpha_t r_u(x) - (1 - \alpha_t) \sum_{i \in S} \kappa_\theta(i, x)$$
   Khởi tạo $S_0 = \emptyset$, chọn từng sản phẩm $x^* = \arg\max_{x \in V \setminus S} \Delta_{\text{sub}}(x \mid S)$ cho đến khi $|S| = k$.

4. **Chính sách SAC RL & Hàm thưởng Shaped Hit Reward:**
   - Trạng thái: $s_t = \text{MLP}([\text{GRU}([e_{i_\tau}; f_\tau]); \text{MeanPool}(e_{i_\tau})]) \in \mathbb{R}^{128}$.
   - Hành động: $a_t = (\alpha_t, \eta_t) = \sigma(\tilde{a}_t) \in [0, 1]^2$. $\alpha_t$ kiểm soát trọng số đa dạng, $\eta_t$ kiểm soát mức khám phá ngẫu nhiên.
   - Shaped Hit Reward:
     $$R_t = \begin{cases} w_t \left( 1 + \rho \frac{k - 1 - \text{rank}(S_t)}{k} \right), & \text{nếu sản phẩm mục tiêu } \in S_t \\ -p_{\text{miss}}, & \text{ngược lại} \end{cases}$$
     với $\rho = 0.2$ (position bonus) và $p_{\text{miss}} = 0.01$ (miss penalty).

---

## 3. TỔNG HỢP KẾT QUẢ THỰC NGHIỆM ĐỐI CHIẾU

Bảng dưới đây tổng hợp và so sánh chi tiết các chỉ số đo đạc từ **Bài báo gốc (Nguyen & Ha 2025)** và **Kết quả thực nghiệm mới của Đồ án (chạy 100 Epochs trên Kaggle GPU T4)** cho cả 2 tập dữ liệu Amazon Beauty và Amazon Sports:

| Tập dữ liệu | Phương pháp / Mô hình | Môi trường | HR@10 | NDCG@10 | MRR@10 | ILD (Đa dạng) | Coverage (Độ phủ) |
|---|---|---|:---:|:---:|:---:|:---:|:---:|
| **Beauty** | Random Baseline | - | 0.0003 | - | - | - | - |
| **Beauty** | SASRec (Full-ranking) | Baseline | 0.0624 | - | - | - | - |
| **Beauty** | BERT4Rec (Full-ranking) | Baseline | 0.0601 | - | - | - | - |
| **Beauty** | ICSRec top-10 greedy | FAISS $m=200$ | 0.0959 | - | - | 0.5126 | - |
| **Beauty** | **SRS (Bài báo gốc)** | GPU Tác giả | **0.0899** | **0.0522** | **0.0407** | **0.5622** | **0.8440** |
| **Beauty** | **SRS (Đồ án - Chạy mới)** | **Kaggle GPU T4** | **0.0890** | **0.0517** | **0.0403** | **0.5660** | **0.8444** |
| **Sports** | ICSRec top-10 greedy | FAISS $m=200$ | 0.0490 | - | - | 0.5100 | - |
| **Sports** | **SRS (Đồ án - Chạy mới)** | **Kaggle GPU T4** | **0.0519** | **0.0296** | **0.0228** | **0.5736** | **0.8188** |

### 3.1. Thống kê đặc trưng hai tập dữ liệu
| Tập dữ liệu | Số người dùng (Users) | Số sản phẩm (Items) | Số lượng tương tác | Mức độ thưa thớt |
|---|:---:|:---:|:---:|:---:|
| **Amazon Beauty** | 22,363 | 12,101 | 198,502 | Chuẩn gốc bài báo |
| **Amazon Sports & Outdoors** | 35,598 | 18,357 | 296,337 | Lớn hơn ~1.6x, thưa thớt hơn |

---

## 4. ĐÓNG GÓP HẠ TẦNG KỸ THUẬT TRONG ĐỒ ÁN

Toàn bộ các điều chỉnh mã nguồn của đồ án mang bản chất là **các lớp vỏ hạ tầng kỹ thuật (Engineering/Infrastructure Wrappers)** giúp tự động hóa quá trình huấn luyện trên đám mây và tương thích đa nền tảng, **hoàn toàn bảo toàn 100% logic toán học và thuật toán ML/RL cốt lõi** của bài báo SRS gốc.

1. `run_icsr.py`: Script trình thực thi tổng quát nhận tham số linh hoạt `--dataset beauty/sports/...`, `--device cuda/cpu`, `--epochs` cho mọi tập dữ liệu.
2. `create_id_maps.py`: Script tự động khởi tạo các file ánh xạ chỉ mục `asin2id.json` và `id2asin.json` cho tập dữ liệu mở rộng Sports.
3. **Linh hoạt đường dẫn hệ thống:** Thay thế các đường dẫn cứng (`/workspace/repos/...`) bằng các biến môi trường tương đối trong `run_beauty_icsr.py`, `icsr_retriever.py`, `eval_icsrec_fullcat.py`.
4. **Tăng cường tương thích thư viện:** Bổ sung cơ chế `try/except gensim` trong `ICSRec/src/models.py` giúp mã nguồn vận hành ổn định trên các phiên bản PyTorch hiện đại.

---

## 5. PHÂN TÍCH VÀ NHẬN XÉT ĐÁNH GIÁ CHUYÊN SÂU

### 5.1. Đánh giá tính chính xác của quá trình Tái lập (Amazon Beauty)
- Tỷ lệ trúng $HR@10$ của đồ án đạt **0.0890** (tương đương **~99.0%** kết quả bài báo gốc $0.0899$), $NDCG@10$ đạt **0.0517** (~99.0% bài báo gốc $0.0522$) và $MRR@10$ đạt **0.0403** (~99.0% bài báo gốc $0.0407$). Sai số chỉ khoảng **1%** trên cả ba chỉ số chính xác, khẳng định đồ án đã **tái lập gần như hoàn hảo** toàn bộ luồng xử lý và hiệu năng mô hình SRS gốc.
- Chỉ số độ phủ $Coverage$ đạt **0.8444** (gần như trùng khít với bài báo gốc $0.8440$), cho thấy mô hình phủ được hơn **84%** toàn bộ danh mục sản phẩm — một tín hiệu rất tích cực về khả năng khám phá sản phẩm đa dạng.
- Chỉ số độ đa dạng $ILD$ đạt **0.5660** (xấp xỉ bài báo gốc $0.5622$, chênh lệch chỉ $+0.7\%$). Mức sai lệch cực nhỏ này nằm hoàn toàn trong phạm vi dao động tự nhiên của quá trình lấy mẫu ngẫu nhiên trong thuật toán Soft Actor-Critic (SAC).
- **Kết luận:** Quá trình tái lập đạt mức **thành công xuất sắc** với mức tương đồng ~99% trên mọi chỉ số so với bài báo gốc.

### 5.2. Đánh giá khả năng tổng quát hóa trên miền dữ liệu mở rộng (Amazon Sports)
- Chỉ số chính xác $HR@10$ trên tập Sports đạt **0.0519**, đáng chú ý là **cao hơn** cả mức $0.0490$ của bộ truy xuất ICSRec top-10 greedy thuần túy (tăng $+5.9\%$). Đây là kết quả đặc biệt ấn tượng vì nó chứng minh rằng khung SRS không chỉ đa dạng hóa mà còn có khả năng **cải thiện cả độ chính xác** thông qua cơ chế Reinforcement Learning tối ưu hóa slate.
- Chỉ số $NDCG@10$ đạt **0.0296** và $MRR@10$ đạt **0.0228**, cho thấy mô hình không chỉ tìm đúng sản phẩm mục tiêu mà còn đặt chúng ở vị trí xếp hạng cao trong danh sách gợi ý.
- Chỉ số $Coverage$ đạt **0.8188** (phủ hơn **81%** toàn bộ danh mục 18,357 sản phẩm), chứng tỏ mô hình SRS duy trì khả năng khám phá sản phẩm bền vững ngay cả khi không gian sản phẩm mở rộng ~1.6 lần.
- Chỉ số độ đa dạng $ILD$ đạt **0.5736** (tăng $+12.5\%$ so với ICSRec greedy $0.5100$), xác nhận cơ chế phạt Submodular $F_\theta^{\text{sub}}$ phát huy tác dụng đa dạng hóa mạnh mẽ và bền vững trên các tập dữ liệu thưa thớt.

### 5.3. Phân tích sự đánh đổi Đa dạng – Chính xác (Diversity-Relevance Trade-off Analysis)
- **Tập Beauty:** Mô hình SRS chấp nhận giảm nhẹ $7.2\%$ $HR@10$ (từ $0.0959$ của ICSRec greedy xuống $0.0890$) để đổi lấy mức tăng trưởng $+10.4\%$ chỉ số đa dạng $ILD$ (từ $0.5126$ lên $0.5660$). Đây là một tỷ lệ đánh đổi rất hiệu quả: mỗi $1\%$ chính xác bị hy sinh mang lại gần $1.5\%$ đa dạng.
- **Tập Sports:** Mô hình SRS **không phải đánh đổi** mà đạt kết quả **win-win** — vừa tăng $+5.9\%$ $HR@10$ (từ $0.0490$ lên $0.0519$) vừa đồng thời tăng $+12.5\%$ $ILD$ (từ $0.5100$ lên $0.5736$). Kết quả đồng thời cải thiện cả hai chỉ số chứng tỏ rằng trên các tập dữ liệu thưa thớt, cơ chế RL-Submodular thực sự giúp thuật toán thoát khỏi các cực trị cục bộ (local optima) mà phương pháp greedy đơn thuần mắc phải.
- **Ý nghĩa thực tiễn:** Trong ứng dụng thương mại điện tử thực tế, mô hình SRS giúp triệt tiêu hiện tượng gợi ý các sản phẩm trùng lặp ngữ nghĩa (ví dụ: gợi ý 10 chiếc son môi cùng màu), giải quyết hiện tượng "bong bóng lọc" (filter bubble) và nâng cao khả năng khám phá sản phẩm mới cho khách hàng — tất cả mà **gần như không phải hy sinh độ chính xác**, thậm chí trong một số trường hợp còn cải thiện cả hai mặt.
