# Decision Log

## 2026-12-17 — Phase 0: Pivot Proposal & Dataset Selection
* **Vấn đề gặp phải:** Đề tài ban đầu dùng Narou Novel API & Ranking API vướng điều khoản cấm tại `https://dev.syosetu.com/site/guideline/` Mục 4 (*cấm sử dụng dữ liệu API cho phát triển/huấn luyện bất kỳ mô hình Machine Learning nào, ngay cả khi phù hợp mục đích giáo dục*) và không có dataset lịch sử xếp hạng Narou công khai.
* **Phương án lựa chọn:** Người dùng xác nhận chuyển sang đề tài **Phishing Website Detection** sử dụng **PhiUSIIL Phishing URL Dataset (UCI ID 967, CC BY 4.0)**.
* **Môi trường kỹ thuật:** Phát hiện hệ thống có Python 3.14.6 (không có `pip`/`pandas`) và Python 3.13.7 (đầy đủ `pandas 3.0.1`, `numpy 2.4.2`, `scikit-learn 1.8.0`, `matplotlib 3.10.9`). Thống nhất dùng Python 3.13.7 cho toàn bộ dự án.

## 2026-12-17 — Phase 1: Raw Data Audit & Leakage/Bias Findings
* **Hoạt động thực hiện:** Tải nguyên bản zip từ UCI (`src/download_data.py`), lưu vào `data/raw/` không chỉnh sửa, chạy kiểm định chỉ-đọc `src/phase1_audit.py`.
* **Phát hiện quan trọng:**
  1. `URLSimilarityIndex` có giá trị `100.0` cho 100% lớp Legitimate (`134,850/134,850`) → label leakage nghiêm trọng (single-feature AUC = `0.9961`).
  2. `FILENAME` chứa định dạng tên file khác nhau theo lớp (`100%` số ở Legitimate vs `45.3%` tiền tố `mw` ở Phishing) → identifier leakage.
  3. Toàn bộ `134,850` URL Legitimate đều có dạng `https://www.<domain>` (0% có path, 0% `http://`), tạo collection bias mạnh cho các biến URL và `IsHTTPS`.
  4. `31.21%` mẫu Phishing có `LineOfCode <= 5` (`26.11%` có `LineOfCode == 2`), trong khi Legitimate có `min(LineOfCode) = 102` → HTML crawl/availability bias.
  5. Có `4,005` URL trùng lặp sau chuẩn hóa (`43` xung đột nhãn) và cụm domain tập trung cao (`170,411` eTLD+1 duy nhất trên `235,795` dòng).
* **Quyết định tạm thời:** Dừng trước khi làm sạch hoặc huấn luyện mô hình; báo cáo đầy đủ bằng chứng cho người dùng để quyết định phương án xử lý ở Phase 2–4 (loại bỏ leakage features, kiểm tra kịch bản loại bias, bắt buộc group split theo eTLD+1).

## 2026-12-17 — Phase 2: EDA & Bias Quantification
* **Hoạt động thực hiện:** Chạy `src/phase2_eda.py` tạo 6 biểu đồ (`reports/figures/fig01_*.png` đến `fig06_*.png`), kiểm tra biến động trên tập con trang sống (`LineOfCode >= 102`), kiểm tra tương quan đa cộng tuyến và mật độ tập trung domain (`eTLD+1`).
* **Phát hiện chính:**
  1. `76.78%` mẫu Phishing (`77,508 / 100,945`) có `LineOfCode < 102` (thấp hơn min của toàn bộ Legitimate). Khi lọc chỉ xét nhóm `LineOfCode >= 102` (`23,437` Phishing vs `134,850` Legitimate), AUC đơn lẻ của `LargestLineLength` sụp từ `0.8163` xuống `0.5201`, `IsHTTPS` từ `0.7539` xuống `0.5795`, `IsResponsive` từ `0.7685` xuống `0.5808`.
  2. Có `493` dòng URL `http://` nhưng `IsHTTPS == 1`.
  3. Đa cộng tuyến mạnh (`|r| >= 0.85`): `DomainTitleMatchScore`–`URLTitleMatchScore` (`0.961`) và `URLLength`–`NoOfLettersInURL` (`0.956`).
  4. Top 12 `eTLD+1` (chiếm hơn 23,000 dòng) đều là các nền tảng hosting/app miễn phí với `legit_rate = 0%`, khẳng định bắt buộc phải dùng **Group Split theo eTLD+1**.
