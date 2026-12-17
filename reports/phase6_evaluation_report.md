# Phase 6: Final Model Evaluation & Error Analysis Report

**Script tái lập:** `src/phase6_evaluation_error_analysis.py`  
**Log số liệu:** `reports/logs/phase6_test_evaluation.json`  
**Biểu đồ:** `reports/figures/fig10_phase6_test_roc_pr_and_cm.png`, `reports/figures/fig11_phase6_feature_importance_and_errors.png`  
**Tập đánh giá:** `data/processed/test.csv` (`33,110` URL, gồm `13,850` Phishing = `41.83%` và `19,260` Legitimate = `58.17%`, thuộc `24,331` `eTLD+1` **chưa từng xuất hiện** trong Train hoặc Validation).

---

## 1. Kết quả tổng hợp trên tập Test (dùng đúng ngưỡng chọn từ Validation)

### Track A — `Set 2: Clean Core (46 features: URL + HTML sạch)`
| Mô hình | Ngưỡng (`Val`) | Accuracy | Precision (Phish) | Recall (Phish) | F1 (Phish) | ROC-AUC | PR-AUC | FP | FN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `DummyClassifier` | `0.50` | `0.5817` | `0.0000` | `0.0000` | `0.0000` | `0.5000` | `0.4183` | `0` | `13,850` |
| `DecisionTree` | `0.46` | `0.9956` | `0.9944` | `0.9951` | `0.9948` | `0.9992` | `0.9991` | `77` | `68` |
| `LogisticRegression` | `0.48` | `0.9983` | `0.9986` | `0.9973` | `0.9980` | `0.9999` | `0.9999` | `19` | `37` |
| `RandomForest` | `0.50` | `0.9986` | `0.9996` | `0.9971` | `0.9984` | `1.0000` | `1.0000` | `5` | `40` |
| **`HistGradientBoosting`** | `0.44` | **`0.9992`** | **`0.9996`** | **`0.9986`** | **`0.9991`** | **`1.0000`** | **`1.0000`** | `5` | `20` |

### Track B — `Set 3: URL-Only Debiased (19 features: chỉ URL/Domain, không HTML)`
| Mô hình | Ngưỡng (`Val`) | Accuracy | Precision (Phish) | Recall (Phish) | F1 (Phish) | ROC-AUC | PR-AUC | FP | FN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `DummyClassifier` | `0.50` | `0.5817` | `0.0000` | `0.0000` | `0.0000` | `0.5000` | `0.4183` | `0` | `13,850` |
| `LogisticRegression` | `0.42` | `0.9619` | `0.9646` | `0.9435` | `0.9539` | `0.9794` | `0.9820` | `480` | `783` |
| `DecisionTree` | `0.50` | `0.9869` | `0.9831` | `0.9855` | `0.9843` | `0.9969` | `0.9958` | `234` | `201` |
| `RandomForest` | `0.48` | `0.9953` | `0.9936` | `0.9953` | `0.9944` | `0.9992` | `0.9993` | `89` | `65` |
| **`HistGradientBoosting`** | `0.38` | **`0.9976`** | **`0.9977`** | **`0.9965`** | **`0.9971`** | **`0.9993`** | **`0.9994`** | **`32`** | **`49`** |

*(Ghi chú: Toàn bộ kết quả Test khớp rất sát với Validation ở Phase 5, chứng tỏ không bị overfitting vào tập `eTLD+1` huấn luyện.)*

---

## 2. Feature Importance trên Track B (`fig11_phase6_feature_importance_and_errors.png`)
Đo bằng **Permutation Importance (mức giảm PR-AUC trên Test, lặp 5 lần)** đối với mô hình tốt nhất `HistGradientBoosting`:
1. `LetterRatioInURL`: giảm `0.3484` PR-AUC
2. `SpacialCharRatioInURL`: giảm `0.1149`
3. `DomainLength`: giảm `0.1146`
4. `URLLength`: giảm `0.0448`
5. `NoOfDegitsInURL` (`0.0066`), `DegitRatioInURL` (`0.0041`), `NoOfSubDomain` (`0.0038`).

---

## 3. Phân tích lỗi (Error Analysis) — Bằng chứng thực nghiệm về tác động của Collection Bias

Phân tích `32` ca **False Positive (FP)** và `49` ca **False Negative (FN)** của `HistGradientBoosting` trên Track B (`33,110` mẫu Test) cho thấy hai cơ chế sai lệch cực kỳ rõ ràng:

### A. False Negatives (`49` trang Phishing bị bỏ sót thành Legitimate)
* **Dấu hiệu định lượng:** Trong số `13,801` trang Phishing bắt đúng (`TP`), chỉ có **`1.75%`** bắt đầu bằng `https://www.` và `16.53%` có path con. Ngược lại, trong **`49` ca Phishing bị bỏ sót (`FN`)**, có tới **`87.76%` (`43/49`) bắt đầu bằng `https://www.` và `0.0%` có path con**! (Với `RandomForest`, con số này cũng là `69.23%` bắt đầu bằng `https://www.` và `0.0%` có path!).
* **Ví dụ thực tế bị bỏ sót:**
  * `https://www.steamncommurity.ru` (giả mạo Steam, `prob_hgb = 0.0013`)
  * `https://www.donkertalsu.com` (`prob_hgb = 0.0009`)
  * `https://www.parcel-dispatch-dhl.com/` (giả mạo DHL, `prob_hgb = 0.2132`)
  * `https://www.openocean-finance.com/` (`prob_hgb = 0.0686`)
  * `https://www.xn--ingenieurbro-brasnic-yec.de` (Punycode IDN, `prob_hgb = 0.0837`)
* **Nguyên nhân gốc rễ:** Vì **100% mẫu Legitimate trong dataset gốc đều có dạng `https://www.<tên_miền>` (không path)**, mô hình đã học ngầm dấu hiệu tỷ lệ chữ/ký tự đặc biệt đặc trưng của trang chủ `https://www.`. Khi kẻ tấn công dựng trang phishing ngay trên trang chủ `https://www.<domain-giả-mạo>` (typosquatting hoặc punycode, không có path dài), mô hình chỉ dựa vào các đặc trưng số bề mặt URL rất dễ bị đánh lừa.

### B. False Positives (`32` trang Legitimate bị báo nhầm thành Phishing)
* **Đặc điểm chung:** 100% đều là trang chủ `https://www.` hợp pháp nhưng có cấu trúc từ vựng tên miền "lạ" so với số đông (chứa chữ số, dấu gạch ngang `-`, hoặc nhiều tầng subdomain học thuật/chính phủ):
  * Tên miền ngắn chứa số: `https://www.56.com` (`prob = 0.4874`), `https://www.78s.ch` (`prob = 0.6477`), `https://www.o-2.jp` (`prob = 0.7118`).
  * Subdomain nhiều tầng hoặc có gạch ngang: `https://www.publicatio.bibl.u-szeged.hu` (`NoOfSubDomain = 3`, `prob = 0.6910`), `https://www.i2m.univ-amu.fr` (`prob = 0.5908`), `https://www.cp.eng.chula.ac.th` (`NoOfSubDomain = 4`, `prob = 0.4394`).
