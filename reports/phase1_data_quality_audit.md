# Phase 1: Data Understanding & Data Quality Audit Report

**Dataset:** `data/raw/PhiUSIIL_Phishing_URL_Dataset.csv`  
**Source:** UCI Machine Learning Repository (ID 967, CC BY 4.0)  
**SHA-256 (ZIP):** `0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a`  
**Audit Script:** `src/phase1_audit.py`  

---

## 1. Cấu trúc & Quy mô thực tế
* **Số dòng:** `235,795` (khớp metadata UCI).
* **Số cột:** `56` cột (`54` feature số/biến + `FILENAME` + `URL` / `Domain` / `TLD` / `Title` + `label`). Lưu ý: website UCI tóm tắt "54 features", thực tế CSV có **56 cột** gồm `FILENAME`, `URL`, `Domain`, `TLD`, `Title` (5 cột chuỗi), `50` cột số (`int64` / `float64`), và cột mục tiêu `label`.
* **Bộ nhớ khi đọc bằng Pandas:** `166.17 MB`.
* **Phân phối nhãn gốc (`label`):**
  * `label = 1` (Legitimate): `134,850` (`57.19%`)
  * `label = 0` (Phishing): `100,945` (`42.81%`)
  * Thứ tự dòng đã được xáo trộn (`115,186` lần đổi nhãn dọc theo các dòng).

---

## 2. Chất lượng dữ liệu cơ bản (Missing, Kiểu dữ liệu, Bất thường, Trùng lặp)
* **Missing values & Pseudo-missing:** `0` giá trị `NaN`, `0` chuỗi rỗng/khoảng trắng/`null`/`-`, `0` giá trị `+/-inf`.
* **Cột hằng số & giá trị âm:** `0` cột hằng số; `0` giá trị âm ở các cột số.
* **Vấn đề mã hóa văn bản (`Title`):** Xuất hiện lỗi encoding mojibake (UTF-8 bị giải mã sai kiểu Latin-1, ví dụ `'à¸‚à¹ˆà¸²à¸§à¸ªà¸”...'`) ở một số tiêu đề không phải tiếng Anh.
* **Trùng lặp (Duplicates):**
  * Trùng hoàn toàn toàn bộ 56 cột: `0`.
  * Trùng khi bỏ `FILENAME`: `0`.
  * Trùng `URL` nguyên bản: `425` dòng (`235,370` URL duy nhất).
  * Trùng `URL` sau chuẩn hóa (lowercase, bỏ `http://`/`https://`, bỏ `www.`, bỏ `/` cuối): **`4,005` dòng**.
  * **Xung đột nhãn trên cùng URL chuẩn hóa:** **`43` URL chuẩn hóa xuất hiện ở cả hai lớp (`label=0` và `label=1`)**.
* **Mức độ tập trung theo Domain:**
  * `Domain` nguyên bản duy nhất: `220,086`; `Domain` sau chuẩn hóa: `219,096`; **eTLD+1 ước lượng duy nhất: `170,411`**.
  * Có `5,873` domain chuẩn hóa (`6,195` eTLD+1) xuất hiện nhiều hơn 1 lần; một số nền tảng hosting miễn phí chiếm hàng nghìn URL phishing (ví dụ: `web.app`: 5,754; `firebaseapp.com`: 5,594; `repl.co`: 3,754; `weeblysite.com`: 3,097; `ipfs.io`: 1,559 — toàn bộ `legit_rate = 0.000`).
  * Có `58` domain chuẩn hóa (`270` eTLD+1) xuất hiện ở **cả hai lớp**.

---

## 3. Các vấn đề nghiêm trọng phát hiện được (Data Leakage & Collection Bias)

### A. Label / Target Leakage nghiêm trọng (`URLSimilarityIndex`, `FILENAME`)
1. **`URLSimilarityIndex` (Single-feature ROC-AUC = `0.9961`, Corr = `0.8604`):**
   * **100.00% (`134,850 / 134,850`)** mẫu Legitimate (`label=1`) có `URLSimilarityIndex == 100.0` (`min = max = 100.0`, phương sai bằng `0` trong lớp Legitimate).
   * Trong lớp Phishing (`label=0`), chỉ có **`786 / 100,945` (`0.78%`)** đạt `100.0` (median = `51.42`, p95 = `83.47`).
   * **Giải thích:** Đặc trưng này được tính bằng cách so sánh URL với chính tập URL tham chiếu/hợp pháp của bộ dữ liệu, dẫn đến **tiết lộ nhãn gần như tuyệt đối**.