* **Đề xuất cho Phase 3 (Cleaning & Preprocessing):** Chờ người dùng xác nhận chuyển sang Phase 3 để (1) loại bỏ `URLSimilarityIndex`, `FILENAME`, `Title` (raw text), (2) xử lý 4,005 trùng lặp URL chuẩn hóa & 43 URL xung đột nhãn, (3) chuẩn hóa nhãn `y = 1` cho Phishing và `y = 0` cho Legitimate, (4) thực hiện Group Split theo `eTLD+1` trước mọi thao tác fit scaler/biến đổi.

## 2026-12-17 — Phase 3: Data Cleaning, Deduplication & eTLD+1 Group Split
* **Hoạt động thực hiện:** Chạy `src/phase3_cleaning_split.py`.
* **Vấn đề kiểm chứng thêm:** Phát hiện nguyên nhân của `493` dòng bất nhất `http://` có `IsHTTPS == 1`: do URL phishing chứa chuỗi `https://` bên trong tham số query (ví dụ `?continue=https://accounts.google.com/...`) khiến bộ trích xuất gốc đếm nhầm. Ngoài ra `43` URL xung đột nhãn (`86` dòng) đều là cặp cùng domain xuất hiện 1 lần ở `http://www...` (chết, gắn nhãn `0`) và 1 lần ở `https://www...` (sống, gắn nhãn `1`).
* **Quyết định xử lý:**
  1. Đổi nhãn thành `target = 1` (Phishing) và `0` (Legitimate).
  2. Xóa `86` dòng xung đột nhãn và `3,962` dòng trùng URL chuẩn hóa cùng lớp → còn `231,747` dòng sạch (`170,371` `eTLD+1`).
  3. Loại bỏ `FILENAME`, `URL`, `Domain`, `TLD`, `Title` khỏi feature; giữ `etld1` và `url_norm` làm metadata chia tập.
  4. Chia bằng `StratifiedGroupKFold(n_splits=7)` theo `etld1`: Train `165,529` / Val `33,108` / Test `33,110` (cân bằng đúng `41.83%` Phishing ở cả 3 tập; `0` `eTLD+1` trùng nhau).
  5. Fit `ColumnTransformer` (`log1p + StandardScaler` cho 23 biến lệch phải, `StandardScaler` cho 8 biến liên tục, `passthrough` cho 19 biến nhị phân) **chỉ trên Train**. Giữ `URLSimilarityIndex` trong file sạch tạm thời để định lượng tác động loại bỏ ở Phase 4.

## 2026-12-17 — Phase 4: Feature Analysis & Leakage/Bias Ablation
* **Hoạt động thực hiện:** Chạy `src/phase4_feature_selection.py` chỉ trên `train.csv` và `val.csv` (`test.csv` giữ nguyên chưa chạm tới).
* **Quyết định loại bỏ 4 biến khỏi tập chính (`Set 2: 46 features`):** `URLSimilarityIndex` (target leakage), `IsHTTPS` (collection bias + 493 lỗi query string), `NoOfLettersInURL` (đa cộng tuyến `r=0.956` với `URLLength`), `URLTitleMatchScore` (đa cộng tuyến `r=0.961` với `DomainTitleMatchScore`).
* **Phát hiện đối chứng trên Validation:** Bỏ `URLSimilarityIndex` vẫn giữ `F1 ~ 0.9998` do nhóm HTML crawl (`LineOfCode`, `NoOfExternalRef`, `NoOfSelfRef`...) vẫn phân tách mạnh tập hợp pháp (`LineOfCode >= 102`) với tập phishing (`76.78%` có `LineOfCode < 102`). Khi đánh giá riêng **URL-Only Debiased (`Set 3: 19 features`)**, RF đạt `F1 = 0.9342` (`Recall = 0.8824`) và LR đạt `F1 = 0.9509` (`Recall = 0.9332`), bộc lộ bài toán thực chất để tuning và phân tích lỗi.
* **Đề xuất cho Phase 5:** Huấn luyện & tinh chỉnh `Logistic Regression`, `Decision Tree`, `Random Forest` song song trên cả **Track A (`Set 2: 46 features`)** và **Track B (`Set 3: 19 URL-only features`)**.

