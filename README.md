# Phishing Website Detection — Data Science Project

Đồ án phân tích dữ liệu và xây dựng mô hình phát hiện website giả mạo (Phishing Website Detection) sử dụng **PhiUSIIL Phishing URL Dataset** (UCI Machine Learning Repository, ID 967, License CC BY 4.0).

## Điểm nổi bật về phương pháp khoa học
* **Kiểm định và xử lý Data Leakage & Collection Bias:** Chứng minh bằng số liệu thực tế vấn đề của `URLSimilarityIndex`, `FILENAME`, chuẩn hóa `https://www.` ở 100% lớp Legitimate, và `76.78%` trang Phishing có `LineOfCode < 102`.
* **Chia dữ liệu theo Domain (`eTLD+1`):** Sử dụng `StratifiedGroupKFold(n_splits=7)` để đảm bảo không có tên miền gốc nào xuất hiện đồng thời ở Train, Validation và Test.
* **Đối chứng 2 nhánh mô hình:** Track A (`46` Clean Core features) vs Track B (`19` URL-Only Debiased features, không phụ thuộc HTML crawl bias).
* **Error Analysis thực nghiệm:** Chứng minh `87.76%` ca Phishing bị bỏ sót (`FN`) trên Track B thuộc nhóm trang chủ `https://www.<domain-giả-mạo>`.

## Cấu trúc thư mục

```text
BookDataScience/
├── data/
│   ├── raw/                  # Dữ liệu gốc tải từ UCI (không chỉnh sửa)
│   └── processed/            # train.csv, val.csv, test.csv chia theo eTLD+1
├── notebooks/
│   ├── 01_eda_and_data_audit.ipynb
│   └── 02_preprocessing_modeling_and_evaluation.ipynb
├── src/
│   ├── download_data.py                   # Phase 0: Tải & kiểm tra SHA-256 dataset UCI
│   ├── phase1_audit.py                    # Phase 1: Kiểm định chất lượng dữ liệu gốc
│   ├── phase2_eda.py                      # Phase 2: EDA & sinh biểu đồ fig01-fig06
│   ├── generate_rule_heatmaps.py          # Phase 4b: Heatmap chuẩn hóa theo quy tắc cố định
│   ├── phase3_cleaning_split.py           # Phase 3: Làm sạch, đổi nhãn & chia eTLD+1
│   ├── phase4_feature_selection.py        # Phase 4: Phân tích biến & ablation trên Val
│   ├── phase5_modeling.py                 # Phase 5: Huấn luyện, tuning & chọn ngưỡng trên Val
│   └── phase6_evaluation_error_analysis.py # Phase 6: Đánh giá Test & Error Analysis
├── reports/
│   ├── figures/                           # 12 biểu đồ PNG chất lượng cao
│   ├── logs/                              # Log JSON cho từng phase
│   ├── phase1_data_quality_audit.md
│   ├── phase2_eda_report.md
│   ├── phase3_cleaning_report.md
│   ├── phase4_feature_selection_report.md
│   ├── phase5_model_report.md
│   ├── phase6_evaluation_report.md
│   ├── final_report.md                    # Báo cáo tổng kết cuối cùng (Phase 7)
│   └── decision_log.md                    # Nhật ký toàn bộ quyết định kỹ thuật
├── models/
│   ├── phase3_preprocessor.joblib
│   └── phase5_models.joblib
├── docs/
├── requirements.txt
└── README.md
```

## Hướng dẫn cài đặt và tái lập toàn bộ pipeline

1. Cài đặt các thư viện cần thiết (Python 3.13+):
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
   ```
3. Mở các notebook trong `notebooks/` bằng JupyterLab để xem trực tiếp bảng biểu và hình ảnh:
   ```bash
   jupyter lab
   ```
