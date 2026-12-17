# Kết nối VNPAY Sandbox (PAY 2.1.0)

## A. Chế độ và yêu cầu

- mock: địa chỉ localhost, phản hồi được ký bằng khóa test do dự án tạo sẵn; không truy cập VNPAY hay nhập dữ liệu thẻ. Mock route chỉ bật trong mode mock; public IPN bị vô hiệu hóa.
- sandbox: redirect từ chi tiết thanh toán tới cổng chính thức; dùng TmnCode/HashSecret riêng, HTTPS công khai và IPN được cấu hình tại merchant. Không được bật mock khi đã công khai server, không dùng production keys. Chế độ này dùng cookie Secure và yêu cầu mật khẩu demo riêng.

Cổng: https://sandbox.vnpayment.vn/paymentv2/vpcpay.html  
Tài liệu kỹ thuật: https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html  
FAQ: https://sandbox.vnpayment.vn/apis/docs/faqs/  
Bảng mã lỗi: https://sandbox.vnpayment.vn/apis/docs/bang-ma-loi/  
Đăng ký developer: https://sandbox.vnpayment.vn/devreg/

## B. Biến môi trường (nhập trên máy nhóm, không gửi qua chat, không ghi vào GitHub)

| Biến | Nội dung |
|---|---|
| VR4_VNPAY_MODE | sandbox |
| VR4_VNPAY_TMN_CODE | Mã merchant Sandbox 8 ký tự |
| VR4_VNPAY_HASH_SECRET | Secret đúng với TmnCode |
| VR4_PUBLIC_BASE_URL | HTTPS công khai, ví dụ https://demo.example.invalid (chỉ minh họa, phải thay bằng URL thực) |
| VR4_DEMO_PASSWORD | Mật khẩu riêng cho tài khoản mẫu, ít nhất 12 ký tự |
| VR4_DATABASE_URL | Tùy chọn, PostgreSQL đã chạy 06 migration; không dùng chung DB mock |
| VR4_SQLITE_PATH | Tùy chọn, mặc định tách riêng data/sandbox.sqlite3 |

Dùng RUN_SANDBOX.ps1 để nhập ẩn các giá trị nhạy cảm. Nếu muốn chạy thủ công trong PowerShell, có thể nhập secret bằng Read-Host -AsSecureString và ánh xạ tạm trong tiến trình. Không ghi secret dưới dạng literal vào lịch sử lệnh hay ảnh chụp. Dừng server và đóng cửa sổ cấu hình sau khi kiểm thử.

## C. HTTPS và hai callback

Ứng dụng bind 127.0.0.1:8000, không trực tiếp mở cổng Internet. Cần reverse proxy có SSL trong hosting hoặc tunnel HTTPS đến ứng dụng. Dùng địa chỉ ổn định được merchant chấp nhận, bảo vệ quyền truy cập, không dùng URL tùy ý không kiểm chứng. Luồng thực tế cần xác nhận cấu hình merchant/hỗ trợ IPN theo môi trường Sandbox.

- Return URL: BASE/vnpay/return – ứng dụng ký và truyền trong URL thanh toán. Trình duyệt khách quay về; chỉ đọc, không cập nhật tiền/đơn.
- IPN URL: BASE/vnpay/ipn – merchant phải đăng ký URL này với VNPAY. Server VNPAY truy cập GET; không yêu cầu session. Chỉ kiểm tra chữ ký/merchant/reference/amount/trạng thái và trả JSON.

Với tunnel/reverse proxy, client IP mặc định là địa chỉ kết nối mà Python thấy (có thể là 127.0.0.1); không tin tùy tiện X-Forwarded-For. Nếu Sandbox yêu cầu IP khách thật, cần bổ sung cấu hình proxy tin cậy rồi kiểm chứng.

Mở URL public trong trình duyệt, đăng nhập tài khoản mẫu bằng mật khẩu riêng. Kiểm tra URL IPN truy cập từ ngoài mà không cần login; GET không có tham số chỉ nhận JSON lỗi, không được thay đổi dữ liệu.

## D. Cách tạo yêu cầu và cập nhật

1. Tạo PENDING với amount từ RentalOrder, lưu PaymentGateway cùng transaction; TxnRef UUID 32 ký tự duy nhất, mode/merchant, thời gian GMT+7, hết hạn 15 phút.
2. Tạo URL PAY 2.1.0, vnp_Amount = Amount × 100, VND, VNBANK (ngân hàng nội địa), HMAC-SHA512 trên tham số vnp_ sắp xếp và URL encoding. Người dùng bấm liên kết rời ứng dụng; không gửi form trực tiếp tới cổng. Không gửi HashSecret.
3. IPN nhận dữ liệu có chữ ký. Xác nhận mã merchant, TxnRef, số tiền, trạng thái và TransactionNo; chống tham số trùng, replay, khóa giao dịch trước cập nhật.
4. ResponseCode=00 AND TransactionStatus=00 và TransactionNo khác 0: SUCCESS + PAID; khi trạng thái lỗi cuối (02) và ResponseCode khác 00: FAILED. Trạng thái không hoàn tất/đảo/gian lận/không rõ giữ PENDING, không cho thử lại. Nếu mã hủy/hết hạn được VNPAY gửi kèm trạng thái lỗi cuối, đánh dấu FAILED.
5. Return URL không thay đổi trạng thái, kể cả chữ ký hợp lệ. Không phát sinh tiền thật.

| RspCode phản hồi IPN | Áp dụng |
|---|---|
| 00 | đã ghi kết quả SUCCESS hoặc FAILED |
| 01 | không tìm thấy giao dịch tương ứng mode/merchant |
| 02 | đã xác nhận trước đó, không ghi lại |
| 04 | số tiền sai |
| 97 | chữ ký/merchant sai |
| 99 | dữ liệu không hợp lệ, chưa xác định kết quả hoặc lỗi DB |

## E. Nghiệm thu Sandbox thực tế

- Sử dụng thẻ/tài khoản thử nghiệm được VNPAY cấp, không nhập thông tin thật.
- Khách tạo yêu cầu cho đơn #003 hoặc #005. Chụp trạng thái PENDING.
- Chọn ngân hàng thử nghiệm, thanh toán, quay lại website. Kiểm tra IPN ghi ResponseCode, TransactionStatus, TransactionNo, Payment SUCCESS và Order PAID.
- Thử hủy/thất bại; nếu nhận IPN lỗi cuối thì FAILED, đơn WAITING_PAYMENT, có thể retry. Không retry khi chưa có IPN xác định.
- Thử mở lại trạng thái, rà soát không tạo thành công mới cho cùng đơn; xem lịch sử.
- Kiểm chứng trên PostgreSQL, thu ảnh Queries và kết quả SQL giữa kỳ. Không công bố secret hoặc dữ liệu thử nghiệm nhạy cảm.

## F. Giới hạn có chủ đích

Chưa kết nối merchant/tunnel thật ở môi trường phát triển; các test sandbox dùng chữ ký với khóa giả. Nếu IPN không đến hoặc trạng thái chưa rõ, không tự hết hạn Payment để tránh cho phép lần khác trong khi cổng có thể đã thành công. Cần kiểm tra cấu hình IPN, đối soát qua portal Sandbox và khắc phục trước nghiệm thu. Chưa triển khai querydr tự động, hoàn tiền, reconciliation, production security hoặc kiểm toán hệ thống thanh toán thực. Không dùng phần mềm để thu tiền thật.
