# Demo xác nhận thanh toán với hai cửa sổ

Dừng máy chủ cũ. Giải nén vào thư mục riêng, chạy **RUN_DEMO.bat** trên Windows với Python 3.10 trở lên. Mở http://127.0.0.1:8000 ở một cửa sổ thường và một cửa sổ ẩn danh để tách phiên. Mật khẩu mẫu của cả hai là `demo123`. Chỉ dùng dữ liệu giả trên máy cá nhân.

## Chuyển khoản QR

1. Đăng nhập `binh` ở cửa sổ thường. Chọn đơn **#005** trị giá **180.000 đồng**, bấm **Thanh toán → Chuyển khoản → Tạo yêu cầu thanh toán → Hiển thị mã QR**. Để nguyên trang này.
2. Đăng nhập `thungan` ở cửa sổ ẩn danh. Bấm **Làm mới danh sách** nếu đã mở từ trước. Tại **Chuyển khoản chờ thu ngân**, mở **Chi tiết** của đơn #005. Đối chiếu số tiền, khách và mã tham chiếu. Nếu đơn mẫu #002 vẫn đang chờ, hãy chọn đúng đơn #005.
3. Chọn **Xác nhận thất bại**. Khách bấm **Làm mới trạng thái**, chọn **Kiểm tra và thanh toán lại** và tạo yêu cầu chuyển khoản mới. Mã tham chiếu lần sau phải khác lần đầu.
4. Thu ngân quay lại **Danh sách chờ xác nhận**, mở đúng giao dịch mới và chọn **Xác nhận thành công**. Khách bấm **Làm mới trạng thái** để thấy giao dịch thành công và đơn đã thanh toán. Mở **Lịch sử giao dịch** và lọc mã đơn `5` để xem cả hai lần.

Nếu chỉ cần trình diễn thành công, thu ngân có thể chọn thành công ngay lần đầu. Chỉ quét QR bằng ứng dụng đọc mã thông thường. Mã không chuyển tiền, không cần điện thoại để xác nhận và không làm thay đổi kết quả.

## Tiền mặt

Đăng nhập `an`, chọn đơn #003 trị giá 200.000 đồng, chọn Tiền mặt và tạo yêu cầu. Thu ngân mở nhóm **Tiền mặt chờ thu ngân**, kiểm tra số tiền rồi xác nhận. Khách làm mới giao dịch để xem kết quả.

Chỉ trình diễn với cơ sở dữ liệu mẫu. Giao dịch đã kết thúc không được xác nhận lần nữa. Nếu đã dùng các đơn mẫu, hãy dùng một bản giải nén riêng với dữ liệu mới và giữ nguyên thư mục cũ.

## Dữ liệu trình diễn mở rộng

SQLite mặc định dùng data/demo9.sqlite3 riêng. Giữ nguyên năm đơn và ba giao dịch giữa kỳ, thêm #006 của An, #007 của Bình, #008 và #009 của Cường. Từng khách có ba đơn. Đơn #003 có giao dịch thất bại nên được xếp riêng ở mục Cần thử lại. Các đơn #005, #006, #009 chưa tạo giao dịch. Bộ lọc không thay đổi trạng thái nghiệp vụ trong CSDL.

Chạy `python -m app.server --midterm` để đối chiếu năm đơn giữa kỳ. Chạy `python scripts/check_demo_orders.py` để kiểm tra ba phiên khách, bộ lọc và xác nhận tiền mặt của thu ngân. Xem [dữ liệu mẫu](../README.md).
