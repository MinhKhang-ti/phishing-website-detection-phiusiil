# Phishing Website Detection Using Machine Learning: An Analysis of Data Leakage and Collection Bias

[Đánh giá cuối kỳ](release_review.md) · [Kết quả bản trình diễn](scope_study.md) · [Slide](PhishLens.pptx)

**Câu hỏi nghiên cứu.** Khi một URL giả mạo có cùng định dạng với các trang hợp pháp trong PhiUSIIL, mô hình còn phát hiện được bao nhiêu trường hợp?

**Kết quả chính.** Trong 13.850 URL giả mạo của tập test, mô hình 19 biến phát hiện 13.801 ca (99,65%). Trong 119 ca có dạng trang chủ `https://www.`, mô hình chỉ phát hiện 76 ca (63,87%). Một quy tắc chỉ xét định dạng URL đã đạt F1 99,57% trên toàn tập test. Điểm tổng hợp cao phần lớn có thể đạt được nhờ đặc điểm thu thập của bộ dữ liệu.

![Recall toàn tập và trên trang chủ giả mạo](figures/fig12_bias_study.png)

**Nguồn dữ liệu:** PhiUSIIL Phishing URL Dataset — UCI Machine Learning Repository (ID 967, License CC BY 4.0)  
**Quy mô:** `235,795` bản ghi gốc (`56` cột) → `231,747` bản ghi sạch sau khử trùng lặp & xung đột nhãn (`170,371` `eTLD+1` duy nhất)  
**Quy ước nhãn mục tiêu:** `target = 1` (**Phishing**), `target = 0` (**Legitimate**)  

---

## 1. Tóm tắt quy trình thực hiện (Phase 0 → Phase 6)

| Giai đoạn | Việc đã thực hiện | Phát hiện / Kết quả cốt lõi |
| :--- | :--- | :--- |
| **Phase 0** | Dựng cấu trúc project, môi trường ban đầu `Python 3.13.7` (kiểm tra bản chốt với `3.13.14`), tải nguyên bản ZIP từ UCI kèm SHA-256 (`src/download_data.py`). | Đảm bảo khả năng tái lập và giữ nguyên `data/raw/`. |
| **Phase 1** | Audit schema, missing values, trùng lặp URL chuẩn hóa, phân cụm `eTLD+1`, kiểm tra dấu hiệu leakage (`src/phase1_audit.py`). | `0` NaN; phát hiện `URLSimilarityIndex == 100` ở `100%` Legitimate; `100%` Legitimate có dạng `https://www.` không path; `4,005` URL trùng chuẩn hóa (`43` xung đột nhãn); `web.app`/`firebaseapp.com` chứa hàng nghìn URL phishing. |
| **Phase 2** | EDA, trực quan hóa 7 biểu đồ (`fig01`–`fig06` + `fig05b`), kiểm chứng trên tập con `LineOfCode >= 102` (`src/phase2_eda.py`, `src/generate_rule_heatmaps.py`). | `76.78%` Phishing có `LineOfCode < 102` (`26.11%` đúng `2` dòng). Khi lọc theo độ dài HTML (`>= 102` dòng), `LargestLineLength` sụp AUC từ `0.8163 → 0.5201`, `IsHTTPS` từ `0.7539 → 0.5795`. Phát hiện `493` lỗi `IsHTTPS=1` ở URL `http://`. |
| **Phase 3** | Loại `86` dòng xung đột + `3,962` dòng trùng, bỏ cột định danh/text thô, chia tập bằng `StratifiedGroupKFold(n_splits=7)` theo `eTLD+1`, fit `log1p + StandardScaler` trên Train (`src/phase3_cleaning_split.py`). | Train `165,529` / Val `33,108` / Test `33,110` (đều `41.83%` Phishing; `0` giao nhau `eTLD+1` hay `url_norm`). |
| **Phase 4** | Xếp hạng Mutual Information trên Train & đối chứng 4 tập features (`Set 0`–`Set 3`) trên Validation (`src/phase4_feature_selection.py`). | Bỏ `URLSimilarityIndex`, `IsHTTPS`, `NoOfLettersInURL`, `URLTitleMatchScore` (`Set 2: 46` features) vẫn đạt `F1 ~0.999`. Độ dài HTML có thể phản ánh quy trình thu thập. Tập 19 biến chỉ dùng URL vẫn có thể chứa dấu hiệu của cách lấy mẫu. |
| **Phase 5** | Huấn luyện & tinh chỉnh `Dummy`, `LogisticRegression`, `DecisionTree`, `RandomForest`, `HistGradientBoosting` + tối ưu ngưỡng trên Validation (`src/phase5_modeling.py`). | Trên Track B (`19` URL-Only): mô hình phi tuyến vượt trội tuyến tính (`HistGradientBoosting` Val `F1=0.9975`, `RandomForest` `0.9949`, `DecisionTree` `0.9833`, `LogisticRegression` `0.9517`). |
| **Phase 6** | Đánh giá ban đầu trên `test.csv`, chấm điểm, tính Permutation Importance và Error Analysis (`src/phase6_evaluation_error_analysis.py`). | Kết quả test gần với validation. Các ca bỏ sót tập trung ở những URL dạng trang chủ `https://www.`. |

