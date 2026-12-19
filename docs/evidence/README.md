# Minh chứng nghiệm thu

- [77 ca kiểm thử Python](../test-results.txt) đều đạt.
- [Bảng nghiệm thu](UAT.md) có 12/12 kịch bản đạt: 10 HTTP/SQLite và 2 mục bổ sung trên máy thành viên. [Ảnh minh chứng](uat_manual/README.md) ghi nhận giao diện màn hình hẹp và PostgreSQL 13/13.
- [Dữ liệu đã ghi](uat_http/results.json) và [nhật ký thực thi](uat-http.txt) cho thấy khách bị từ chối khi tự xác nhận. Chỉ thu ngân được quyết định kết quả trong chế độ mô phỏng.
- [Ảnh QR từ máy chủ](uat_http/qr_success.svg), [ảnh PNG](uat_http/qr_success.png) và [kết quả giải mã bằng libzbar](uat_http/qr_decode.txt) thuộc lần thử lại đơn #005.
- [Cách chạy lại](../Test_Plan.md). Ảnh màn hình hẹp và PostgreSQL được bổ sung từ phiên nghiệm thu thủ công; nhật ký tự động được giữ nguyên.

[Kiểm tra bổ sung bộ chín đơn](demo-orders.txt) dùng SQLite tạm, độc lập với các minh chứng năm đơn gốc.
