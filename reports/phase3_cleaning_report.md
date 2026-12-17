# Phase 3: Data Cleaning & Preprocessing Report

**Script tái lập:** `src/phase3_cleaning_split.py`  
**Log số liệu:** `reports/logs/phase3_cleaning_summary.json`  
**Biểu đồ xác minh:** `reports/figures/fig07_preprocessing_and_group_split.png`  
**Dữ liệu đầu ra:** `data/processed/{train,val,test}.csv`  

---

## 1. Các quyết định làm sạch dữ liệu & lý do

| Thao tác | Số lượng tác động | Lý do khoa học |
| :--- | :--- | :--- |
| **Chuẩn hóa nhãn `target`** | `235,795` dòng | Đổi quy ước UCI (`label=0` Phishing, `label=1` Legitimate) thành **`target=1` (Phishing)** và **`target=0` (Legitimate)** để Precision, Recall, F1, PR-AUC đo đúng khả năng phát hiện lớp mục tiêu Phishing. |
| **Loại bỏ URL xung đột nhãn** | **`-86` dòng** (`43` URL chuẩn hóa) | Các cặp cùng tên miền (ví dụ `http://www.1x.com` vs `https://www.1x.com`, `adgf.am`, `airlinemeals.net`) vừa bị gán `0` vừa bị gán `1` (thường do bản `http://` crawl lỗi 2–9 dòng bị gắn nhãn Phishing, bản `https://` bị gắn nhãn Legitimate). Loại bỏ hoàn toàn để tránh mâu thuẫn ground truth. |
| **Khử trùng lặp URL chuẩn hóa cùng lớp** | **`-3,962` dòng** | Giữ 1 bản đại diện (`keep='first'`) sau khi chuẩn hóa URL (bỏ scheme `http/https`, `www.`, `/` cuối) để tránh cùng một URL xuất hiện lặp lại gây sai lệch trọng số huấn luyện và đánh giá. |
| **Loại cột định danh / văn bản thô** | `FILENAME`, `URL`, `Domain`, `TLD`, `Title`, `label` | `FILENAME` có leakage theo nguồn thu thập; `URL`, `Domain` là định danh; `Title` có lỗi encoding mojibake; `TLD` có 695 mức (đã có `TLDLength` và `TLDLegitimateProb`, tránh one-hot phình chiều hoặc học thuộc TLD ngách). Biến `url_norm` và `etld1` chỉ giữ làm **metadata chia tập**, không đưa vào ma trận features. |

* **Tổng số dòng sau làm sạch:** **`231,747`** URL chuẩn hóa duy nhất (giữ lại `98.28%` dữ liệu gốc), thuộc **`170,371` `eTLD+1`** duy nhất.

---

## 2. Chia dữ liệu theo Domain (`eTLD+1` Group-Aware Split)
Sử dụng `StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)` gom nhóm theo `etld1` để đảm bảo **mọi URL cùng `eTLD+1` (kể cả `web.app`, `firebaseapp.com`, `repl.co`...) chỉ nằm trong đúng 1 tập**:

| Tập dữ liệu | Số dòng | Phishing (`target=1`) | Legitimate (`target=0`) | Tỷ lệ Phishing | Số `eTLD+1` duy nhất |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Train (~71.4%)** | `165,529` | `69,241` | `96,288` | `41.83%` | `121,702` |
| **Validation (~14.3%)** | `33,108` | `13,849` | `19,259` | `41.83%` | `24,338` |
| **Test (~14.3%)** | `33,110` | `13,850` | `19,260` | `41.83%` | `24,331` |

* **Kiểm tra rò rỉ chia tập (assertions đã pass):**
  * Giao nhau `eTLD+1` giữa Train–Val / Train–Test / Val–Test: **`0` / `0` / `0`**.
  * Giao nhau `url_norm` giữa Train–Val / Train–Test / Val–Test: **`0` / `0` / `0`**.

---

## 3. Pipeline tiền xử lý fit trên Train-only
Xây dựng `ColumnTransformer` (`models/phase3_preprocessor.joblib`) **chỉ `.fit()` trên `Train`** và `.transform()` lên `Validation` và `Test`:
* **`23` biến đếm/độ dài lệch phải mạnh (`|skew| > 1.5` trên Train):** Áp dụng `np.log1p` + `StandardScaler` (giúp giảm mạnh tác động của các outlier như `LargestLineLength`, `LineOfCode`, `URLLength`, `NoOfExternalRef` đối với Logistic Regression). Ví dụ trên `LineOfCode`, độ lệch giảm từ `skew = 54.6` xuống mức cân đối hơn sau `log1p`.
* **`8` biến liên tục/tỷ lệ còn lại:** Áp dụng `StandardScaler`.
* **`19` biến nhị phân (`0/1`):** `passthrough` giữ nguyên giá trị nhị phân.

*(Lưu ý: `URLSimilarityIndex` tạm thời vẫn được giữ trong cột ứng viên ở `data/processed/` để **Phase 4** thực hiện thí nghiệm đối chứng trước/sau khi loại bỏ leakage features theo đúng yêu cầu 4.3 của đề cương.)*
