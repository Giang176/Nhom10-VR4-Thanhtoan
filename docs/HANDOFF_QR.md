# Bàn giao phần QR

Đã tích hợp tạo mã trong app/demo_qr.py. Giữ giấy phép trong app/vendor/. Khi chỉnh giao diện, giữ mã tham chiếu đồng nhất giữa màn hình khách và thu ngân. Chỉ khách sở hữu giao dịch đang chờ mới xem được ảnh QR. Thu ngân đối chiếu bằng thông tin trên trang chi tiết.

Đối chiếu US04, AC02 và AC04 với [thiết kế](Requirement_Design.md). Chạy [kiểm thử](Test_Plan.md), sau đó trình diễn theo [hai vai](QUICK_DEMO.md). Không gửi thông tin tài khoản thật hoặc chọn kết quả trên màn hình khách.
