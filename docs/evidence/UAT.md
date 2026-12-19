# Kết quả nghiệm thu cuối kỳ

Máy chủ chạy trên localhost với cơ sở dữ liệu tạm riêng. Mỗi phiên khách và thu ngân có cookie riêng. Các mã giao dịch và mã tham chiếu được sinh lại trong mỗi lần chạy.

| Mã | Kịch bản | Quan sát | Kết quả |
|---|---|---|---|
| UAT01 | Đăng nhập, xem đơn và lịch sử | An chỉ thấy #001 150.000 và #003 200.000. không thấy đơn Bình. mật khẩu sai HTTP 401. | PASS |
| UAT02 | Tạo tiền mặt | Payment #4: 200.000 VND, PENDING, đơn #003 WAITING_PAYMENT. bỏ qua amount=1 từ form. | PASS |
| UAT03 | Hai yêu cầu đồng thời | HTTP 303 và 409. SQLite chỉ có 1 giao dịch hoạt động cho đơn #003. | PASS |
| UAT04 | Thu ngân xác nhận | SUCCESS + PAID, ProcessedAt có giá trị. Khách/CSRF sai 403. xác nhận lại 409. | PASS |
| B01 | Khách không thể tự xác nhận | POST biểu mẫu QR cũ và đường dẫn xác nhận trả 403. Đơn #005 vẫn chờ, giao dịch PENDING. Yêu cầu trùng bị chặn. | PASS |
| UAT05 | QR mô phỏng thất bại | Thu ngân xác nhận FAILED, đơn #005 vẫn WAITING_PAYMENT. Khách được thử lại. | PASS |
| UAT06 | Thử lại và thành công | Thu ngân xác nhận SUCCESS, đơn #005 PAID. Mã tham chiếu mới, giữ lần FAILED, không ghi IPN giả. | PASS |
| UAT07 | Phân quyền và đơn không hợp lệ | Sai chủ 404. đơn CANCELLED hoặc PAID không được trả tiền (409). khách vào thu ngân 403. | PASS |
| UAT08a | Lọc lịch sử, tải lại | Đơn #005 có 2 giao dịch: 1 FAILED, 1 SUCCESS. bộ lọc đúng. reload vẫn PAID, khác chủ không thấy dữ liệu. | PASS |
| UAT08b | Màn hình hẹp | Thành viên kiểm tra trên Chrome, xác nhận giao diện hoạt động; ảnh đơn, QR và lịch sử cho thấy bố cục thích ứng, bảng cuộn ngang riêng. | PASS |
| UAT09 | PostgreSQL TC01–TC13 | pgAdmin/PostgreSQL 18: 13/13 PASS, ROLLBACK; còn 3 khách hàng, 5 đơn, 2 phương thức, 3 giao dịch; đơn #003 WAITING_PAYMENT. | PASS |
| UAT10 | QR mô phỏng, đối chiếu dữ liệu | SVG HTTP hợp lệ, vùng trắng 4 module, matrix khớp. payload đúng 180.000 VND, đơn #005, ref riêng. SUCCESS/PAID. Chưa quét lại bằng điện thoại trong phiên này. | PASS |

Đơn #005 có hai bản ghi thanh toán. Giao dịch #005 thất bại và giao dịch #006 thành công. OrderStatus trong phần database_rows của [kết quả](uat_http/results.json) là trạng thái đơn sau cùng. Ở thời điểm kết thúc UAT05, đơn vẫn chờ thanh toán.

[Đọc kết quả giải mã độc lập](uat_http/qr_decode.txt) · [Nhật ký HTTP](uat-http.txt). Mã QR chỉ dùng đối chiếu nội dung demo. Chưa nghiệm thu kết nối ngân hàng hoặc VNPAY Sandbox thực tế.

**Tổng: 12/12 kịch bản đạt.** 10 ca HTTP/SQLite và 2 ca bổ sung trên máy thành viên; không cộng 77 ca Python hoặc 13 ca SQL vào tổng này. [Minh chứng thực tế UAT08b và UAT09](uat_manual/README.md). Nhật ký HTTP gốc chỉ phản ánh phiên chạy tự động, vì vậy giữ nguyên hai dòng CHƯA CHẠY trong nhật ký đó.
