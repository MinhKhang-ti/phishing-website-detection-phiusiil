# PhishLens · Tách trang chủ và đường dẫn

## Điểm thay đổi

Bản v2 chấm riêng trang chủ và đường dẫn, đồng thời có bộ phân loại dành cho tên miền phụ. Nhãn của một URL có đường dẫn không được gán cho trang chủ. Ví dụ, 10 quan sát có tên miền chuẩn hóa là google.com trong phần học PhiUSIIL đều có phần sau tên miền và mang nhãn phishing. Không quan sát nào trong số này được dùng để học điểm trang chủ. Không có quy tắc riêng cho bất kỳ tên miền hay thương hiệu nào.

**Giới hạn về nhãn.** Các nguồn không cung cấp kết luận đã xác minh cho toàn bộ tên miền. Dùng nhãn của URL trang chủ làm đại diện cho trang chủ đó, không suy rộng ra mọi trang trên cùng tên miền.

## Cách tách dữ liệu

Dùng [các nguồn đã chuẩn hóa](external_study.md) và [bộ 2026](infrastructure_study.md), giữ phân hoạch nhóm tên miền xấp xỉ cũ. Khôi phục đường dẫn từ khóa chuẩn hóa của PhiUSIIL và URL gốc của các nguồn bổ sung đã lọc. Bỏ cổng ghi rõ, fragment và dấu gạch chéo cuối. Loại xung đột trong cùng đơn vị dự báo, kiểm tra lại nhóm không giao nhau giữa học, xác thực và kiểm thử. Các bộ bổ sung vẫn phụ thuộc vào bước lọc tên miền trước đây nên có thể thiếu tên miền từng xuất hiện với cả hai nhãn.

- **Tên miền** dùng một dòng mỗi tên miền có trang chủ quan sát được, 224.698 dòng học, 48.207 dòng xác thực. 21 biến cấu trúc và bốn cột hạng Tranco. Hạng 2019 và 2026 của tên miền gốc và của miền cha khi xét tên miền con được đặt vào hai cặp cột khác nhau. Giá trị không có để thiếu. Tín hiệu hạng 2026 có thể chứa thông tin tương lai so với URL cũ.
- **Đường dẫn** dùng tối đa ba URL khác nhau mỗi tên miền, 187.977 dòng học, 40.459 dòng xác thực. 18 biến đếm và độ dài mô tả đường dẫn, truy vấn, ký tự đặc biệt và dạng đuôi tệp. Không đưa điểm tên miền hoặc hạng Tranco vào mô hình này. PhiUSIIL không có trang con hợp pháp nên chỉ kiểm tra riêng trên 2.061 đường dẫn phishing của phần test PhiUSIIL, không dùng để học, chọn ngưỡng hoặc tính F1 gộp của đường dẫn.

Mỗi mô hình chọn ngưỡng F1 trên tập xác thực, tổng trọng số mỗi nguồn bằng nhau. Giao diện sử dụng hai ngưỡng riêng cho mỗi mô hình. Với trang chủ, chọn khoảng kiểm tra sao cho hai loại lỗi quyết định trên tập xác thực không vượt bản cũ. Với đường dẫn, dùng mục tiêu recall 90% ở ngưỡng dưới và precision 90% ở ngưỡng trên trên dữ liệu xác thực có trọng số. So sánh trước khi làm tròn. Không lấy trung bình hai điểm.

## Tên miền phụ trong bản v2

Sau bước chuẩn hóa bỏ `www.`, hệ thống dùng phần ICANN của [Public Suffix List](../src/psl/public_suffix.md) để tìm miền đăng ký. Ví dụ, `a.example.edu.vn` có tiền tố `a` và miền cha `example.edu.vn`. Các mục PRIVATE cung cấp một cờ về nền tảng dùng chung. Dữ liệu ngoại tuyến lấy từ OpenJDK 21.0.11, phiên bản danh sách `1cbd6e71`, kèm giấy phép MPL 2.0. Hệ thống kiểm tra mã SHA-256 khi nạp. Bản v2 giữ nguyên điểm v1 cho các địa chỉ ngoài nhóm tên miền phụ, kể cả cách tra hạng theo khóa xấp xỉ cũ của chúng.

Tập trang chủ có 49.136 tên miền phụ dùng để học, thuộc 18.898 miền cha. Kiểm tra lại theo miền cha ICANN cho thấy không trùng nhóm giữa các tập trang chủ. Mỗi mẫu có trọng số tỷ lệ nghịch với căn bậc hai số mẫu cùng cha. Hai thành phần cùng học trên tập này.

