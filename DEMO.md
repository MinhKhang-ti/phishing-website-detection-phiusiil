# PhishLens · Hướng dẫn trình diễn

Trên máy đã chuẩn bị, nhấp đúp **PhishLens.cmd**. Giữ cửa sổ lệnh mở và truy cập [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Khi kết thúc nhấn Ctrl+C trong cửa sổ lệnh. Có thể chạy `python src/demo_server.py --port 8766 --open` nếu cần cổng khác.

## Kịch bản 90 giây

1. Chọn **Trang chủ**. Xem điểm tên miền của `https://www.example.com`. Bấm **Xem đặc trưng** để giải thích nhóm tính biến từ chuỗi.
2. Chọn **Đường dẫn con**. Ô nhập vẫn hiển thị `https://www.example.com/docs` sau khi phân tích. Điểm tên miền giữ nguyên, thẻ đường dẫn hiển thị điểm riêng.
3. Chọn **URL đáng ngờ** rồi **Xem lý do**. Với tên miền phụ, giao diện hiển thị miền cha và hai điểm thành phần. Mẫu dùng tên miền minh họa. Điểm cosine của năm hồ sơ tham khảo chỉ đo mức giống nhau về cấu trúc.
4. Mở **Lịch sử**, chọn **Xem lại** rồi **Tải kết quả**. Mở **Thực nghiệm** để giải thích số liệu, kể cả các trường hợp bỏ sót.

## So sánh dữ liệu mới

Chọn **So sánh với bản thử nghiệm 2026** để xem điểm của mô hình gộp dữ liệu và hạng Tranco mới. Bản đối chứng 2026 hoạt động ngoại tuyến. Hai điểm trên màn hình chính thuộc phiên bản tách trang chủ và đường dẫn. Mở **Thực nghiệm** để xem ảnh hưởng của tuổi miền, DNS và SSL trên các bộ có sẵn thông tin. [Thiết kế và kết quả](reports/infrastructure_study.md).

## Phạm vi và quyền riêng tư

Ô nhập giữ đường dẫn, tham số và phần sau dấu `#` để bạn xem và chỉnh sửa. Nếu URL không có truy vấn hay phần sau dấu `#`, giao diện bỏ dấu `/` ở cuối. Ứng dụng chỉ nhận HTTP(S) hoặc tên miền, từ chối thông tin đăng nhập trong URL và không mở trang đích hay tra DNS.

Khi bạn chọn **Phân tích**, trình duyệt gửi địa chỉ gốc đến máy chủ cục bộ. Nếu có đường dẫn hoặc truy vấn, trình duyệt gửi kèm 18 đặc trưng số. Phần sau dấu `#` không tham gia tính điểm. Tránh nhập liên kết chứa bí mật vì người xem màn hình có thể đọc được. SQLite chỉ lưu tên miền, thời điểm và số liệu của tối đa 100 lượt tại `data/demo/history.sqlite`. Xóa lịch sử trong giao diện không thay đổi dữ liệu nghiên cứu.

## Đọc đúng kết quả

Hai điểm được tính độc lập. Tập học có 224.698 trang chủ và 187.977 liên kết có đường dẫn hoặc tham số. Bản v2.1 dùng [Public Suffix List đóng gói sẵn](src/psl/public_suffix.md) để nhận diện tên miền phụ sau khi bỏ tiền tố `www.`. Điểm ban đầu gồm 2/3 điểm cấu trúc và 1/3 điểm cụm ký tự. Với một số trường hợp cần kiểm tra thêm, ứng dụng xét thêm điểm miền cha theo [điều kiện kế thừa](reports/scope_study.md). Nhập `music.youtube.com` rồi chọn **Xem lý do** để xem cách tính. Hãy nhập lại các URL trong lịch sử cũ để tính điểm mới.

Nhập `docs.google.com`, chọn **Xem lý do** và cuộn đến **Thử nghiệm tách TF-IDF**. So sánh hai mức trọng số ký tự 1/3 và 30% sau khi tách từ vựng của tiền tố và miền cha. [Kết quả kiểm thử](reports/scope_study.md) cho thấy cả hai phương án đều tăng số mẫu giả mạo bị xếp thấp. Điểm chính và màu cảnh báo vẫn do v2.1 quyết định.

Điểm dưới khoảng 10,96 cho trang chủ hoặc 21,47 cho đường dẫn được xếp thấp. Từ khoảng 69,81 hoặc 71,13 tương ứng được xếp cao. Điểm ở giữa cần kiểm tra thêm. So sánh trước khi làm tròn.

Độ tương đồng của năm hồ sơ tham khảo chỉ dựa trên 14 biến cấu trúc tên miền. Thống kê bao gồm cả các hồ sơ đồng điểm ở vị trí thứ năm. Nhãn của những URL khác không tham gia chấm điểm. [Đánh giá hai mô hình và giới hạn](reports/scope_study.md). Điểm thấp không xác nhận trang an toàn.

## Cài trên máy khác

Bản ZIP đã chứa giao diện dựng sẵn, mô hình và bảng Tranco trong data/processed. Giữ nguyên cấu trúc thư mục. Giải nén, dùng **Python 3.13**, tạo môi trường và cài thư viện một lần. Chỉ nạp mô hình joblib từ bản do nhóm tạo và tin cậy.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-demo.txt
.\PhishLens.cmd
```

## Dựng từ mã nguồn

Chỉ thực hiện phần này nếu cần huấn luyện lại từ mã nguồn. Cài `requirements.txt` trong môi trường Python 3.13 và chạy các lệnh sau từ thư mục dự án. Cần Node.js để dựng giao diện. Có thể bỏ qua hai lệnh đầu nếu đã tạo dữ liệu Phase 3 đúng phiên bản.

```powershell
.\.venv\Scripts\python.exe src/download_data.py
.\.venv\Scripts\python.exe src/phase3_cleaning_split.py
.\.venv\Scripts\python.exe src/download_external.py
.\.venv\Scripts\python.exe src/prepare_external.py
.\.venv\Scripts\python.exe src/external_study.py
.\.venv\Scripts\python.exe src/popularity.py
.\.venv\Scripts\python.exe src/popularity_study.py
.\.venv\Scripts\python.exe src/demo_model.py --popularity
.\.venv\Scripts\python.exe src/prepare_infrastructure.py
.\.venv\Scripts\python.exe src/infrastructure_models.py
.\.venv\Scripts\python.exe src/infrastructure_study.py
.\.venv\Scripts\python.exe src/prepare_scopes.py
.\.venv\Scripts\python.exe src/train_scopes.py
.\.venv\Scripts\python.exe src/audit_scopes.py
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_demo.py'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_popularity.py'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_scopes.py'
npm --prefix web test
```

Kiểm thử trình duyệt cần Chrome và dùng file lịch sử thử nghiệm riêng. Nguồn dữ liệu [Prasad và Chandra, PhiUSIIL (2024), UCI 967](https://archive.ics.uci.edu/dataset/967/phiusil-phishing-url-dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nhóm đã khử trùng, đảo nhãn, chia nhóm, tính lại các đặc trưng và huấn luyện mô hình.
