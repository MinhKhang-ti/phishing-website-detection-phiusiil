# PhishLens · Bổ sung dữ liệu và đánh giá ngoài PhiUSIIL

Đây là thí nghiệm trước khi bổ sung Tranco. [Kết quả của bản trình diễn hiện tại](popularity_study.md).

## Dữ liệu đã dùng

| Nguồn | Ban đầu | Dữ liệu dùng trong thí nghiệm |
|---|---:|---|
| [PhiUSIIL, Prasad và Chandra, UCI, 2024](https://archive.ics.uci.edu/dataset/967/phiusil-phishing-url-dataset) | 235.795 URL | Giữ 165.529 dòng học và 33.110 dòng kiểm thử của Phase 3. Dùng 33.107 dòng chọn ngưỡng. |
| [Malicious URLs v1, sid321axn, Kaggle](https://www.kaggle.com/datasets/sid321axn/malicious-urls-dataset) | 651.191 URL | Giữ hai nhãn benign và phishing. Chia 100.937 tên miền học, 21.648 xác thực, 21.506 kiểm thử. |
| [Web page phishing detection v3, Hannousse và Yahiouche, Mendeley Data](https://data.mendeley.com/datasets/c2gw7fy2j4/3) | 11.430 URL | Chỉ kiểm thử trên 3.368 tên miền hợp pháp và 2.504 tên miền giả mạo. |
| [LegitPhish v2, Potpelwar và cộng sự, Mendeley Data](https://data.mendeley.com/datasets/hx4m73v2sf/2) | 101.219 dòng | Sau lọc và loại nhóm trùng UCI chỉ còn 132 tên miền hợp pháp và 26.254 giả mạo. Loại nguồn này khỏi cả học và đánh giá. |

Ứng dụng dùng chuỗi tên miền, bỏ tiền tố www. và phần đường dẫn. Mỗi nguồn bổ sung chỉ giữ một dòng cho mỗi tên miền đã chuẩn hóa, loại toàn bộ tên miền có nhãn mâu thuẫn, gồm 4.037 tên miền trên Kaggle. Nhãn 1 trong thí nghiệm biểu thị phishing. Nhãn gốc của URL có thể mô tả một trang con bị lợi dụng, nên không thể suy rộng cho toàn bộ tên miền.

Loại nhóm tên miền của PhiUSIIL khỏi các nguồn bổ sung, giữ riêng tập kiểm thử Mendeley trước khi lọc Kaggle. Chia Kaggle theo nhóm bằng GroupShuffleSplit với seed 42. Kiểm tra lại nhóm từ tên miền đã phân tích phát hiện một dòng xác thực UCI trùng nhóm huấn luyện. Loại dòng đó cho cả bốn mô hình tên miền. Cách tính eTLD+1 là gần đúng, chưa dùng danh sách hậu tố công cộng đầy đủ. Các bản chia gốc, thí nghiệm SQL và mô hình URL đối chứng vẫn giữ nguyên.

## Chọn mô hình

Bổ sung 72.609 tên miền hợp pháp và 28.328 tên miền phishing vào tập học. Trong đó có 15.664 tên miền hợp pháp có ít nhất ba nhãn sau khi bỏ www. và loại IP khỏi phép đếm. Chỉ số này cũng tính các hậu tố nhiều thành phần như co.uk.

Chọn mô hình có trung bình Average Precision (AP) cao nhất trên hai tập xác thực UCI và Kaggle, mỗi nguồn trọng số bằng nhau. Ngưỡng nhị phân tối đa hóa F1 trên xác thực UCI cho từng mô hình và được giữ nguyên khi đổi nguồn kiểm thử.

| Mô hình | AP xác thực trung bình | F1 PhiUSIIL | F1 Kaggle | F1 Mendeley |
|---|---:|---:|---:|---:|
| 14 biến gốc | 58,01% | 76,36% | 31,36% | 48,36% |
| Thêm Kaggle, giữ 14 biến | 60,72% | 75,81% | 31,58% | 46,88% |
| Thêm Kaggle, 21 biến | 66,75% | 81,29% | 36,60% | 51,46% |
| Thêm Kaggle, 21 biến và chuỗi ký tự | 71,85% | 83,29% | 46,96% | 56,90% |

Bản 21 biến lấy trung bình điểm HistGradientBoosting và hồi quy logistic. Bảy biến bổ sung mô tả độ dài, chữ số, dấu gạch ngang ở từng phần tên miền và mã hậu tố dạng phân loại. Mô hình thứ hai dùng TF-IDF của 43.434 chuỗi dài 2–4 ký tự. Cả hai từ điển được học trên tập huấn luyện. Mọi tên miền dùng chung quy trình.

## Báo nhầm và bỏ sót trong giao diện

Giao diện có ba mức. Trên xác thực UCI, ngưỡng dưới được chọn theo recall ít nhất 90%, ngưỡng trên theo precision ít nhất 90%. Bản mới có hai ngưỡng xấp xỉ 22,879 và 40,655 trên thang 100. Các số đếm dưới đây so sánh bản gốc và bản mới trên dữ liệu đã chuẩn hóa trước khi chạy lại qua ô nhập.

| Tập | Hợp pháp nhiều tầng bị xếp cao | Tất cả hợp pháp bị xếp cao | Phishing bị xếp thấp |
|---|---:|---:|---:|
| PhiUSIIL | 306 → 222 trên 2.836 | 1.155 → 1.149 | 1.404 → 1.265 |
| Kaggle | 2.297 → 1.014 trên 3.178 | 2.979 → 1.640 | 1.620 → 1.947 |
| Mendeley | 314 → 247 trên 559 | 508 → 526 | 560 → 647 |

Cảnh báo nhầm giảm trong nhóm hợp pháp nhiều tầng trên cả ba bộ. Trên toàn bộ Mendeley, cảnh báo nhầm và số mẫu giả mạo bị xếp thấp đều tăng. F1 dùng ngưỡng nhị phân riêng nên có thể tăng cùng lúc. Kết quả mang tính thăm dò vì nhóm đã xem kết quả các mô hình đầu trước khi thử kết hợp chuỗi ký tự. Cần đánh giá tiếp trên dữ liệu mới theo thời gian trước khi dùng để bảo vệ người dùng.

[Xem mã băm, phân bố nhãn và kết quả từng mô hình](logs/external_study.json).