- HistGradientBoosting dùng 25 cột chung với hạng của miền cha và 31 cột bổ sung. Nhóm bổ sung gồm 14 biến cho tiền tố, 14 cho miền cha, số lần tiền tố xuất hiện trong tập học trừ chính dòng đang học, tỷ lệ độ dài và cờ PRIVATE. Hai lớp có tổng trọng số bằng nhau.
- Hồi quy logistic dùng TF-IDF của cụm 2–4 ký tự trên tiền tố và miền cha có dấu phân cách. Từ vựng và tần suất chỉ lấy từ tập học.

Sau khi so sánh các phương án trên 12.170 tên miền phụ xác thực, nhóm chọn trọng số 2/3 cho cây và 1/3 cho mô hình ký tự. Trên tập xác thực, số cảnh báo cao nhầm giảm từ 451 còn 111, số mẫu giả mạo xếp thấp giảm từ 43 còn 19. Giữ nguyên ngưỡng nhị phân và hai ngưỡng giao diện của v1 để so sánh. Điểm tổng hợp chưa được hiệu chỉnh thành xác suất.

| Nhóm kiểm thử | Số mẫu | Hợp pháp xếp cao v1 → v2 | Giả mạo xếp thấp v1 → v2 | Giả mạo xếp cao v1 → v2 |
|---|---:|---:|---:|---:|
| Có hạng miền cha ở ít nhất một mốc | 7.587 | 101 → 31 | 44 → 13 | 6.103 → 6.023 |
| Thiếu hạng ở cả hai mốc | 4.597 | 259 → 61 | 8 → 2 | 3.960 → 3.546 |
| Toàn bộ tên miền phụ | 12.184 | 360 → 92 | 52 → 15 | 10.063 → 9.569 |

F1 nhị phân tăng từ 96,41% lên 97,09% trong nhóm này. Trong 1.573 mẫu hợp pháp, số mẫu xếp thấp giảm từ 722 còn 671. Trong 10.611 mẫu giả mạo, tỷ lệ xếp cao giảm từ 94,84% còn 90,18%. Tổng số mẫu cần kiểm tra thêm tăng từ 987 lên 1.837. Nhóm thiếu hạng vẫn có 61/401 mẫu hợp pháp bị xếp cao. Dữ liệu nghiêng về lớp giả mạo và nhiều mẫu có cùng miền cha. Các số đo tính theo từng địa chỉ, chưa đại diện cho lưu lượng thực tế.

## V2.1 · Kế thừa có điều kiện

Giữ nguyên mô hình, ngưỡng và cách chấm đường dẫn của v2. Chỉ xét tên miền phụ đang ở mức cần kiểm tra thêm khi cả hai điểm thành phần dưới ngưỡng cao. Tiền tố phải là một nhãn chỉ gồm chữ cái, ngoài nhóm PRIVATE. Miền cha theo Public Suffix List phải khớp khóa tra hạng của mô hình gốc, có điểm thấp và nằm trong Top 10.000 Tranco ở cả hai mốc.

Với mỗi tiền tố, đếm số miền cha khác nhau có nhãn hợp pháp G và giả mạo B trong tập học trang chủ ngoài nhóm PRIVATE. Chỉ xét G ≥ 3 và G > B. Trọng số miền cha là `w = min(0.9, (G+1)/(G+B+2))`. Điểm sau điều chỉnh bằng `(1-w) × điểm v2 + w × điểm miền cha`. Đây là quy tắc thử nghiệm, chưa hiệu chỉnh thành xác suất. Điểm cha chỉ tính khi dự đoán, không dùng làm cột huấn luyện. Không có ngoại lệ theo thương hiệu.

Khi chỉ yêu cầu có hạng ở cả hai mốc, 19 mẫu hợp pháp và 3 mẫu giả mạo trong tập kiểm thử chuyển từ vàng sang xanh. Sau khi giới hạn Top 10.000, chỉ 1/12.170 mẫu xác thực và 1/12.184 mẫu kiểm thử đổi màu. Cả hai có nhãn hợp pháp. F1 nhị phân không đổi. Vì đã xem tập kiểm thử khi thu hẹp điều kiện và số mẫu thay đổi rất ít, kết quả này chưa xác nhận hiệu quả trên dữ liệu mới.

## Thử nghiệm tách TF-IDF của tiền tố và miền cha

V2.1 dùng chung từ vựng của hai phần. Thí nghiệm huấn luyện hai bộ TF-IDF ký tự 2–4 riêng trên cùng 49.136 mẫu học, chuẩn hóa riêng rồi ghép các cột để huấn luyện hồi quy logistic. Mỗi cụm ký tự có thể có hệ số khác nhau tùy vị trí và không có cụm nào bắc qua ranh giới giữa hai phần. Trọng số theo miền cha, điểm cấu trúc, ngưỡng và điều kiện kế thừa giữ nguyên. Mỗi phương án tự xét lại điều kiện kế thừa với điểm ký tự của nó.

