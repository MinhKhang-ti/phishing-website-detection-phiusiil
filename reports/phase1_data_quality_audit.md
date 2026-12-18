# Phase 1: Data Understanding & Data Quality Audit Report

**Dataset:** `data/raw/PhiUSIIL_Phishing_URL_Dataset.csv`  
**Source:** UCI Machine Learning Repository (ID 967, CC BY 4.0)  
**SHA-256 (ZIP):** `0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a`  
**Audit Script:** `src/phase1_audit.py`  

---

## 1. Cấu trúc & Quy mô thực tế
* **Số dòng:** `235,795` (khớp metadata UCI).
* **Số cột:** 56, gồm 54 đặc trưng (50 cột số và 4 cột văn bản URL, Domain, TLD, Title), mã tệp FILENAME và nhãn label.
* **Bộ nhớ khi đọc bằng Pandas:** `166.17 MB`.
* **Phân phối nhãn gốc (`label`):**
  * `label = 1` (Legitimate): `134,850` (`57.19%`)
  * `label = 0` (Phishing): `100,945` (`42.81%`)
  * Có 115.186 lần chuyển nhãn giữa hai hàng liên tiếp trong tệp gốc.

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

### A. Dấu hiệu có thể làm lộ nhãn qua chỉ số tương đồng và mã tệp
1. **`URLSimilarityIndex` (Single-feature ROC-AUC = `0.9961`, Corr = `0.8604`):**
   * **100.00% (`134,850 / 134,850`)** mẫu Legitimate (`label=1`) có `URLSimilarityIndex == 100.0` (`min = max = 100.0`, phương sai bằng `0` trong lớp Legitimate).
   * Trong lớp Phishing (`label=0`), chỉ có **`786 / 100,945` (`0.78%`)** đạt `100.0` (median = `51.42`, p95 = `83.47`).
   * Chưa xác minh được tập tham chiếu dùng để tính chỉ số. Mối liên hệ mạnh với nhãn là lý do loại biến, chưa đủ chứng minh việc sử dụng nhãn kiểm thử.
2. **`FILENAME` (Identifier Leakage):**
   * Cả 134.850 tên tệp hợp lệ có phần trước đuôi tệp chỉ gồm chữ số. Trong 100.945 mẫu phishing, 45.734 tên (45,31%) có phần này không hoàn toàn là số. Chỉ 36.286 tên (35,95%) bắt đầu bằng `mw`. Không sử dụng mã tệp để huấn luyện.

### B. Collection Bias cực mạnh ở cấu trúc URL (Legitimate vs Phishing)
Thống kê trên chuỗi URL gốc cho thấy phân bố định dạng khác nhau giữa hai lớp.
* **Prefix `https://www.`:** **`134,850 / 134,850` (`100.00%`)** URL hợp pháp đều bắt đầu chính xác bằng `https://www.` và **`100.00%` (`Domain == URL bỏ https://`)** — tức **0%** URL hợp pháp có đường dẫn con (path) hay tham số query (`?`, `=`).
* Ngược lại, trong lớp Phishing (`100,945` mẫu):
  * Chuỗi gốc có 49.196 URL HTTPS (48,74%) và 51.749 URL HTTP (51,26%). Cột IsHTTPS đánh dấu 49.689 URL (49,22%), gồm 493 URL HTTP.
  * 41,36% bắt đầu bằng www sau khi bỏ giao thức. Có 2.449 URL bắt đầu bằng https://www. và 1.038 trong số đó thỏa điều kiện trang chủ không có đường dẫn con, truy vấn hay fragment (1,03% toàn bộ phishing).
  * Theo urllib.parse.urlparse, 27.451 URL (27,19%) có đường dẫn sau khi bỏ dấu gạch chéo hai đầu. Có 6.142 URL (6,08%) chứa dấu hỏi, trong đó 6.079 URL (6,02%) có chuỗi truy vấn không rỗng.
* **Hệ quả:** Bất kỳ feature cấu trúc URL nào bị chi phối bởi chuẩn hóa `https://www.` + trang chủ (như `IsHTTPS`, `NoOfSubDomain`, `URLLength`, `NoOfOtherSpecialCharsInURL`, `SpacialCharRatioInURL`, `LetterRatioInURL`) đều có nguy cơ học **quy ước thu thập dữ liệu (trang chủ `https://www.` = Legitimate; URL đầy đủ có path/http = Phishing)** thay vì học bản chất phishing thực tế!

### C. Collection / Crawling Bias ở các đặc trưng nội dung HTML
Các đặc trưng đếm cấu trúc HTML đạt single-feature ROC-AUC cực cao một cách bất thường:
* `LineOfCode`: AUC = `0.9903` — Legitimate có `min = 102` dòng (median `1,105`), trong khi Phishing có **`26.11%` (`26,357` mẫu) đúng bằng `2` dòng** và **`31.21%` có `<= 5` dòng** (median `12` dòng).
* `NoOfExternalRef` (AUC = `0.9880`), `NoOfImage` (AUC = `0.9796`), `NoOfSelfRef` (AUC = `0.9725`), `NoOfJS` (AUC = `0.9708`), `NoOfCSS` (AUC = `0.9576`): Median của lớp Phishing đều bằng `0`, còn Legitimate có hàng chục đến hàng trăm tài nguyên.
* **Giới hạn:** 77.508 URL phishing có dưới 102 dòng HTML. Độ dài ngắn có thể phản ánh quy trình thu thập. Không có bằng chứng về tình trạng trực tuyến của từng website tại thời điểm thu thập.

---

## 4. Kết luận Phase 1 & Khuyến nghị trước khi sang Phase 2
1. Quan sát về URLSimilarityIndex, định dạng trang chủ và độ dài HTML cho thấy cần kiểm tra thiên lệch và báo cáo riêng từng nhóm URL.
2. **Đề xuất hướng đánh giá trước khi quyết định tiếp tục hay điều chỉnh:**
   * Phân tích riêng nhóm có ít nhất 102 dòng HTML để đánh giá độ nhạy theo độ dài bản ghi.
   * Chia dữ liệu bắt buộc theo **Group Split theo eTLD+1** (`GroupKFold` / `GroupShuffleSplit`) để tránh 5,754 URL cùng `web.app` hay 4,005 URL trùng chuẩn hóa lọt vào cả Train và Test.
