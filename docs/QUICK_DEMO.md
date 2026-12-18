# Kịch bản kiểm tra và báo cáo nhanh – QR mô phỏng

Bản v0.2.2. Dùng SQLite/dữ liệu mẫu và localhost, không chuyển tiền thật. Không chụp số tài khoản/khóa bí mật.

## 1. Chuẩn bị

Dừng server cũ bằng Ctrl+C, mở thư mục mới chứa app/ trong VS Code.
Nếu demo đã được chạy nhiều lần, chạy trên một CSDL mẫu mới (không đụng dữ liệu cũ):

```powershell
$env:VR4_VNPAY_MODE = "mock"
$env:VR4_SQLITE_PATH = "data/demo_bao_cao.sqlite3"
python -m app.server
```

Nếu file demo_bao_cao.sqlite3 tồn tại thì dùng tên mới. Mở http://127.0.0.1:8000. Mật khẩu demo123 cho các tài khoản mẫu. Không mở public website từ môi trường mock.

## 2. Tiền mặt (An, #003, 200.000 đ)

1. Đăng nhập an → Đơn thuê của tôi → Yamaha Grande #003. Chụp danh sách và chi tiết.
2. Chọn Tiền mặt → Tạo yêu cầu thanh toán. Phải thấy PENDING, đơn vẫn chờ thanh toán.
3. Mở cửa sổ ẩn danh, đăng nhập thungan → Tiền mặt chờ thu ngân → giao dịch vừa tạo → Xác nhận thành công.
4. Quay lại cửa sổ khách hàng, bấm Làm mới trạng thái: SUCCESS (thành công) và đơn PAID (đã thanh toán).
5. Mở lại #003, không được tạo yêu cầu thứ hai.
6. Lịch sử của An lọc #003; xem giao dịch cũ FAILED và mới SUCCESS.

## 3. Chuyển khoản (Bình, #005, 180.000 đ)

Bản mới hiển thị QR mô phỏng; chỉ đọc bằng camera/ứng dụng quét QR thông thường, không có tài khoản nhận thật.

1. Đăng nhập binh trong cửa sổ khách hàng → #005 Yamaha Janus, chọn Chuyển khoản, tạo yêu cầu.
2. Hiển thị mã QR → kiểm tra người nhận demo, 180.000đ, nội dung và ref. Quét bằng camera nếu có, chụp ảnh. Chọn Mô phỏng thất bại. Sau khi trở về, trạng thái FAILED, đơn chưa PAID.
3. Quay lại #005, chọn Chuyển khoản, tạo giao dịch mới → Hiển thị mã QR → Mô phỏng thanh toán thành công.
4. Truy cập lịch sử, lọc #005; phải thấy cả FAILED và SUCCESS. Không thực hiện giao dịch ngân hàng thật.
5. #002 là dữ liệu PENDING mô phỏng kế thừa từ giữa kỳ; nếu cần, thu ngân có thể kết thúc FAILED theo yêu cầu, không thể đánh dấu SUCCESS thủ công.

## 4. Ngoại lệ, phân quyền

- An không được xem đơn #005 của Bình hoặc giao dịch #002 (404).
- Cường có #004 đã hủy, không được thanh toán.
- Khách không thể vào /cashier; không thể tự xác nhận tiền.
- Nếu có PENDING, không thể chọn phương thức khác để tạo thêm giao dịch.
- Kiểm tra giao diện trên màn hình nhỏ và lọc lịch sử không có dữ liệu.

## 5. Test và minh chứng

Dừng server rồi dùng terminal thứ hai:

```powershell
python -m unittest discover -v
```

Kết quả bản này: 73 test PASS đã thực thi offline; chạy lại và chụp kết quả của chính máy nhóm. File docs/test-results.txt là log nguyên bản phát triển.

Tùy chọn thu ảnh tự động: cài playwright, cài Chromium bằng `python -m playwright install chromium`, chạy `python scripts/capture_demo.py`. Script dùng CSDL tạm riêng và không cần mở server trước; đầu ra docs/evidence. Chỉ sử dụng minh chứng nếu thực thi thành công; chưa chạy được ở môi trường phát triển vì thiếu binary Chromium.

## 6. Câu hỏi cô có thể hỏi

- Thanh toán thành công nghĩa là gì? Payment SUCCESS, Order PAID trong cùng transaction, không phải khi bấm tạo yêu cầu.
- Tại sao ngăn thanh toán trùng? Khóa đơn và unique index chỉ cho tối đa một PENDING/SUCCESS.
- Khi thất bại thì sao? Payment FAILED, đơn vẫn WAITING_PAYMENT, thử lại tạo dòng mới và giữ lịch sử cũ.
- Ai xác nhận? Thu ngân xác nhận tiền mặt; chuyển khoản bản này qua callback có chữ ký mock; QR chỉ hiển thị thông tin. Return URL chỉ đọc, không ghi kết quả.
- Unit Test kiểm tra gì? Quy tắc thuần, độc lập DB. Integration test kiểm tra DB và service; HTTP test kiểm tra phân quyền, CSRF và luồng yêu cầu. PostgreSQL test giữ script riêng, chưa thực thi ở v0.2.2.