---

## 2. Kết quả Phase 6 trên 33.110 URL test thuộc 24.331 nhóm tên miền chưa gặp khi huấn luyện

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

## 3. Thí nghiệm đối chứng về rò rỉ và thiên lệch

[Chương trình](../src/phase8_bias_study.py) · [Truy vấn SQL](../sql/metrics.sql) · [Kết quả đầy đủ](logs/phase8_bias_study.json) · [Notebook thực hành](../notebooks/03_sql_bias_and_recommendations.ipynb)

### 3.1. Thiết kế và giới hạn suy luận

Sau khi xem lỗi ở Phase 6, nhóm phân tích lại **cùng tập test** để giải thích kết quả. Đây là phân tích khám phá. Cần thêm dữ liệu độc lập trước khi kết luận về hiệu quả ngoài PhiUSIIL. Ba mô hình dùng chung cấu hình HistGradientBoosting của Track B, seed 42, tối đa 150 vòng, 63 lá, tối thiểu 30 mẫu mỗi lá và learning rate 0,1. Mỗi mô hình chọn ngưỡng tối đa F1 trên validation trong khoảng 0,10–0,90, bước 0,02. Nếu bằng điểm, chọn ngưỡng thấp hơn.

**Rò rỉ giữa các tập.** Khi chia ngẫu nhiên theo dòng, giữ nguyên kích thước tập và phân tầng theo nhãn, 9.316/33.110 dòng test (28,14%) thuộc 2.023 nhóm tên miền đã xuất hiện trong train. Chia theo nhóm đưa số nhóm trùng về 0. Đây là phép đo mức chồng lấn. Chưa đo mức thay đổi F1 do cách chia. Hàm `approx_etld1` dùng danh sách hậu tố giới hạn nên các nhóm chỉ xấp xỉ tên miền đăng ký.

**Rủi ro từ biến có sẵn.** Từ 19 biến URL, bỏ `TLDLegitimateProb` và `URLCharProb` vì chưa xác minh được tập dữ liệu dùng để tính chúng. Sau đó thêm riêng `URLSimilarityIndex` vào bộ 17 biến để đo mức phụ thuộc. Giá trị 100 xuất hiện ở 19.260/19.260 URL hợp pháp và 89/13.850 URL giả mạo trên test. Tương quan mạnh với nhãn là lý do cần kiểm tra nguồn tạo biến, chưa đủ để xác nhận có sử dụng nhãn test.

**Quy tắc định dạng.** Xếp URL khớp toàn bộ mẫu `https://www.<tên miền>` (cho phép một dấu / cuối, không có đường dẫn con, query hoặc fragment) vào lớp hợp pháp, còn lại vào lớp giả mạo. Đọc URL gốc vì khóa khử trùng đã bỏ tiền tố. Quy tắc được xây dựng sau EDA để đo thiên lệch, chỉ dùng làm đối chứng.

### 3.2. So sánh trên cùng dữ liệu