## 2026-12-17 — Phase 4b & Phase 5: Rule-Based Heatmaps & Model Development
* **Cập nhật EDA Heatmap theo quy tắc cố định (`src/generate_rule_heatmaps.py`):** Thay thế lựa chọn thủ công 19 biến ở `fig05` bằng hai heatmap chuẩn hóa trên Train: `fig05_correlation_heatmap.png` (Top 20 theo Mutual Information trên Train) và `fig05b_url_only_correlation.png` (đủ 19/19 biến Track B URL-Only).
* **Phát hiện sự cố kỹ thuật & khắc phục (`src/phase5_modeling.py`):** `RandomForest(n_jobs=-1)` dùng `loky` subprocess gặp lỗi gọi `wmic` và nghẽn tiến trình trong Windows sandbox; đã chuyển sang `joblib.parallel_backend("threading", n_jobs=4)` và lưới tuning 2 giai đoạn (`80` cây khi tìm tham số, refit `150` cây cho cấu hình tốt nhất).
* **Mở rộng mô hình theo hướng dữ liệu:** Ngoài 3 mô hình đề xuất (`LogisticRegression`, `DecisionTree`, `RandomForest`), bổ sung `DummyClassifier` (baseline) và `HistGradientBoostingClassifier` (gradient boosting trên dữ liệu bảng).
* **Kết quả chính trên Validation (`test.csv` vẫn khóa):** Trên Track B (19 URL-Only), hiệu năng phân loại phi tuyến vượt trội rõ rệt so với tuyến tính (`HistGradientBoosting` `F1=0.9975`, `PR-AUC=0.9996`; `RandomForest` `F1=0.9949`, `PR-AUC=0.9994`; `DecisionTree` `F1=0.9833`; `LogisticRegression` `F1=0.9517`).

## 2026-12-17 — Phase 6: Final Test Evaluation & Error Analysis
* **Hoạt động thực hiện:** Mở khóa `test.csv` (`33,110` URL, `24,331` `eTLD+1` chưa từng thấy) 1 lần duy nhất qua `src/phase6_evaluation_error_analysis.py`.
* **Kết quả Test Track B (URL-Only 19 biến):** `HistGradientBoosting` đạt `F1=0.9971`, `PR-AUC=0.9994`, `Recall=0.9965`, `Precision=0.9977` (`FP=32`, `FN=49`); `RandomForest` đạt `F1=0.9944`, `PR-AUC=0.9993` (`FP=89`, `FN=65`); `DecisionTree` `F1=0.9843`; `LogisticRegression` `F1=0.9539`.
* **Phát hiện Error Analysis:** `87.76%` (`43/49`) các ca Phishing bị bỏ sót (`FN`) của `HistGradientBoosting` có dạng `https://www.<domain>` không có path (ví dụ `https://www.steamncommurity.ru`, `https://www.parcel-dispatch-dhl.com/`), chứng minh trực tiếp rằng collection bias `https://www.` của tập Legitimate tạo ra điểm mù với các trang phishing typosquatting đặt ở trang chủ `https://www.`. Trong khi `32` ca báo nhầm (`FP`) đều là trang hợp pháp chứa số/gạch ngang (`56.com`, `78s.ch`, `o-2.jp`) hoặc subdomain học thuật nhiều tầng (`u-szeged.hu`, `chula.ac.th`).

## 2026-12-17 — Phase 7: Final Synthesis, Notebooks & Documentation
* **Hoạt động thực hiện:** Hoàn thiện và chạy xác minh 2 notebooks (`01_eda_and_data_audit.ipynb` và `02_preprocessing_modeling_and_evaluation.ipynb`), tổng hợp `reports/final_report.md` và cập nhật `README.md` đầy đủ hướng dẫn tái lập toàn bộ pipeline.
