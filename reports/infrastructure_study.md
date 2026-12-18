# PhishLens · Thử nghiệm dữ liệu 2026

**Quyết định triển khai.** Giữ mô hình đang dùng để kết luận chính. Nút **So sánh với bản thử nghiệm 2026** chạy một mô hình khác học từ cả dữ liệu cũ và mới, dùng hạng Tranco N4J7W tra trên SQLite. Cả hai dùng chung ô nhập tên miền. Tuổi miền, DNS và SSL chỉ dùng trong thực nghiệm vì ứng dụng không truy vấn mạng và thiếu bản ghi tương ứng cho địa chỉ tùy ý.

## Nguồn và chia dữ liệu

- [Phishing URL Features Dataset](https://www.kaggle.com/datasets/elifzelik/phishing-url-features-dataset), Ozcelik, ElSilk và Osmanoglu, 2026, CC BY 4.0, [DOI](https://doi.org/10.34740/kaggle/dsv/15339081). Dùng URL, nhãn 1 cho phishing, tuổi miền và các cột DNS đo sẵn. Năm công bố không cho biết thời điểm chính xác từng URL được đo.
- [Tranco N4J7W](https://tranco-list.eu/list/N4J7W/1000000), Le Pochat và cộng sự. Một triệu tên miền tổng hợp từ CrUX, Farsight, Majestic, Radar và Umbrella trong thời gian 18/11–17/12/2026. Bảng này mới hơn các URL học. Có nguy cơ dùng thông tin tương lai khi chấm dữ liệu cũ. Giữ [Tranco JLPY](popularity_study.md) để đối chiếu.
- [UCI Phishing Websites 327](https://archive.ics.uci.edu/dataset/327/phishing+websites), Mohammad, Thabtah và McCluskey, 2015, CC BY 4.0. Thí nghiệm SSL riêng trên 11.055 dòng. Bộ này thiếu khóa tên miền để nối.

Trong 579.920 dòng có 579.064 URL qua bộ nhập. Bỏ 158 tên miền có hai nhãn và giữ quan sát đầu tiên cho mỗi tên miền chuẩn hóa, còn 219.179. Bỏ tiếp 88.984 tên miền có nhóm trùng bất kỳ tập nào của PhiUSIIL, Kaggle cũ và Mendeley. Khóa nhóm là eTLD+1 xấp xỉ. Còn 130.195 tên miền chia theo nhóm với seed 42.

| Phần mới | Hợp pháp | Phishing | Tổng |
|---|---:|---:|---:|
| Học | 31.031 | 60.259 | 91.290 |
| Xác thực | 6.605 | 13.104 | 19.709 |
| Kiểm thử | 6.570 | 12.626 | 19.196 |

Gộp 91.290 mẫu học mới với 266.466 mẫu cũ. Học lại từ điển hậu tố và mô hình hồi quy logistic trên TF-IDF chuỗi tên miền. Mỗi phương án lấy trung bình điểm mô hình chuỗi và HistGradientBoosting. Cấu trúc tên miền và Tranco có mặt ở cả ba nguồn học. Tuổi miền và DNS ở hai nguồn cũ được để thiếu. Không sao chép kết quả tra cứu từ một tên miền khác.

Các phương án thử nghiệm chọn ngưỡng nhị phân tối đa F1 trên ba tập xác thực với tổng trọng số bằng nhau theo nguồn. Giữ nguyên ngưỡng cũ ở dòng đầu. Cách chọn ngưỡng thấp và cao theo [nghiên cứu trước](popularity_study.md), mở rộng sang ba nguồn. Không dùng Mendeley để chọn ngưỡng. Đã xem các tập cũ từ trước, kết quả mang tính thăm dò.

## F1 trên bốn tập kiểm thử

| Phương án | PhiUSIIL | Kaggle cũ | Mendeley | Kaggle 2026 |
|---|---:|---:|---:|---:|
| Đang dùng | 83,51% | 51,15% | 63,39% | 84,05% |
| Gộp dữ liệu, Tranco 2019 | 83,40% | 49,08% | 65,36% | 88,03% |
| Gộp dữ liệu, Tranco 2026 | 83,19% | 48,61% | 63,53% | 90,02% |
| Tranco 2026 và tuổi miền | 84,02% | 47,34% | 61,56% | 93,37% |
| Tranco 2026 và DNS | 84,09% | 43,76% | 56,38% | 96,86% |
| Tranco 2026 và hai cờ có dữ liệu | 84,17% | 45,73% | 58,89% | 96,37% |
| Tranco 2026, tuổi miền và DNS | 84,12% | 43,91% | 56,71% | 96,94% |
| Tranco 2019, tuổi miền và DNS | 84,15% | 46,99% | 60,63% | 94,44% |

So sánh từng cột vì tỷ lệ lớp và cách lấy mẫu khác nhau giữa các nguồn. Với cùng hạng 2019, việc gộp thêm dữ liệu làm AP xác thực giảm ở PhiUSIIL và Kaggle cũ. Bản dùng Tranco 2026 cũng giảm AP xác thực trên Kaggle cũ từ 54,08% xuống 51,91%. Do đó cả hai đều chưa phù hợp để thay bản chính.

## Kiểm tra thiên lệch do thiếu dữ liệu

Tuổi được để thiếu nếu WHOIS thất bại, thiếu năm tạo hay tuổi không dương. DNS gồm trạng thái phân giải, MX, TXT, NS, TTL, số IP, số CNAME và chỉ báo IP riêng. Bỏ giá trị DNS khi truy vấn thất bại. Ở tập mới, thiếu tuổi trên 6.520/12.626 mẫu phishing và 766/6.570 mẫu hợp pháp. Hai cờ chỉ cho biết có tuổi và có dữ liệu phân giải DNS, không cho biết giá trị. Thêm hai cờ vào mô hình kết hợp đã đạt F1 96,37%. Cờ cũng có thể tiết lộ nguồn thu thập vì các bộ cũ không có các cột này.

Sau khi thấy kết quả trên, nhóm làm thêm đối chứng. Chỉ giữ mẫu 2026 có tuổi, đủ dữ liệu DNS và phân giải thành công trong cả ba phần. Giữ cố định mô hình chuỗi học từ các nguồn gộp. Học lại phần cây trên 42.618 mẫu đủ dữ liệu, chọn ngưỡng trên 9.418 mẫu và kiểm thử trên 8.818 mẫu. Hai cờ có dữ liệu đều cố định.

| Tranco 2026 kèm các tín hiệu | F1 |
|---|---:|
| Cấu trúc và chuỗi tên miền | 88,84% |
| Thêm tuổi | 88,76% |
| Thêm DNS | 89,93% |
| Thêm tuổi và DNS | 90,37% |

Mức tăng khi thêm cả hai là 1,54 điểm phần trăm tính trước làm tròn. Đây là nhóm con chọn theo khả năng quan sát, chưa đại diện cho mọi tên miền. Không suy ra mức tăng trên URL thực tế từ 96,94%.

## SSL trên UCI 327

Dùng nhãn -1 cho phishing, kiểm định chéo 5 phần, gộp các dòng có cùng vector 30 biến vào một phần để hạn chế trùng lặp. Có 5.785 nhóm vector. Không có tên miền để tách theo tên miền. Bảy biến URL đầu tiên cho F1 71,82%. Thêm tuổi, DNS và lưu lượng web cho 78,45%. Thêm tiếp SSLfinal_State cho 90,53%. Biến SSL này mã hóa cả HTTPS và đánh giá chứng chỉ theo quy tắc cũ. Lưu lượng là biến của UCI, không phải hạng Tranco. Không có trường chứng chỉ TLS tương đương trên Kaggle 2026.

## Tái lập

Sau khi tạo bản demo gốc theo DEMO.md, chạy lần lượt từ thư mục mã nguồn. Tệp tải về được kiểm SHA-256. Chỉ dùng dữ liệu đóng gói, không truy cập các URL trong tệp.

```powershell
python src/prepare_infrastructure.py
python src/infrastructure_models.py
python src/infrastructure_study.py
python -m unittest discover -s tests
npm --prefix web run build
npm --prefix web test
python web/package_demo.py
```

[Nhật ký chi tiết](logs/infrastructure_study.json) chứa mã băm, ngưỡng, ma trận nhầm lẫn, tỷ lệ cần kiểm tra thêm và kết quả từng đối chứng.
