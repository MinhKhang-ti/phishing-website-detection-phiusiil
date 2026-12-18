# Phase 2: Exploratory Data Analysis (EDA) & Data Visualization Report

**Script tái lập:** `src/phase2_eda.py`  
**Log số liệu:** `reports/logs/phase2_eda_summary.json`  
**Biểu đồ:** `reports/figures/fig01_*.png` đến `fig06_*.png`  

---

## 1. Phân phối lớp & Dấu hiệu Collection Bias (`fig01_class_and_collection_bias.png`)
* **Tỷ lệ lớp:** Dataset tương đối cân bằng: `134,850` Legitimate (`57.19%`) và `100,945` Phishing (`42.81%`).
* **Đối chiếu IsHTTPS.** Có 493 URL HTTP bị đánh dấu HTTPS. Cả 493 chứa chữ https ở phía sau, trong đó 305 chứa chuỗi https:// trong phần truy vấn. Không có trường hợp ngược lại. Dữ liệu không cho biết nguyên nhân sai lệch.
* **Collection & Leakage Artifacts rõ rệt:**
  * Cả 134.850 URL hợp lệ đều là trang chủ HTTPS có www. Trong nhóm phishing, 2.449 URL (2,43%) bắt đầu bằng https://www. và 1.038 (1,03%) thỏa định dạng trang chủ. Cột IsHTTPS đánh dấu 49.689 trường hợp (49,22%), trong khi 49.196 URL (48,74%) có giao thức HTTPS thực tế.
  * `100.0%` Legitimate có `URLSimilarityIndex == 100.0` (so với `0.8%` ở Phishing).
  * `31.2%` Phishing có `LineOfCode <= 5` (`26.1%` bằng đúng `2`), trong khi `100.0%` Legitimate có `LineOfCode >= 102`.

---

## 2. Đặc trưng URL & Domain (`fig02_url_lexical_comparison.png`)
* `URLLength`: Legitimate tập trung rất hẹp (trung bình `26.2`, p99 = `39`), trong khi Phishing trải dài mạnh sang phải (trung bình `45.7`, p99 = `230`, max = `6,097`).
* `NoOfOtherSpecialCharsInURL` và `SpacialCharRatioInURL`: Nhóm Phishing cao hơn rõ rệt (AUC = `0.8238` và `0.8076`). Tuy nhiên, một phần đáng kể sự khác biệt này đến từ việc URL Legitimate đều đã được chuẩn hóa chỉ giữ phần trang chủ `https://www.<domain>` (không có path `/...` hay tham số `?`).
* `CharContinuationRate` (median L=`1.0`, P=`0.727`) và `URLCharProb` (AUC = `0.7679`) phản ánh sự khác biệt về cấu trúc chuỗi domain/URL, nhưng cũng chịu ảnh hưởng bởi tiền tố `www.` và độ dài path.
* **Phân bố TLD:** Legitimate tập trung ở `.com` (`68,785`), `.org` (`16,524`), `.uk` (`6,073`), `.net`, `.de`, `.au`, `.jp`, `.edu`; trong khi Phishing xuất hiện rất nhiều ở `.app` (`6,368`), `.co` (`4,964`), `.io` (`3,769`), `.ru` (`2,983`), `.top` (`2,327`), `.dev` (`2,312`) — gắn liền với các nền tảng web hosting/app miễn phí.

---

## 3. Kiểm chứng giả thuyết "Trang chết / tối giản" trong nội dung HTML (`fig03_html_content_and_live_subset.png`)
Đối chiếu toàn bộ 235.795 bản ghi với tập có ít nhất 102 dòng HTML, gồm 134.850 mẫu hợp lệ và 23.437 mẫu phishing (23,22% số mẫu phishing).

* **Biến có AUC giảm khi giới hạn theo số dòng HTML**
  * `LargestLineLength`: AUC giảm từ `0.8163` xuống **`0.5201`** (gần như ngẫu nhiên).
  * `IsHTTPS` giảm từ 0,7539 xuống 0,5795.
  * `IsResponsive`: AUC giảm từ `0.7685` xuống **`0.5808`**.
  * `HasTitle`: AUC giảm từ `0.6606` xuống **`0.5182`**.
* **Những biến vẫn giữ mức phân tách cao trên tập `LineOfCode >= 102`:**
  * `NoOfSelfRef` (AUC `0.9708`), `NoOfExternalRef` (`0.9666`), `LineOfCode` (`0.9580`), `NoOfImage` (`0.9357`), `NoOfJS` (`0.9234`), `NoOfCSS` (`0.9008`), `HasSocialNet` (`0.8910`), `HasDescription` (`0.8361`), `HasCopyrightInfo` (`0.8258`).
  * Một khả năng cần kiểm tra thêm là khác biệt giữa trang chủ và trang con.
  * Trong nhóm có ít nhất 102 dòng, tỷ lệ có trường mật khẩu là 18,9% ở mẫu phishing và 13,9% ở mẫu hợp lệ. Trên toàn bộ mẫu phishing, tỷ lệ này là 5,4%.

