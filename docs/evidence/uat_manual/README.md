# Minh chứng bổ sung nghiệm thu trên máy thành viên

UAT08b: PASS theo xác nhận trực tiếp của thành viên, kiểm tra giao diện Chrome màn hình hẹp. Các ảnh không hiển thị thanh thông số viewport nên không khẳng định kích thước pixel thực tế từ ảnh.

- [Danh sách đơn](mobile_orders.png), [đơn đã thanh toán](mobile_paid.png), [QR](mobile_qr.png), [lịch sử giao dịch](mobile_history.png). Bảng lịch sử có thanh cuộn ngang riêng.

UAT09: PASS trên PostgreSQL 18, pgAdmin, database `vr4_uat_cashier`.

- [01_schema](postgres_schema.png), [02_seed](postgres_seed.png), [03_functions](postgres_functions.png), [06_vnpay_extension](postgres_extension.png): COMMIT và Query returned successfully.
- [04_midterm_tests](postgres_tests.png): TC01–TC13 PASS; ROLLBACK; Query returned successfully in 64 msec.
- [Số lượng sau ROLLBACK](postgres_counts.png): Customer 3, RentalOrder 5, PaymentMethod 2, Payment 3.
- [Trạng thái đơn](postgres_orders.png): #001 PAID; #002, #003, #005 WAITING_PAYMENT; #004 CANCELLED.

Các ảnh do thành viên cung cấp. Đây là lần tái kiểm thử SQL độc lập với web SQLite 9 đơn. Không đánh đồng với nghiệm thu qua VNPAY Sandbox hoặc chuyển tiền thật.
