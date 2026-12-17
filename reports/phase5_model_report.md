# Phase 5: Model Development & Hyperparameter Tuning Report

**Script tái lập:** `src/phase5_modeling.py`  
**Log chi tiết:** `reports/logs/phase5_model_development.json`  
**Mô hình đã lưu:** `models/phase5_models.joblib`  
**Biểu đồ so sánh:** `reports/figures/fig09_phase5_validation_comparison.png`  
**Nguyên tắc chống rò rỉ:** Toàn bộ tuning siêu tham số và tối ưu ngưỡng quyết định chỉ thực hiện trên **`train.csv` (`165,529`)** và **`val.csv` (`33,108`, các `eTLD+1` chưa từng thấy)**; `test.csv` vẫn hoàn toàn chưa được mở.

---

## 1. Các mô hình huấn luyện & Biện pháp xử lý kỹ thuật
* **Baseline & Mô hình:**
  1. `DummyClassifier` (`most_frequent`) — mốc sàn tối thiểu (`Accuracy = 0.5817`, `F1 Phishing = 0.0000`, `PR-AUC = 0.4183`).
  2. `LogisticRegression` (kèm `ColumnTransformer` với `log1p + StandardScaler` fit trên Train).
  3. `DecisionTreeClassifier` (đơn giản, dễ diễn giải quy tắc cây).
  4. `RandomForestClassifier` (bagging `150` cây cho mô hình tốt nhất; dùng `threading` backend tránh lỗi `wmic` của `loky` trên Windows).
  5. `HistGradientBoostingClassifier` (bổ sung mô hình boosting theo hướng dữ liệu bảng hiện đại).

---

## 2. Kết quả trên Validation (`val.csv`, chưa từng thấy `eTLD+1`)

### Track A — `Set 2: Clean Core (46 features: URL + HTML sạch)`
| Mô hình | Cấu hình tốt nhất | Accuracy | Precision (Phish) | Recall (Phish) | F1 (Phish) | ROC-AUC | PR-AUC |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `DummyClassifier` | `most_frequent` | `0.5817` | `0.0000` | `0.0000` | `0.0000` | `0.5000` | `0.4183` |
| `LogisticRegression` | `C=0.1, class_weight=None` | `0.9989` | `0.9991` | `0.9982` | `0.9987` | `1.0000` | `1.0000` |
| `DecisionTree` | `max_depth=10, min_samples_leaf=30, balanced` | `0.9957` | `0.9946` | `0.9952` | `0.9949` | `0.9993` | `0.9992` |
| `RandomForest` | `n_estimators=150, max_depth=None/14, min_leaf=2` | `0.9989` | `0.9998` | `0.9977` | `0.9987` | `1.0000` | `1.0000` |
| `HistGradientBoosting` | `lr=0.05, max_leaf_nodes=31, min_leaf=30, iter=150` | `0.9992` | `0.9993` | `0.9987` | `0.9990` | `1.0000` | `1.0000` |

### Track B — `Set 3: URL-Only Debiased (19 features: chỉ đặc trưng URL/Domain, không HTML)`
| Mô hình | Cấu hình tốt nhất | Ngưỡng `@0.5` F1 (P / R) | Ngưỡng tối ưu F1 (`t*`) | F1 `@t*` (P / R) | ROC-AUC | PR-AUC |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `DummyClassifier` | `most_frequent` | `0.0000` (`0.000` / `0.000`) | `0.50` | `0.0000` | `0.5000` | `0.4183` |
| `LogisticRegression` | `C=1.0, class_weight=None` | `0.9509` (`0.9693` / `0.9332`) | **`0.42`** | `0.9517` (`0.9595` / `0.9440`) | `0.9813` | `0.9831` |
| `DecisionTree` | `max_depth=18, min_samples_leaf=30, balanced` | `0.9833` (`0.9835` / `0.9832`) | **`0.50`** | `0.9833` (`0.9835` / `0.9832`) | `0.9965` | `0.9958` |
| `RandomForest` | `n_estimators=150, max_depth=None, min_leaf=2` | `0.9946` (`0.9952` / `0.9940`) | **`0.48`** | `0.9949` (`0.9948` / `0.9949`) | `0.9994` | `0.9994` |
| `HistGradientBoosting` | `lr=0.1, max_leaf_nodes=63, min_leaf=30, iter=150` | `0.9975` (`0.9986` / `0.9964`) | **`0.38`** | **`0.9975`** (`0.9982` / `0.9968`) | **`0.9995`** | **`0.9996`** |

---

## 3. Nhận xét chuyên môn từ Phase 5
1. **Tác động của quan hệ phi tuyến trên URL-Only (`Track B`):** `LogisticRegression` chỉ đạt `F1 = 0.9517` (`PR-AUC = 0.9831`), kém đáng kể so với nhóm mô hình cây (`DecisionTree` `0.9833`, `RandomForest` `0.9949`, `HistGradientBoosting` `0.9975`). Điều này cho thấy ranh giới giữa URL Phishing và URL Legitimate mang tính tương tác phi tuyến rõ rệt (ví dụ kết hợp giữa `CharContinuationRate`, `URLCharProb`, `TLDLegitimateProb`, `SpacialCharRatioInURL`, `URLLength`).
2. **Hiệu quả của tuning siêu tham số (so với Phase 4):** Khi mở `max_depth=None, min_samples_leaf=2` cho `RandomForest` trên Track B, `F1` tăng vọt từ `0.9342` (Phase 4 với `max_depth=14, min_leaf=5`) lên `0.9949` (`Recall` tăng từ `0.8824` lên `0.9949`).
3. **Tác động của tối ưu ngưỡng (`Threshold Tuning`):** Với `LogisticRegression` trên Track B, hạ ngưỡng từ `0.50` xuống `0.42` giúp tăng Recall Phishing từ `0.9332` lên `0.9440`; nếu mục tiêu an toàn mạng yêu cầu `Recall >= 0.96`, ngưỡng `0.26` đạt `Recall = 0.9601` với `Precision = 0.9172`. Trong khi đó `HistGradientBoosting` đạt `Recall = 0.9968` ngay tại ngưỡng `0.38` với `Precision = 0.9982`.

---

## 4. Bước tiếp theo — Phase 6 (Model Evaluation & Error Analysis)
Mở khóa **`test.csv` (`33,110` dòng, `24,331` `eTLD+1` hoàn toàn mới)** để đánh giá 1 lần duy nhất cho toàn bộ mô hình đã chốt từ Phase 5, xuất Confusion Matrix, PR Curve, ROC Curve, Feature Importance, và phân tích chi tiết các ca **False Positive / False Negative** (đặc biệt trên nhóm `Track B: URL-Only`) để xem mô hình vẫn còn sai ở những loại URL nào và có còn lệ thuộc vào `https://www.` normalization bias hay không.