Chỉ so sánh các miền phụ ngoài nhóm PRIVATE có miền cha trong Top 10.000 Tranco ở cả hai mốc 2019 và 2026. Hai lần quan sát chưa chứng minh hạng ổn định trong suốt thời gian giữa hai mốc. Cả hai phương án chỉ hiển thị trong **Xem lý do**, tách khỏi điểm quyết định của v2.1.

| Phương án | F1 xác thực (369 mẫu) | F1 kiểm thử (354 mẫu) | Hợp pháp xếp cao | Giả mạo xếp thấp | Giả mạo xếp cao |
|---|---:|---:|---:|---:|---:|
| V2.1, ký tự chiếm 1/3 | 81,25% | 45,76% | 23 | 2 | 16 |
| Tách TF-IDF, ký tự chiếm 1/3 | 83,20% | 42,74% | 23 | 3 | 16 |
| Tách TF-IDF, ký tự chiếm 30% | 82,64% | 44,25% | 23 | 4 | 15 |

Ba cột cuối dùng hai ngưỡng giao diện trên tập kiểm thử gồm 318 mẫu hợp pháp và 36 mẫu giả mạo. F1 dùng ngưỡng nhị phân riêng. Trên tập xác thực, giảm trọng số ký tự xuống 10% làm một mẫu giả mạo bị xếp thấp, bỏ tín hiệu ký tự làm sáu mẫu bị xếp thấp. Mức 30% giữ số mẫu hợp pháp xếp thấp bằng v2.1 trên tập xác thực, nhưng kết quả kiểm thử kém hơn v2.1. Tập này từng được dùng khi đánh giá các phiên bản trước. Chưa đủ bằng chứng để thay mô hình chính. Xem `home.subdomains.val.split_tfidf` và `home.subdomains.test.split_tfidf` trong [nhật ký](logs/scope_study.json).

## Kết quả kiểm thử

| Mô hình | Số mẫu | F1 nhị phân | Hợp pháp xếp cao | Phishing xếp thấp | Cần kiểm tra thêm |
|---|---:|---:|---:|---:|---:|
| Bản cũ trên cùng trang chủ | 49.904 | 82,15% | 754 | 342 | 23.998 |
| Trang chủ tách riêng v1 | 49.904 | 81,14% | 667 | 368 | 21.874 |
| Trang chủ có bộ phân loại tên miền phụ v2 | 49.904 | 81,42% | 399 | 331 | 22.724 |
| Trang chủ có kế thừa có điều kiện v2.1 | 49.904 | 81,42% | 399 | 331 | 22.723 |
| Đường dẫn trên các nguồn có cả hai nhãn | 44.530 | 63,76% | 381 | 1.473 | 23.404 |

So với v1, bản v2 giảm 268 cảnh báo cao nhầm và 37 mẫu phishing xếp thấp. Đường dẫn chỉ được đánh giá theo hình thức, chưa đọc nội dung trang hay xác minh đích chuyển hướng. Điểm thấp không xác nhận an toàn.

Trên [982 tên miền gốc có nhãn hợp pháp trong khảo sát cũ](popular_domains_scoped.csv), số trường hợp xếp thấp tăng từ 429 lên 976, 6 trường hợp cần kiểm tra và không có trường hợp xếp cao. Nhãn của nhóm này có thể đến từ URL con. Khi chỉ xét tên miền gốc Top 10.000 Tranco có quan sát trang chủ trong test, bản mới xếp thấp 320/323 mẫu hợp pháp và **7/8 mẫu mang nhãn phishing**. Cỡ mẫu phishing này quá nhỏ để ước lượng tỷ lệ tổng thể nhưng cho thấy rủi ro phụ thuộc vào độ phổ biến. Các tập đã được xem trong quá trình phát triển, kết quả chỉ dùng cho thí nghiệm.

## Cách đọc giao diện

Ô nhập giữ đường dẫn và tham số để người dùng kiểm tra lại. Mỗi lần phân tích, trình duyệt tính lại các đặc trưng từ nội dung đang hiển thị. Máy chủ cục bộ chỉ nhận địa chỉ gốc và các số đếm, không nhận chuỗi đường dẫn, tham số hay phần sau dấu `#`. SQLite lưu riêng kết quả của hai mô hình. Bảng hồ sơ hiển thị năm ví dụ và thống kê cả những hồ sơ bằng điểm ở vị trí thứ năm. Số nhãn trong bảng không quyết định điểm.

[Xem kết quả chi tiết](logs/scope_study.json) · [Kiểm tra nhóm phổ biến](logs/scope_audit.json).
