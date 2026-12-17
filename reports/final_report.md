# Báo Cáo Tổng Kết Đề Tài: Phishing Website Detection (PhiUSIIL Dataset)

**Nguồn dữ liệu:** PhiUSIIL Phishing URL Dataset — UCI Machine Learning Repository (ID 967, License CC BY 4.0)  
**Quy mô:** `235,795` bản ghi gốc (`56` cột) → `231,747` bản ghi sạch sau khử trùng lặp & xung đột nhãn (`170,371` `eTLD+1` duy nhất)  
**Quy ước nhãn mục tiêu:** `target = 1` (**Phishing**), `target = 0` (**Legitimate**)  

---

## 1. Tóm tắt quy trình thực hiện (Phase 0 → Phase 6)

| Giai đoạn | Việc đã thực hiện | Phát hiện / Kết quả cốt lõi |
| :--- | :--- | :--- |
| **Phase 0** | Dựng cấu trúc project, môi trường `Python 3.13.7`, tải nguyên bản ZIP từ UCI kèm SHA-256 (`src/download_data.py`). | Đảm bảo khả năng tái lập và giữ nguyên `data/raw/`. |
| **Phase 1** | Audit schema, missing values, trùng lặp URL chuẩn hóa, phân cụm `eTLD+1`, kiểm tra dấu hiệu leakage (`src/phase1_audit.py`). | `0` NaN; phát hiện `URLSimilarityIndex == 100` ở `100%` Legitimate; `100%` Legitimate có dạng `https://www.` không path; `4,005` URL trùng chuẩn hóa (`43` xung đột nhãn); `web.app`/`firebaseapp.com` chứa hàng nghìn URL phishing. |
| **Phase 2** | EDA, trực quan hóa 7 biểu đồ (`fig01`–`fig06` + `fig05b`), kiểm chứng trên tập con `LineOfCode >= 102` (`src/phase2_eda.py`, `src/generate_rule_heatmaps.py`). | `76.78%` Phishing có `LineOfCode < 102` (`26.11%` đúng `2` dòng). Khi lọc trang sống (`>= 102`), `LargestLineLength` sụp AUC từ `0.8163 → 0.5201`, `IsHTTPS` từ `0.7539 → 0.5795`. Phát hiện `493` lỗi `IsHTTPS=1` ở URL `http://`. |
| **Phase 3** | Loại `86` dòng xung đột + `3,962` dòng trùng, bỏ cột định danh/text thô, chia tập bằng `StratifiedGroupKFold(n_splits=7)` theo `eTLD+1`, fit `log1p + StandardScaler` trên Train (`src/phase3_cleaning_split.py`). | Train `165,529` / Val `33,108` / Test `33,110` (đều `41.83%` Phishing; `0` giao nhau `eTLD+1` hay `url_norm`). |
| **Phase 4** | Xếp hạng Mutual Information trên Train & đối chứng 4 tập features (`Set 0`–`Set 3`) trên Validation (`src/phase4_feature_selection.py`). | Bỏ `URLSimilarityIndex`, `IsHTTPS`, `NoOfLettersInURL`, `URLTitleMatchScore` (`Set 2: 46` features) vẫn đạt `F1 ~0.999` nhờ HTML crawl bias. Chỉ khi bỏ HTML (`Set 3: 19` URL-Only) mới lộ bài toán thực chất. |
| **Phase 5** | Huấn luyện & tinh chỉnh `Dummy`, `LogisticRegression`, `DecisionTree`, `RandomForest`, `HistGradientBoosting` + tối ưu ngưỡng trên Validation (`src/phase5_modeling.py`). | Trên Track B (`19` URL-Only): mô hình phi tuyến vượt trội tuyến tính (`HistGradientBoosting` Val `F1=0.9975`, `RandomForest` `0.9949`, `DecisionTree` `0.9833`, `LogisticRegression` `0.9517`). |
| **Phase 6** | Mở khóa `test.csv` 1 lần duy nhất, chấm điểm, tính Permutation Importance và Error Analysis (`src/phase6_evaluation_error_analysis.py`). | Kết quả Test khớp sát Validation; phân tích lỗi chứng minh tác động thực nghiệm của `https://www.` collection bias lên các ca bỏ sót Phishing (`FN`). |

---

## 2. Kết quả định lượng cuối cùng trên tập Test (`33,110` URL, `24,331` domain `eTLD+1` chưa từng thấy)

