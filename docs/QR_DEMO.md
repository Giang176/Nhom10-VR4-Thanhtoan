# Chuyển khoản QR mô phỏng

Ứng dụng tạo một giao dịch PENDING và một mã tham chiếu cho mỗi lần chuyển khoản mới. Khách mở QR để soát mã đơn, số tiền, đơn vị nhận mô phỏng, nội dung và mã tham chiếu. Mã không chứa tài khoản ngân hàng, liên kết trả tiền, mật khẩu hay phiên đăng nhập.

1. Chủ giao dịch mở `GET /vnpay/mock/{id}`. Ảnh SVG chỉ hiển thị cho chính khách đó khi đang chờ trong chế độ mock. Gửi biểu mẫu chọn kết quả cũ sẽ nhận HTTP 403.
2. Thu ngân mở `/cashier` và chọn chi tiết. Sau khi đối chiếu, thu ngân gửi SUCCESS hoặc FAILED tới `POST /payments/{id}/confirm` kèm mã CSRF. Máy chủ kiểm tra vai trò, loại giao dịch, trạng thái và tổng tiền trước khi ghi nhận thành công.
3. Chỉ SUCCESS chuyển đơn sang PAID. Sau FAILED, khách có thể tạo lần thanh toán mới với mã tham chiếu riêng. Xác nhận trùng trả 409.

Dữ liệu mẫu cũ của đơn #002 chưa có mã QR. Thu ngân đối chiếu mã giao dịch và số tiền để xử lý. Chế độ Sandbox chỉ cập nhật chuyển khoản qua IPN hợp lệ.

[Hướng dẫn trình diễn](QUICK_DEMO.md) · [Mẫu QR](evidence/qr_sample.png) · [Kết quả giải mã](evidence/qr-decode.txt).
