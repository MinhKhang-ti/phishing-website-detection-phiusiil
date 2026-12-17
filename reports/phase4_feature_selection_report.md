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
  7. `LargestLineLength`: `MI = 0.4745`, `AUC = 0.8391` *(HTML Content — sụp mạnh trên trang sống theo Phase 2)*
  8. `NoOfCSS`: `MI = 0.4335`, `AUC = 0.9529` *(HTML Content)*

---

## 2. Danh sách các biến bị loại và lý do

| Feature bị loại | Nhóm rủi ro | Lý do loại bỏ |
| :--- | :--- | :--- |
| **`URLSimilarityIndex`** | Target Leakage | `100.0%` mẫu Legitimate đạt giá trị đúng `100.0` (phương sai = `0`), chỉ `0.78%` Phishing đạt `100.0` → tiết lộ trực tiếp tập URL tham chiếu hợp pháp của dataset. |
| **`IsHTTPS`** | Collection Bias & Lỗi trích xuất | `100.0%` URL Legitimate là `https://www.` và `493` URL Phishing `http://` bị trích xuất nhầm thành `IsHTTPS = 1` do chuỗi `https://` nằm trong tham số query. |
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
1. **Loại mỗi `URLSimilarityIndex` (Set 0 → Set 1) gần như không làm giảm kết quả (`F1 = 0.9998 → 0.9998`):** Điều này chứng minh một kết luận rất quan trọng — ngay cả khi bỏ `URLSimilarityIndex`, tập đặc trưng nội dung HTML (`LineOfCode`, `NoOfExternalRef`, `NoOfSelfRef`, `NoOfImage`, `HasSocialNet`...) vẫn tự phân tách hai lớp ở mức `~99.9%` vì sự chênh lệch thu thập giữa trang chủ doanh nghiệp đầy đủ (`LineOfCode >= 102`) và phần lớn trang phishing ít mã nguồn/đã chết (`76.78%` có `LineOfCode < 102`).
2. **Khi loại bỏ hoàn toàn nhóm HTML crawl features (Set 3: `19` biến URL/Domain):** Hiệu năng thực chất hơn và bộc lộ rõ bài toán phân loại thật sự (LR `F1 = 0.9509`, Recall `0.9332`; RF `F1 = 0.9342`, Recall `0.8824` dù `ROC-AUC = 0.9971` — cho thấy ngưỡng mặc định `0.5` của RF bỏ sót khá nhiều mẫu Phishing khi chưa hiệu chỉnh!). Đây cũng là kịch bản thực tế có ý nghĩa an toàn thông tin cao (phát hiện trước khi tải HTML trang web, không bị phụ thuộc trang phishing còn sống hay đã chết).

---

## 4. Đề xuất cấu hình cho Phase 5 (Model Development)
Để đảm bảo báo cáo khoa học, trung thực và có chiều sâu phân tích lỗi:
* Huấn luyện và so sánh đầy đủ 3 mô hình (`Logistic Regression`, `Decision Tree`, `Random Forest`) trên **cả hai nhánh features chính thức**:
  1. **Track A — `Set 2: Clean Core (46 features)`** *(đại diện dữ liệu URL + HTML đã loại leakage trực tiếp, `IsHTTPS` và đa cộng tuyến)*.
  2. **Track B — `Set 3: URL-Only Debiased (19 features)`** *(đại diện kịch bản phân loại trước khi crawl HTML, tránh hoàn toàn HTML crawl-failure bias — là tâm điểm để tuning ngưỡng/siêu tham số, so sánh Recall Phishing và phân tích False Positive / False Negative ở Phase 6)*.
