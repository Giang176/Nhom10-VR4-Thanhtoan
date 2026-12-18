# Thiết kế QR mô phỏng – v0.2.2

**Phạm vi:** chuyển khoản được mô phỏng ngay trên localhost. Không cần tài khoản ngân hàng, merchant, hosting, OTP, API key. Không hỗ trợ gửi tiền thực; không phải chuẩn VietQR/VNPAY QR và không yêu cầu app ngân hàng nhận dạng. Camera hoặc ứng dụng QR thông thường có thể đọc văn bản nhúng.

## Triển khai
- F03 tạo Payment PENDING và PaymentGateway. GET chi tiết có nút Hiển thị mã QR cho giao dịch chuyển khoản đủ điều kiện.
- GET /vnpay/mock/{id}: trang hiển thị người nhận Vehicle Rental (mô phỏng), số tiền đúng từ DB, mã đơn, nội dung VR4, mã tham chiếu và trạng thái.
- GET /vnpay/mock/{id}/qr.svg: trả mã SVG từ server. Yêu cầu session khách đúng chủ, mode mock, PENDING và link còn hiệu lực. Tiền mặt, người khác, giao dịch terminal hoặc Sandbox bị từ chối.
- app/demo_qr.py xây dựng payload và tạo SVG; thư viện encoder được kèm theo tại app/vendor/ và giữ giấy phép. CSP chỉ cho hình ảnh cùng origin.
- QR chỉ là thông tin, **quét mã không xác nhận thanh toán**. Khách nhấn mô phỏng thành công/thất bại/hủy; POST có CSRF và callback ký thử nghiệm được kiểm tra trước cập nhật. SUCCESS + PAID cùng transaction; FAILED giữ đơn chờ và cho retry. Không đổi schema.

## Kết quả
73/73 test auto PASS; 6 test QR bổ sung. QR từ route HTTP thực tế đã được giải mã độc lập bằng libzbar và khớp payload. Xem evidence/qr_sample.png và evidence/qr-decode.txt. Đây là minh chứng giải mã trên bộ dữ liệu mẫu, không phải ảnh hiển thị trình duyệt hoặc quét bằng điện thoại. Ngày 18/12/2026, nhóm chạy 73/73 test PASS trong 8,462 giây và thử QR trên trình duyệt: đơn #003, 200.000đ, giao dịch #004, IPN 00, SUCCESS/PAID, lịch sử giữ giao dịch FAILED cũ. QR từ ảnh thực tế được giải mã độc lập; người thao tác xác nhận quét được bằng điện thoại, chưa có ảnh điện thoại. Minh chứng nằm trong báo cáo cuối kỳ. Các ca thất bại/hủy vẫn cần kiểm tra thủ công nếu cần; đã có test tự động. Không thử app ngân hàng hoặc phát sinh tiền thật.
