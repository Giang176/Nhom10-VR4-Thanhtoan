# Tái kiểm thử PostgreSQL cuối kỳ (UAT09)

Chưa thực thi trong môi trường nghiệm thu vì không có PostgreSQL/psql. Không giả lập kết quả PASS.

1. Mở pgAdmin 4 trên máy đã cài PostgreSQL. Kết nối server local; tạo database **mới, trống**, tên đề xuất `vr4_uat_cashier`. Không dùng database cũ hoặc dữ liệu thật.
2. Mở Query Tool của database mới, lần lượt mở nội dung và chạy các file sau. Kiểm tra Messages không có ERROR sau từng file:
   - `sql/01_schema.sql`
   - `sql/02_seed.sql`
   - `sql/03_functions.sql`
   - `sql/06_vnpay_extension.sql`
   - `sql/04_midterm_tests.sql`
3. Mở Messages sau file 04, đối chiếu đủ TC01 PASS đến TC13 PASS. Chụp ảnh hoặc lưu log thật; nếu có lỗi, dừng và gửi lỗi để xử lý.
4. Kiểm tra dữ liệu mẫu còn nguyên sau ROLLBACK: 3 Customer, 5 RentalOrder, 2 PaymentMethod, 3 Payment; đơn #003 vẫn WAITING_PAYMENT.
5. Không ghi mật khẩu PostgreSQL vào tài liệu hoặc Git.

UAT08b: mở bản demo localhost trong Chrome, F12 → Toggle device toolbar → viewport 390×844. Kiểm tra trang đơn, chi tiết thanh toán, QR, lịch sử; chỉ vùng bảng được cuộn ngang, không tràn toàn trang. Chụp minh chứng thực tế. Không đánh dấu PASS nếu chưa thử.