2. **`FILENAME` (Identifier Leakage):**
   * `100.00%` mẫu Legitimate có tên file toàn số (`521848.txt`), trong khi `45.31%` mẫu Phishing có tiền tố `mw...` (`mw42508.txt`). Bắt buộc loại bỏ khỏi tập đặc trưng.

### B. Collection Bias cực mạnh ở cấu trúc URL (Legitimate vs Phishing)
Kiểm tra trực tiếp trên `URL` gốc cho thấy hai lớp được thu thập/chuẩn hóa theo hai quy trình hoàn toàn khác nhau:
* **Prefix `https://www.`:** **`134,850 / 134,850` (`100.00%`)** URL hợp pháp đều bắt đầu chính xác bằng `https://www.` và **`100.00%` (`Domain == URL bỏ https://`)** — tức **0%** URL hợp pháp có đường dẫn con (path) hay tham số query (`?`, `=`).
* Ngược lại, trong lớp Phishing (`100,945` mẫu):
  * Chỉ `49,196` (`48.74%`) dùng `https://` (`IsHTTPS` mean `0.492` vs `1.000` ở Legitimate) và `51,749` (`51.26%`) dùng `http://`.
  * Chỉ `41.36%` có tiền tố `www.`.
  * `27.19%` có URL path khác rỗng (`Has path = 0.2719` vs `0.0000` ở Legitimate); `6.07%` có dấu `?` (`0.0000` ở Legitimate).
* **Hệ quả:** Bất kỳ feature cấu trúc URL nào bị chi phối bởi chuẩn hóa `https://www.` + trang chủ (như `IsHTTPS`, `NoOfSubDomain`, `URLLength`, `NoOfOtherSpecialCharsInURL`, `SpacialCharRatioInURL`, `LetterRatioInURL`) đều có nguy cơ học **quy ước thu thập dữ liệu (trang chủ `https://www.` = Legitimate; URL đầy đủ có path/http = Phishing)** thay vì học bản chất phishing thực tế!

### C. Collection / Crawling Bias ở các đặc trưng nội dung HTML
Các đặc trưng đếm cấu trúc HTML đạt single-feature ROC-AUC cực cao một cách bất thường:
* `LineOfCode`: AUC = `0.9903` — Legitimate có `min = 102` dòng (median `1,105`), trong khi Phishing có **`26.11%` (`26,357` mẫu) đúng bằng `2` dòng** và **`31.21%` có `<= 5` dòng** (median `12` dòng).
* `NoOfExternalRef` (AUC = `0.9880`), `NoOfImage` (AUC = `0.9796`), `NoOfSelfRef` (AUC = `0.9725`), `NoOfJS` (AUC = `0.9708`), `NoOfCSS` (AUC = `0.9576`): Median của lớp Phishing đều bằng `0`, còn Legitimate có hàng chục đến hàng trăm tài nguyên.
* **Nguyên nhân khả dĩ:** Tập Legitimate nhiều khả năng đã được lọc chỉ giữ lại các trang chủ sống đầy đủ nội dung (`LineOfCode >= 102`), trong khi nhiều URL Phishing tại thời điểm crawl đã chết, bị chặn, trả về trang lỗi/redirect tối giản (`LineOfCode == 2`, `0` ảnh/CSS/JS/ref).

---

## 4. Kết luận Phase 1 & Khuyến nghị trước khi sang Phase 2
1. **Không thể huấn luyện trực tiếp trên toàn bộ 50+ feature gốc** vì kết quả Accuracy/AUC ~99.9% sẽ chỉ phản ánh leakage (`URLSimilarityIndex`) và collection bias (`https://www.`, `LineOfCode <= 5`, hosting domain).
2. **Đề xuất hướng đánh giá trước khi quyết định tiếp tục hay điều chỉnh:**
   * Chuyển sang **Phase 2 (EDA)** để trực quan hóa và định lượng chính xác mức độ bias của từng nhóm feature (URL lexical vs HTML content vs derived features) và trên **tập con công bằng hơn** (ví dụ kiểm tra riêng nhóm các URL sống `LineOfCode >= 20` hoặc phân tích xem nếu loại bỏ `URLSimilarityIndex`, `IsHTTPS`, và các biến bị ảnh hưởng bởi `www.`/path thì tập feature còn lại có còn giá trị phân biệt không).
   * Chia dữ liệu bắt buộc theo **Group Split theo eTLD+1** (`GroupKFold` / `GroupShuffleSplit`) để tránh 5,754 URL cùng `web.app` hay 4,005 URL trùng chuẩn hóa lọt vào cả Train và Test.
