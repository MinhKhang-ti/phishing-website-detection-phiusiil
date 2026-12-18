# Phishing Website Detection Using Machine Learning: An Analysis of Data Leakage and Collection Bias

**Bản nộp ngày 18/12/2026** · [Đánh giá cuối kỳ](reports/release_review.md) · [Báo cáo](reports/final_report.md) · [Slide PowerPoint](reports/PhishLens.pptx) · [Slide PDF](reports/PhishLens.pdf)

## Trình diễn PhishLens

Mở [PhishLens.cmd](PhishLens.cmd) trên máy đã chuẩn bị. [Hướng dẫn trình diễn và cài đặt](DEMO.md) · [Số liệu của bản demo](reports/logs/scope_study.json).

Một ô nhập URL, hai điểm độc lập. Tập học có 224.698 trang chủ, trong đó 49.136 tên miền phụ dùng để huấn luyện bộ phân loại riêng. Mô hình đường dẫn dùng 18 đặc trưng tính trong trình duyệt và học từ 187.977 liên kết. Lịch sử trên máy chỉ lưu tên miền và số liệu. [Đánh giá theo nhóm tên miền](reports/scope_study.md) · [So sánh nhóm phổ biến](reports/popular_domains_scoped.csv).

Đồ án phân tích dữ liệu và xây dựng mô hình phát hiện website giả mạo (Phishing Website Detection) sử dụng **PhiUSIIL Phishing URL Dataset** (UCI Machine Learning Repository, ID 967, License CC BY 4.0).

### Thử nghiệm năm 2026

Mở **So sánh với bản thử nghiệm 2026** sau mỗi lần nhập để xem điểm của mô hình học từ 357.756 mẫu cũ và mới. Xem [thực nghiệm tuổi miền, DNS, thứ hạng và SSL](reports/infrastructure_study.md) để tái lập và đọc giới hạn về dữ liệu thiếu.

## Kết quả chính

Mô hình 19 biến đạt recall 99,65% trên 13.850 URL giả mạo trong tập test. Khi chỉ xét 119 URL giả mạo có cùng định dạng trang chủ với lớp hợp pháp, recall còn **63,87%**. Quy tắc chỉ nhìn định dạng đã đạt F1 99,57% toàn tập. Vì vậy nhóm dùng thêm các phép đối chứng về trùng tên miền, nguồn tạo biến và thiên lệch thu thập.

[Đọc báo cáo](reports/final_report.md) · [Thực hành SQLite và gợi ý](notebooks/03_sql_bias_and_recommendations.ipynb) · [Xem số liệu](reports/logs/phase8_bias_study.json)

![Kết quả đối chứng](reports/figures/fig12_bias_study.png)

## Chạy nhanh phần nghiên cứu mới

Nếu đã giải nén gói nộp, dùng [DEMO.md](DEMO.md) để chạy ngay sau khi cài thư viện. Bản nộp chứa cơ sở nghiên cứu SQLite để mở notebook 03. Hai notebook đầu cần dữ liệu gốc hoặc các nhật ký đã lưu. Các lệnh dưới đây dành cho việc tái lập thí nghiệm PhiUSIIL.

Từ thư mục chứa README, dùng Python 3.13 và scikit-learn 1.8.0. Bản 1.7.2 tạo tập test 36.044 dòng với cùng seed nên không thể dùng để so trực tiếp. Với môi trường mới, chạy các lệnh dưới đây. Hai log tham chiếu Phase 4 và Phase 6 đã có trong kho.

```bash
python -m pip install -r requirements.txt
python src/download_data.py
python src/phase3_cleaning_split.py
python src/phase8_bias_study.py
python src/case_recommendations.py --query-id 170345
python -m unittest discover -s tests -p test_study.py
```

Nếu đã có dữ liệu gốc và ba tập đúng kích thước, có thể bắt đầu từ Phase 8. Chương trình dựng lại `data/processed/phiusiil.sqlite` từ [lược đồ](sql/schema.sql), chạy [phân tích thiên lệch](sql/bias.sql), [so sánh kết quả](sql/metrics.sql), [kiểm tra ngưỡng](sql/fixed_threshold.sql) và [đánh giá gợi ý](sql/recommendations.sql). SQLite đi kèm Python. Database và CSV được tạo cục bộ, không đưa lên Git. Notebook 03 có kết quả lưu sẵn, cần tạo database để chạy lại.

Chương 6 dùng cosine trên 17 biến URL để gợi ý năm hồ sơ train thuộc năm tên miền khác nhau cho mỗi hồ sơ validation đã chọn. Dùng `SELECT DISTINCT query_id FROM recommendations ORDER BY query_id;` để xem các ID hỗ trợ. Tránh truy cập các địa chỉ trong dữ liệu gốc.

## Thành phần của bản nộp

| Đường dẫn | Nội dung |
|---|---|
| `src/`, `sql/`, `notebooks/` | Mã nguồn, truy vấn và ba notebook đã lưu kết quả |
| `reports/` | Báo cáo, slide, hình, bảng so sánh và nhật ký |
| `data/processed/phiusiil.sqlite` | Dữ liệu phân tích SQL |
| `data/processed/tranco_*.sqlite` | Hai bảng xếp hạng dùng ngoại tuyến |
| `models/` | Các mô hình cần để chạy demo |
| `web/`, `tests/` | Giao diện và kiểm thử |

## Hướng dẫn cài đặt và tái lập toàn bộ pipeline

1. Cài đặt các thư viện cần thiết (Python 3.13):
   ```bash
   pip install -r requirements.txt
   ```
2. Chạy tuần tự các phase từ đầu đến cuối:
   ```bash
   python src/download_data.py
   python src/phase1_audit.py
   python src/phase2_eda.py
   python src/phase3_cleaning_split.py
   python src/phase4_feature_selection.py
   python src/generate_rule_heatmaps.py
   python src/phase5_modeling.py
   python src/phase6_evaluation_error_analysis.py
   python src/phase8_bias_study.py
   ```
3. Làm theo mục dựng từ mã nguồn trong [DEMO.md](DEMO.md) để tái tạo các tập bổ sung, hai mô hình độc lập và giao diện. Khi đã có dữ liệu Phase 3, bỏ qua hai lệnh đầu của mục đó. Sau khi dựng đầy đủ có thể chạy các lệnh sau.

   ```bash
   python -m unittest discover -s tests -v
   npm --prefix web test
   python src/build_final_presentation.py
   python web/package_demo.py
   python web/package_final.py
   ```

   Kiểm thử giao diện cần Chrome. `build_final_presentation.py` tạo PowerPoint, bản PDF đi kèm là bản trình chiếu dự phòng. Gói chạy nhanh và gói nộp đã có giao diện dựng sẵn, không cần cài Node.js để chạy ứng dụng.

4. Mở các notebook trong `notebooks/` bằng JupyterLab để xem trực tiếp bảng biểu và hình ảnh:
   ```bash
   jupyter lab
   ```