---

## 4. Đặc trưng dẫn xuất & Leakage (`fig04_leakage_and_derived_features.png`)
* Chỉ số URLSimilarityIndex bằng 100 ở cả 134.850 bản ghi hợp lệ. AUC một biến đạt 0,9961. Nhóm loại chỉ số khỏi hai nhánh chính do chưa xác định được nguồn tham chiếu.
* `URLTitleMatchScore` và `DomainTitleMatchScore`: Hợp pháp đạt median `100.0` (do trang chủ thường khớp tên miền với `<title>`), Phishing có median `0.0` nhưng có phần đuôi đạt `100.0` (single-feature AUC = `0.7707` và `0.7923`).
* `TLDLegitimateProb`: Chỉ tách nhẹ ở các TLD hiếm (`0.6089`), vì cả hai lớp đều dùng nhiều `.com` (`0.5229`).

---

## 5. Tương quan & Đa cộng tuyến (`fig05_correlation_heatmap.png` & `fig05b_url_only_correlation.png`)
Để đảm bảo tính khách quan (không chọn biến bằng tay), phần trực quan hóa tương quan được chuẩn hóa bằng hai ma trận theo quy tắc cố định trên tập `Train`:
* **`fig05_correlation_heatmap.png`:** Top 20 features xếp hạng strictly theo Mutual Information trên `Train` (cộng `target`), giúp không bỏ sót `LargestLineLength`, `IsResponsive`, `HasSubmitButton`.
* **`fig05b_url_only_correlation.png`:** Toàn bộ 100% 19 biến thuộc nhánh `Set 3: URL-Only Debiased` (cộng `target`).
* **Kết quả quét toàn bộ 50×50 biến số:**
  * Hai cặp đa cộng tuyến cực đại (`|r| >= 0.85`): `DomainTitleMatchScore`–`URLTitleMatchScore` (**`r = 0.961`** toàn tập / `0.960` trên Train) và `URLLength`–`NoOfLettersInURL` (**`r = 0.956`** toàn tập / `0.959` trên Train).
  * Trong nhóm 19 biến URL-Only, các cặp có tương quan khá cao (`0.70 <= |r| < 0.85`) gồm `URLLength`–`NoOfDegitsInURL` (`0.84`), `HasObfuscation`–`ObfuscationRatio` (`0.80`), `NoOfDegitsInURL`–`NoOfEqualsInURL` (`0.80`) và `NoOfEqualsInURL`–`NoOfOtherSpecialCharsInURL` (`0.79`).
* Nhóm HTML (`HasSocialNet`, `HasCopyrightInfo`, `HasDescription`, `NoOfSelfRef`, `NoOfExternalRef`, `NoOfImage`, `LineOfCode`) có tương quan dương vừa-mạnh với nhau và cùng tương quan âm với `target` (Phishing).

---

## 6. Outliers & Mức độ tập trung Domain (`fig06_outliers_and_domain_concentration.png`)
* **Outliers cực đại:** Các biến đếm và độ dài có phân phối lệch phải rất nặng (`LargestLineLength` max = `13,975,732`; `NoOfCSS` max = `35,820`; `NoOfExternalRef` max = `27,516`; `NoOfSelfRef` max = `27,397`; `NoOfImage` max = `8,956`; `URLLength` max = `6,097`; `NoOfiFrame` max = `1,602`; `NoOfPopup` max = `602`). Mô hình tuyến tính như **Logistic Regression** sẽ cần xử lý biến đổi (`log1p` / clipping / scaling fitted trên train), trong khi Decision Tree và Random Forest ít nhạy cảm hơn với outlier đơn điệu.
* **Tập trung eTLD+1:** Top 12 eTLD+1 đều là các nền tảng hosting/tạo site miễn phí (`web.app`: 5,754; `firebaseapp.com`: 5,594; `repl.co`: 3,754; `weeblysite.com`: 3,097; `ipfs.io`: 1,559; `workers.dev`: 1,438; `square.site`: 1,199; `dweb.link`: 975; `xsph.ru`: 928; `pantheonsite.io`: 900; `google.com`: 782; `godaddysites.com`: 781) — **tất cả đều có `legit_rate = 0%`**. Nếu chia train/test ngẫu nhiên, hàng nghìn mẫu của các domain này sẽ nằm ở cả Train và Test, gây ảo giác hiệu năng cao.