| Phương án | Ngưỡng | F1 toàn tập | Báo nhầm | Bỏ sót | Phát hiện trong 119 trang chủ giả mạo | Recall nhóm này |
|---|---:|---:|---:|---:|---:|---:|
| Quy tắc định dạng | Cố định | 99,57% | 0 | 119 | 0 | 0,00% |
| 17 biến URL | 0,46 | 99,70% | 26 | 56 | 74 | 62,18% |
| 19 biến URL | 0,38 | 99,71% | 32 | 49 | 76 | 63,87% |
| 17 biến và URLSimilarityIndex | 0,24 | 99,97% | 0 | 9 | 116 | 97,48% |

Ở [ngưỡng chung 0,50](../sql/fixed_threshold.sql), cả hai mô hình 17 và 19 biến phát hiện 72/119 ca. Mô hình thêm chỉ số tương đồng vẫn phát hiện 116/119. Chưa có bằng chứng hai biến xác suất tạo ra cải thiện lớn. Nhóm giữ mô hình 19 biến làm mốc so sánh với Phase 6 và chỉ dùng biến tương đồng để chẩn đoán.

**Độ bất định.** Với mô hình 19 biến, lấy mẫu lại có hoàn lại 103 nhóm tên miền chứa 119 ca giả mạo dạng trang chủ, giữ các URL cùng nhóm đi với nhau. Khoảng tin cậy bootstrap 95% theo phân vị sau 10.000 lần là **53,51%–73,11%** cho recall nhóm này. Khoảng trên phản ánh biến động giữa các nhóm quan sát được với mô hình cố định. Nó không bao gồm sai lệch do cách thu thập.

**Kiểm tra độ nhạy.** Ngoài nhóm trang chủ, mô hình phát hiện 13.725/13.731 ca giả mạo. Tập con này không có URL hợp pháp nên không thể ước lượng tỷ lệ báo nhầm trên đường dẫn con hợp pháp. Khi bỏ 5.605 URL thuộc nhóm `web.app`, F1 toàn tập còn 99,51%. Riêng nhóm từ 102 dòng HTML trở lên có F1 99,59%. Các tập con có giao nhau.

### 3.3. SQLite và Pandas (Chương 5 và 5x)

Pandas ghép lại định dạng URL gốc và sinh các biến kiểm tra. [SQLite](../sql/schema.sql) lưu 231.747 hồ sơ, 4 phương án, 132.440 dự đoán và 5.510 liên kết gợi ý, sử dụng khóa chính, khóa ngoại và chỉ mục theo nhóm tên miền và tập dữ liệu. View `test_scores` nối điểm dự đoán với ngưỡng, nhãn và nhóm URL. Các truy vấn dùng CTE, JOIN, GROUP BY, HAVING và tổng hợp có điều kiện để kiểm tra trùng nhóm, tính ma trận nhầm lẫn và đánh giá gợi ý. Cơ sở dữ liệu chỉ lưu mã hồ sơ cùng các đặc trưng phục vụ phân tích, không lưu URL gốc.

### 3.4. Gợi ý hồ sơ tham khảo theo nội dung (Chương 6)

Người phân tích chọn một hồ sơ validation để xem năm ví dụ có cấu trúc URL giống nhất. Chọn ngẫu nhiên một hồ sơ mỗi nhóm tên miền train, được 121.702 ứng viên. Biến đổi 17 đặc trưng URL bằng log1p, chuẩn hóa theo tập ứng viên, chuẩn hóa L2 rồi xếp hạng theo cosine. Trường hợp bằng điểm giữ thứ tự trộn với seed 42. Nhãn, ID, tên miền và điểm mô hình không tham gia xếp hạng.

| Tập truy vấn validation | Số truy vấn | Precision@5 theo nhãn | Kỳ vọng nếu chọn ngẫu nhiên |
|---|---:|---:|---:|
| Mẫu ngẫu nhiên | 1.000 | 97,80% | 53,58% |
| Tất cả trang chủ giả mạo | 104 | 60,96% | 25,12% |

Precision@5 là tỷ lệ trong năm hồ sơ có cùng nhãn với truy vấn, lấy trung bình theo truy vấn. Mốc ngẫu nhiên được tính từ tỷ lệ lớp trong tập ứng viên và tập truy vấn. Hai tập truy vấn trùng hai hồ sơ nên có 1.102 truy vấn duy nhất. Ví dụ hồ sơ giả mạo số 170345 có cả năm điểm cosine trên 0,99 nhưng chỉ hai hồ sơ cùng nhãn. Hệ thống hỗ trợ so sánh ca, chưa đo mức hữu ích do người phân tích đánh giá. Dữ liệu không có lịch sử người dùng để kiểm chứng cá nhân hóa.

