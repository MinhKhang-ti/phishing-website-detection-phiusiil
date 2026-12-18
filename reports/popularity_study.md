# PhishLens · Độ phổ biến và ngưỡng cảnh báo

## Câu hỏi và dữ liệu

Việc thêm thứ hạng có giúp xếp hạng nguy cơ tốt hơn không? Bao nhiêu thay đổi trong giao diện đến từ việc chọn lại ngưỡng?

Dùng [Tranco JLPY ngày 31/12/2019](https://tranco-list.eu/list/JLPY) của Le Pochat và cộng sự, [NDSS 2019](https://doi.org/10.14722/ndss.2019.23386). Bảng JLPY tổng hợp Alexa, Umbrella, Majestic và Quantcast. [Tranco](https://tranco-list.eu/) cung cấp mã cố định để tái lập. Đây là thứ hạng lịch sử, không xác nhận uy tín hay tình trạng an toàn hiện tại. Chọn bản cũ để hạn chế dùng thông tin tương lai. Thiếu ngày thu thập từng URL nên chưa loại trừ hoàn toàn rò rỉ theo thời gian.

Giữ nguyên [các tập đã chia theo nhóm](external_study.md). Chỉ lấy tên miền đã chuẩn hóa. Tra nhóm tên miền đăng ký xấp xỉ bằng truy vấn có tham số trong `data/processed/tranco_JLPY.sqlite`. Bảng `domain_popularity` có một triệu dòng và khóa chính domain. 81.167 trong 266.466 dòng học có hạng. Các tên miền con có thể dùng chung hạng với dịch vụ lưu trữ. Mô hình cây nhận NaN khi thiếu hạng, giao diện hiển thị “Chưa có hạng”. Không truy cập trang đích.

## Thiết kế đối chứng

Giữ nguyên mô hình TF-IDF và hồi quy logistic. Mô hình HistGradientBoosting được huấn luyện lại trên 21 biến cũ và một biến thứ hạng. Điểm là trung bình của hai mô hình. Chỉ chọn bản có thứ hạng khi Average Precision tăng trên cả hai tập xác thực. AP tăng từ 91,31% lên 92,27% trên PhiUSIIL và từ 52,40% lên 54,08% trên Kaggle. Không dùng nhãn Mendeley để chọn mô hình hay ngưỡng.

Bản gốc ở đây là bản kết hợp 21 biến và chuỗi ký tự. Thử cả hai cách chọn ngưỡng trên từng mô hình. Cách cũ dùng 33.107 dòng xác thực UCI. Cách mới thêm 21.648 dòng xác thực Kaggle.

- Ngưỡng nhị phân 32,518/100 tối đa hóa F1 trên tập xác thực gộp, mỗi nguồn có tổng trọng số bằng nhau.
- Dưới 14,538/100 là nguy cơ thấp. Chọn ngưỡng lớn nhất giữ được ít nhất 90% ca phishing ở hai nhóm còn lại trên từng nguồn xác thực.
- Từ 55,593/100 là nguy cơ cao. Chọn ngưỡng nhỏ nhất đạt precision 90% trên tập xác thực gộp với trọng số hai nguồn bằng nhau. Khoảng giữa cần kiểm tra thêm. Các số được làm tròn sau khi so sánh.

| Phương án | F1 PhiUSIIL | F1 Kaggle | F1 Mendeley |
|---|---:|---:|---:|
| Bản trước | 83,29% | 46,96% | 56,90% |
| Chỉ đổi cách chọn ngưỡng | 82,57% | 48,86% | 59,17% |
| Thêm Tranco, chọn ngưỡng theo cách cũ | 83,91% | 49,28% | 61,28% |
| Thêm Tranco và chọn ngưỡng trên hai nguồn | 83,51% | 51,15% | 63,39% |

## Tác động của ba mức cảnh báo

| Tập kiểm thử | Hợp pháp xếp cao | Phishing xếp thấp | Phishing xếp cao | Cần kiểm tra thêm |
|---|---:|---:|---:|---:|
| PhiUSIIL | 1.149 → 220 | 1.265 → 240 | 10.651 → 9.588 | 21,37% → 46,55% |
| Kaggle | 1.640 → 584 | 1.947 → 606 | 2.252 → 1.399 | 28,77% → 65,54% |
| Mendeley | 526 → 174 | 647 → 145 | 1.122 → 729 | 31,74% → 62,21% |

Các bảng dùng toàn bộ dữ liệu chuẩn hóa. Khi nhập lại qua Python, một URL PhiUSIIL bị từ chối. Bảng trong demo về lượt được nhận do đó có 9.587 ca phishing nguy cơ cao.

Phần lớn mức giảm số ca giả mạo bị xếp thấp đến từ việc mở rộng khoảng cần kiểm tra. Riêng trên Kaggle, chỉ đổi ngưỡng đã giảm từ 1.947 xuống 612, thêm Tranco giảm tiếp xuống 606. Số cảnh báo cao đúng cũng giảm. Precision của cảnh báo cao trên Kaggle chỉ đạt 70,55% và trên Mendeley đạt 80,73%. Đặc biệt, 291 trong 997 mẫu phishing có hạng trên Kaggle bị xếp thấp. Cần đánh giá riêng nhóm này trên mẫu mới theo thời gian.

Trên PhiUSIIL, bỏ nhóm web.app khi đánh giá cho F1 72,55%. Nếu mỗi nhóm tên miền có tổng trọng số bằng nhau thay vì mỗi URL có cùng trọng số, F1 còn 66,69%. Đây là phân tích độ nhạy. Các tập kiểm thử đã được xem trong nghiên cứu trước nên chưa phải phép kiểm định cuối trên dữ liệu hoàn toàn mới.

[Xem kết quả bốn phương án và SHA-256](logs/popularity_study.json) · [Kết quả demo](logs/demo_metrics.json).
