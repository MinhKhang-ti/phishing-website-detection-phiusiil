# Phase 4: Feature Analysis & Feature Selection Report

**Script tái lập:** `src/phase4_feature_selection.py`  
**Log số liệu & manifest:** `reports/logs/phase4_feature_selection.json`  
**Biểu đồ:** `reports/figures/fig08_phase4_feature_ranking_and_ablation.png`  
**Nguyên tắc chống rò rỉ:** Mọi phân tích xếp hạng, Mutual Information và so sánh đối chứng chỉ được thực hiện trên **`train.csv` (`165,529` dòng)** và **`val.csv` (`33,108` dòng)**; hoàn toàn **không chạm vào `test.csv`**.

---

## 1. Đánh giá mức độ liên quan với target (`Phishing = 1`) trên tập Train
* Top biến theo **Mutual Information (MI)** trên Train (50,000 mẫu phân tầng):
  1. `URLSimilarityIndex`: `MI = 0.6634`, `AUC = 0.9961`, `r = -0.8594` *(Target Leakage)*
  2. `LineOfCode`: `MI = 0.5942`, `AUC = 0.9886` *(HTML Content)*
  3. `NoOfExternalRef`: `MI = 0.5599`, `AUC = 0.9886` *(HTML Content)*
  4. `NoOfImage`: `MI = 0.5315`, `AUC = 0.9754` *(HTML Content)*
  5. `NoOfSelfRef`: `MI = 0.5223`, `AUC = 0.9715` *(HTML Content)*
  6. `NoOfJS`: `MI = 0.4881`, `AUC = 0.9663` *(HTML Content)*
  7. `LargestLineLength`: `MI = 0.4745`, `AUC = 0.8391` *(HTML Content — sụp mạnh ở nhóm HTML có ít nhất 102 dòng theo Phase 2)*
  8. `NoOfCSS`: `MI = 0.4335`, `AUC = 0.9529` *(HTML Content)*

---

## 2. Danh sách các biến bị loại và lý do

| Feature bị loại | Nhóm rủi ro | Lý do loại bỏ |
| :--- | :--- | :--- |
| **`URLSimilarityIndex`** | Nguy cơ rò rỉ | 100% mẫu hợp lệ và 786 mẫu phishing trong tệp gốc có chỉ số 100. Chưa xác minh được danh sách tham chiếu. |
| **`IsHTTPS`** | Thiên lệch thu thập | 493 URL HTTP bị đánh dấu HTTPS, 305 trường hợp chứa https:// trong truy vấn. |
| **`NoOfLettersInURL`** | Đa cộng tuyến (`|r| = 0.956`) | Tương quan cực mạnh với `URLLength`; giữ `URLLength` và `LetterRatioInURL`. |
| **`URLTitleMatchScore`** | Đa cộng tuyến (`|r| = 0.961`) | Gần như trùng thông tin với `DomainTitleMatchScore`, đồng thời nhạy hơn với độ dài path ở nhóm Phishing. |

---

## 3. So sánh hiệu năng trên Validation (Domain `eTLD+1` chưa từng thấy)

Sử dụng hai mô hình chẩn đoán cố định (`Logistic Regression` với Train-only preprocessor và `Random Forest` mặc định bảo thủ) để kiểm tra mức độ phụ thuộc vào leakage/bias qua 4 tập features:

| Tập Features | Số biến | LR Acc | LR F1 (Phish) | LR PR-AUC | RF Acc | RF F1 (Phish) | RF PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Set 0:** All candidates (có `URLSimilarityIndex`) | `50` | `0.9998` | `0.9998` | `1.0000` | `0.9999` | `0.9999` | `1.0000` |
| **Set 1:** Bỏ `URLSimilarityIndex` | `49` | `0.9998` | `0.9998` | `1.0000` | `0.9999` | `0.9999` | `1.0000` |
| **Set 2:** Clean Core (bỏ leakage + `IsHTTPS` + đa cộng tuyến) | `46` | `0.9992` | `0.9991` | `1.0000` | `0.9988` | `0.9985` | `1.0000` |
| **Set 3:** URL-Only Debiased (bỏ toàn bộ HTML crawl features) | `19` | `0.9597` | `0.9509` | `0.9831` | `0.9480` | `0.9342` | `0.9962` |

### Nhận xét khoa học quan trọng từ bảng so sánh
1. Bỏ URLSimilarityIndex không làm thay đổi F1 đã làm tròn của hồi quy logistic (0,9998) hay Random Forest (0,9999). Các đặc trưng còn lại vẫn phân biệt rất mạnh hai lớp trong bộ dữ liệu này.
2. Khi bỏ 27 đặc trưng trang web, F1 validation của Random Forest giảm từ 0,9985 xuống 0,9342 ở Phase 4. Cùng 19 đặc trưng URL, Phase 5 chọn cấu hình khác cho Random Forest (0,9949) và đạt 0,9975 với HistGradientBoosting.

---

## 4. Đề xuất cấu hình cho Phase 5 (Model Development)
Để đảm bảo báo cáo khoa học, trung thực và có chiều sâu phân tích lỗi:
* Huấn luyện và so sánh đầy đủ 3 mô hình (`Logistic Regression`, `Decision Tree`, `Random Forest`) trên **cả hai nhánh features chính thức**:
  1. **Track A — `Set 2: Clean Core (46 features)`** *(đại diện dữ liệu URL + HTML đã loại leakage trực tiếp, `IsHTTPS` và đa cộng tuyến)*.
  2. **Track B — `Set 3: URL-Only Debiased (19 features)`** *(đại diện kịch bản phân loại trước khi crawl HTML, tránh hoàn toàn HTML crawl-failure bias — là tâm điểm để tuning ngưỡng/siêu tham số, so sánh Recall Phishing và phân tích False Positive / False Negative ở Phase 6)*.