## 4. Kết luận

PhiUSIIL phù hợp để nghiên cứu cách đặc trưng và quy trình thu thập ảnh hưởng đến kết quả phân loại. Việc loại bỏ HTML và tách nhóm tên miền vẫn để lại khác biệt về định dạng URL giữa hai lớp. Cả phân loại lẫn gợi ý đều kém hiệu quả hơn khi hai lớp có cùng định dạng. Không dùng điểm trên PhiUSIIL để cam kết khả năng bảo vệ người dùng thực tế.

## 5. Hướng cải thiện trong tương lai
1. **Thu thập bổ sung (Data Augmentation / Balancing):** Bổ sung các URL hợp pháp dạng deep-link (trang con có path, query parameters, không có `www.`) và các URL phishing còn sống đầy đủ HTML để triệt tiêu collection bias.
2. **Đặc trưng ngữ nghĩa & hạ tầng ngoài chuỗi bề mặt:** Kết hợp thông tin tuổi tên miền (WHOIS/RDAP), chứng chỉ TLS issuer, và phân tích thương hiệu nhắm tới (brand/typosquatting distance) để bắt các trang giả mạo `https://www.<typosquat>` như `steamncommurity.ru`.
3. **Đánh giá theo thời gian (Temporal Split):** Kiểm chứng trên dữ liệu thu thập ở các tháng sau để đo độ suy giảm mô hình (concept drift) theo chiến dịch phishing mới.

## 6. Ứng dụng trình diễn PhishLens

Ứng dụng nhận URL và tính lại đặc trưng từ chuỗi. Mô hình gốc dùng 14 biến tên miền đạt F1 76,36% trên 33.110 dòng kiểm thử PhiUSIIL. Bổ sung 100.937 tên miền từ Kaggle, mở rộng lên 21 biến và kết hợp với hồi quy logistic trên chuỗi ký tự đưa F1 lên 83,29%. Mô hình đối chứng dùng 17 biến URL đạt F1 81,56%. Các đặc trưng này khác bộ 17 cột lấy từ CSV trong mục 3.

Bản đối chứng trước khi tách trang chủ và đường dẫn thêm hạng Tranco ngày 31/12/2019 và chọn ngưỡng trên hai nguồn xác thực PhiUSIIL và Kaggle. F1 nhị phân đạt 83,51% trên PhiUSIIL, 51,15% trên Kaggle và 63,39% trên Mendeley. Giao diện bỏ đường dẫn, tham số và fragment. Hai ngưỡng cảnh báo tạo ba mức. Khi nhập lại 33.110 URL PhiUSIIL, bộ nhập liệu từ chối một URL.

| Đánh giá | Hợp pháp | Giả mạo | Tổng |
|---|---:|---:|---:|
| Nguy cơ thấp | 7.649 | 240 | 7.889 |
| Cần kiểm tra thêm | 11.391 | 4.022 | 15.413 |
| Nguy cơ cao | 220 | 9.587 | 9.807 |

Trên Mendeley, số mẫu phishing bị xếp nguy cơ thấp giảm từ 647 xuống 145. Tỷ lệ cần kiểm tra thêm tăng từ 31,74% lên 62,21%. Phần lớn thay đổi về cảnh báo đến từ cách chọn ngưỡng. [Phân tích Tranco và các ngưỡng](popularity_study.md) · [Nghiên cứu trước](external_study.md) · [Kịch bản demo](../DEMO.md) · [Log](logs/demo_metrics.json).

### 6.1. Kết hợp dữ liệu năm 2026