| Nhánh Features | Mô hình | Ngưỡng (`Val`) | Accuracy | Precision | Recall | F1 (Phish) | ROC-AUC | PR-AUC | FP | FN |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Baseline | `DummyClassifier` | `0.50` | `0.5817` | `0.0000` | `0.0000` | `0.0000` | `0.5000` | `0.4183` | `0` | `13,850` |
| Track A (`46`) | `LogisticRegression` | `0.48` | `0.9983` | `0.9986` | `0.9973` | `0.9980` | `0.9999` | `0.9999` | `19` | `37` |
| Track A (`46`) | `DecisionTree` | `0.46` | `0.9956` | `0.9944` | `0.9951` | `0.9948` | `0.9992` | `0.9991` | `77` | `68` |
| Track A (`46`) | `RandomForest` | `0.50` | `0.9986` | `0.9996` | `0.9971` | `0.9984` | `1.0000` | `1.0000` | `5` | `40` |
| Track A (`46`) | `HistGradientBoosting` | `0.44` | `0.9992` | `0.9996` | `0.9986` | `0.9991` | `1.0000` | `1.0000` | `5` | `20` |
| Track B (`19` URL-Only) | `LogisticRegression` | `0.42` | `0.9619` | `0.9646` | `0.9435` | `0.9539` | `0.9794` | `0.9820` | `480` | `783` |
| Track B (`19` URL-Only) | `DecisionTree` | `0.50` | `0.9869` | `0.9831` | `0.9855` | `0.9843` | `0.9969` | `0.9958` | `234` | `201` |
| Track B (`19` URL-Only) | `RandomForest` | `0.48` | `0.9953` | `0.9936` | `0.9953` | `0.9944` | `0.9992` | `0.9993` | `89` | `65` |
| **Track B (`19` URL-Only)** | **`HistGradientBoosting`** | **`0.38`** | **`0.9976`** | **`0.9977`** | **`0.9965`** | **`0.9971`** | **`0.9993`** | **`0.9994`** | **`32`** | **`49`** |

---

## 3. Đánh giá mức độ phù hợp và độ tin cậy của PhiUSIIL Dataset

Đây là kết luận trọng tâm của đề tài:

1. **Vì sao điểm số trên benchmark PhiUSIIL thường cao bất thường (`>99.5%`) — và vì sao không nên tin mù quáng?**
   * **Leakage trực tiếp (`URLSimilarityIndex`):** Bằng chứng thực nghiệm cho thấy `100%` URL hợp pháp có giá trị đúng `100.0`.
   * **HTML Crawl & Page-Type Bias:** `100%` trang hợp pháp có `LineOfCode >= 102` (trang chủ doanh nghiệp/tổ chức đầy đủ), trong khi `76.78%` URL phishing có `LineOfCode < 102` (`26.11%` đúng `2` dòng). Mô hình trên Track A dễ dàng dựa vào "trang sống đầy đủ vs trang chết/đơn giản" hơn là dấu hiệu lừa đảo tinh vi.
   * **URL Normalization Bias (`https://www.`):** `100.0%` URL hợp pháp trong tập dữ liệu có dạng trang chủ `https://www.<domain>` (0% có path con). Hệ quả được chứng minh trực tiếp ở Phase 6 Error Analysis: **`87.76%` (`43/49`) các ca Phishing mà `HistGradientBoosting` bỏ sót trên Track B đều là các URL có dạng `https://www.<domain-giả-mạo>` không có path** (ví dụ `https://www.steamncommurity.ru`, `https://www.parcel-dispatch-dhl.com/`).

2. **Kết luận độ tin cậy & Khuyến nghị ứng dụng:**
   * Bộ dữ liệu PhiUSIIL **phù hợp cho mục đích giảng dạy, thực hành kiểm định chất lượng dữ liệu, phát hiện leakage/bias và so sánh mô hình bảng**, đặc biệt khi áp dụng **Group Split theo `eTLD+1`** và **loại bỏ `URLSimilarityIndex`, `IsHTTPS`, và nhóm HTML crawl bias**.
   * Tuy nhiên, mô hình huấn luyện thuần trên PhiUSIIL **chưa sẵn sàng triển khai thực tế (production)** mà không bổ sung dữ liệu URL hợp pháp có **đường dẫn sâu (deep paths như `/login`, `/account`, `/article/...`)** và **không có tiền tố `www.`**, cũng như kiểm tra trên tập phishing sống đa dạng hơn.

---

## 4. Hướng cải thiện trong tương lai
1. **Thu thập bổ sung (Data Augmentation / Balancing):** Bổ sung các URL hợp pháp dạng deep-link (trang con có path, query parameters, không có `www.`) và các URL phishing còn sống đầy đủ HTML để triệt tiêu collection bias.
2. **Đặc trưng ngữ nghĩa & hạ tầng ngoài chuỗi bề mặt:** Kết hợp thông tin tuổi tên miền (WHOIS/RDAP), chứng chỉ TLS issuer, và phân tích thương hiệu nhắm tới (brand/typosquatting distance) để bắt các trang giả mạo `https://www.<typosquat>` như `steamncommurity.ru`.
3. **Đánh giá theo thời gian (Temporal Split):** Kiểm chứng trên dữ liệu thu thập ở các tháng sau để đo độ suy giảm mô hình (concept drift) theo chiến dịch phishing mới.
