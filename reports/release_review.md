# PhishLens · Đánh giá cuối kỳ

**Chốt ngày 18/12/2026.** Phiên bản trình diễn `homepage_path_v2_1`. Mục tiêu của đồ án là kiểm tra độ tin cậy của kết quả phân loại khi dữ liệu có dấu hiệu rò rỉ và thiên lệch thu thập. Sản phẩm phù hợp để bảo vệ kết quả nghiên cứu và minh họa giới hạn của học máy. Không dùng điểm thấp làm căn cứ xác nhận an toàn.

[Slide PowerPoint](PhishLens.pptx) · [Bản PDF của slide](PhishLens.pdf) · [Báo cáo nghiên cứu](final_report.md) · [Kịch bản trình diễn](../DEMO.md)

## Kiến thức môn học

| Chương | Minh chứng trong dự án | Đánh giá |
|---|---|---|
| 1 · Nhập môn | Câu hỏi nghiên cứu, định nghĩa nhãn, giả thuyết về cách thu thập và các phép đối chứng | Mục tiêu có thể kiểm tra bằng số liệu |
| 2 · Chuẩn bị dữ liệu | 235.795 dòng gốc, 231.747 dòng sạch, phân hoạch theo nhóm, xử lý nhãn mâu thuẫn | Cần nêu giới hạn của khóa tên miền xấp xỉ |
| 3 · Trực quan hóa | Bộ hình EDA, ma trận nhầm lẫn, phân tích lỗi và biểu đồ đối chứng | Dùng hình 12 để bảo vệ kết luận chính |
| 4 · Học máy | Mốc cơ sở, hồi quy logistic, cây quyết định, rừng ngẫu nhiên, HistGradientBoosting, TF-IDF và chọn ngưỡng | Đã đánh giá theo nguồn và nhóm khó, còn sai lệch theo thời điểm |
| 5 · SQL | 5 tệp SQL, lược đồ SQLite, khóa ngoại, chỉ mục, view, CTE, JOIN, GROUP BY | Tái tính chỉ số từ dự đoán lưu trong SQLite |
| 5x · Pandas | Ghép nhãn và định dạng URL, làm sạch, tổng hợp, xử lý dữ liệu thiếu, phân tích nhóm | Có trong quy trình và notebook |
| 6 · Hệ gợi ý | Gợi ý theo nội dung, cosine, Precision@5, đối chứng ngẫu nhiên | Đo mức trùng nhãn của hồ sơ gợi ý, chưa đánh giá hữu ích với người dùng |

## Ba kết quả cần phân biệt

1. **Nghiên cứu PhiUSIIL.** Mô hình 19 biến có F1 99,71%. Quy tắc định dạng đạt 99,57%. Recall của mô hình là 99,65% trên toàn bộ phishing nhưng chỉ 63,87% trên 119 trang chủ giả mạo cùng định dạng với lớp hợp pháp. Phép chia ngẫu nhiên cho thấy 28,14% dòng kiểm thử trùng nhóm tên miền với tập học. Chia theo nhóm đưa tỷ lệ này về 0 theo khóa đang dùng. Chưa đo trực tiếp tác động riêng của phép chia lên F1.
2. **Demo hiện hành.** [Hai điểm độc lập](scope_study.md). F1 trang chủ là 81,42% trên 49.904 mẫu, F1 đường dẫn là 63,76% trên 44.530 mẫu. Giao diện dùng hai ngưỡng tạo ba mức, còn F1 dùng một ngưỡng riêng. So với v1, số trang chủ hợp pháp xếp cao giảm từ 667 xuống 399, số trang chủ giả mạo xếp thấp giảm từ 368 xuống 331. Trong 12.184 tên miền phụ, số trường hợp cần kiểm tra thêm là 987 ở v1, 1.837 ở v2 và 1.836 ở v2.1. Thay đổi chỉ một mẫu so với v2 chưa đủ để kết luận về hiệu quả kế thừa.
3. **Thí nghiệm dữ liệu mới.** Hạng Tranco 2019 và 2026 được tra từ hai bảng SQLite. Tuổi miền, DNS và SSL chỉ có trong [các thực nghiệm riêng](infrastructure_study.md). F1 96,94% thuộc một phép thử trên Kaggle 2026 có dấu hiệu học từ dữ liệu bị thiếu. SSL được khảo sát riêng trên UCI 327 năm 2015. Ứng dụng không truy vấn trực tuyến các tín hiệu này.

## Rủi ro còn lại

- Trong [mẫu cũ có 982 tên miền mang nhãn hợp pháp](popular_domains_scoped.csv), 976 trường hợp được xếp thấp. Đây là nhóm chỉ có một nhãn, không thể dùng để tính hiệu quả phát hiện phishing.
- Khi chỉ lấy các tên miền gốc thuộc Top 10.000 Tranco có quan sát trang chủ, bản tách riêng xếp thấp 320/323 trang hợp pháp và **7/8 trang mang nhãn phishing**. Ít mẫu phishing và độ phụ thuộc vào thứ hạng là hai giới hạn lớn.
- Các nguồn có thời điểm khác nhau, hạng 2026 có thể chứa thông tin tương lai. Tập kiểm thử đã được xem trong quá trình phát triển. Cần dữ liệu thu thập sau khi chốt mô hình và nhãn xác minh độc lập trước khi suy rộng ra thực tế.

## Kiểm tra bàn giao

- Chạy 14 ô mã của 3 notebook với dữ liệu cục bộ. Kiểm tra toàn vẹn 3 cơ sở SQLite, trong đó cơ sở nghiên cứu có 231.747 hồ sơ, 132.440 dự đoán và 5.510 liên kết gợi ý.
- 31 kiểm thử Python đạt trên môi trường dự án đầy đủ. Có kiểm thử chấm lại các tập kiểm thử từ mô hình đã lưu, đối chiếu nhóm có và thiếu hạng miền cha với [nhật ký](logs/scope_study.json). Thử nghiệm tách TF-IDF chỉ hiển thị để đối chiếu. Kiểm thử xác nhận điểm chính giữ nguyên và nhóm PRIVATE không nhận điểm thử nghiệm.
- Kiểm thử Chrome đạt trên màn hình máy tính và di động. Ô nhập giữ đường dẫn sau khi phân tích. Kiểm thử xác nhận yêu cầu gửi đi và kết quả xem lại từ lịch sử không chứa chuỗi đường dẫn, tham số hay phần sau dấu `#`. Các bước tải JSON và so sánh mô hình cũng đạt.
- Gói nộp có nguồn, mô hình đã huấn luyện, giao diện dựng sẵn, hướng dẫn, slide, báo cáo, notebook và cơ sở nghiên cứu. Các bộ URL thô, tập chia trung gian, lịch sử cá nhân và môi trường Python không được đóng gói. Để chạy lại toàn bộ thí nghiệm, xem [README](../README.md).