Mô hình gộp 357.756 mẫu và dùng Tranco 2026 đạt F1 90,02% trên 19.196 tên miền mới, nhưng giảm từ 51,15% xuống 48,61% trên Kaggle cũ. Giao diện cung cấp bản này để đối chiếu. Khi thêm tuổi miền và DNS, F1 trên tập mới đạt 96,94%. Chỉ thêm hai cờ có dữ liệu cũng đạt 96,37%. Trong nhóm có tuổi miền và DNS phân giải thành công, sau khi huấn luyện lại phần cây, F1 tăng từ 88,84% lên 90,37%. [Phân tích dữ liệu thiếu, thí nghiệm SSL độc lập và nguồn](infrastructure_study.md).

### 6.2. Tách trang chủ và đường dẫn

Trên cùng 49.904 trang chủ kiểm thử, bản v1 tách đường dẫn có 667 cảnh báo cao nhầm và 368 mẫu giả mạo xếp thấp. Bản v2 dùng bộ phân loại riêng cho tên miền phụ, đưa hai số này xuống 399 và 331. F1 nhị phân tăng từ 81,14% lên 81,42%. Mô hình đường dẫn riêng đạt F1 63,76% trên 44.530 mẫu. [Đọc cách tạo nhãn, kiểm tra nhóm phổ biến và các giới hạn](scope_study.md).

Trong 12.184 tên miền phụ, v2 giảm cảnh báo cao nhầm từ 360 còn 92. Số mẫu giả mạo xếp thấp giảm từ 52 còn 15 nhưng số mẫu giả mạo xếp cao cũng giảm từ 10.063 còn 9.569. Tổng số trường hợp cần kiểm tra thêm tăng từ 987 lên 1.837. Hệ thống sử dụng [Public Suffix List](../src/psl/public_suffix.md), giảm trọng số của từng mẫu trong các nhóm cùng miền cha có nhiều quan sát và kết hợp mô hình cấu trúc với mô hình cụm ký tự.

Trong nhóm Top 10.000 Tranco có quan sát trang chủ ở tên miền gốc, 320/323 mẫu hợp pháp và 7/8 mẫu phishing cùng được xếp thấp. Đây là cảnh báo về độ phụ thuộc vào thứ hạng. Kết quả 99,71% ở thí nghiệm 19 biến chỉ áp dụng trong phạm vi nghiên cứu PhiUSIIL.

### 6.3. Kế thừa điểm miền cha

Bản v2.1 chỉ xét điểm miền cha khi tên miền phụ đang ở mức cần kiểm tra thêm và đáp ứng [các điều kiện về tiền tố, hạng và điểm rủi ro](scope_study.md). Trên 12.184 tên miền phụ kiểm thử, một mẫu hợp pháp chuyển từ vàng sang xanh. Số mẫu cần kiểm tra giảm từ 1.837 ở v2 xuống 1.836 ở v2.1. Trên toàn bộ 49.904 tên miền, số cần kiểm tra tương ứng là 22.724 và 22.723. Số mẫu giả mạo xếp thấp vẫn là 15. Điều kiện đã được thu hẹp sau khi xem kết quả kiểm thử, nên cần đánh giá lại trên dữ liệu mới.

### 6.4. Tách từ vựng ký tự theo vị trí

Trên 354 tên miền phụ ngoài nhóm PRIVATE có miền cha trong Top 10.000 Tranco ở cả hai mốc, v2.1 xếp 2/36 mẫu giả mạo ở mức thấp. Khi tách TF-IDF cho tiền tố và miền cha, con số này tăng lên 3/36 ở trọng số ký tự 1/3 và 4/36 ở trọng số 30%. Vì vậy, [thử nghiệm](scope_study.md) chỉ dùng để đối chiếu trong giao diện.

## 7. Nguồn

Prasad, A. & Chandra, S. (2024). [PhiUSIIL Phishing URL (Website)](https://archive.ics.uci.edu/dataset/967/phiusil-phishing-url-dataset). UCI Machine Learning Repository, CC BY 4.0. [Bài báo gốc](https://doi.org/10.1016/j.cose.2023.103545). Nhóm đã chuẩn hóa, khử trùng, đảo nhãn và chia lại dữ liệu để phân tích.

Thông tin tác giả, bộ dữ liệu, phiên bản và cách xử lý các nguồn bổ sung được ghi tại [Kaggle và Mendeley](external_study.md), [Tranco JLPY](popularity_study.md), [Kaggle 2026, Tranco N4J7W và UCI 327](infrastructure_study.md).
