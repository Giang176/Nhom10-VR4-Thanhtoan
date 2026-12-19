# Kế hoạch kiểm thử và kết quả

## 1. Cách tái lập

Từ thư mục chứa app và tests, chạy trên Python 3.10 trở lên. Các ca kiểm thử dùng cơ sở dữ liệu tạm riêng.

```powershell
python -m unittest discover -v
python scripts/acceptance_http.py --output data/uat-check
```

[Nhật ký Python](test-results.txt) có 77 ca đạt. [Biên bản nghiệm thu](evidence/UAT.md) ghi đủ 12/12 kịch bản đạt, gồm 10 HTTP/SQLite, UAT08b kiểm tra thủ công và UAT09 PostgreSQL (13/13 ca SQL). Không cộng hai bộ vì có tình huống trùng nhau. Trên Linux đã cài Pillow và libzbar, có thể chạy `python scripts/verify_qr_libzbar.py --input data/uat-check` để giải mã độc lập.

## 2. Phạm vi kiểm thử

| Bộ kiểm thử trong tests/ | Số ca đạt | Nội dung |
|---|---:|---|
| test_domain.py | 12 | Quyền, điều kiện tạo và xác nhận |
| test_service.py và test_midterm_constraints.py | 29 | Ràng buộc, thử lại, đồng thời, thay đổi tổng đơn |
| test_http.py | 3 | Xử lý yêu cầu và phạm vi truy cập |
| test_vnpay.py và test_vnpay_http.py | 21 | Tách chế độ, IPN giả lập ngoại tuyến cho Sandbox, chặn khách tự xác nhận |
| test_cash_acceptance.py | 6 | Thu tiền mặt, lịch sử, phân quyền và CSRF |
| test_demo_qr.py | 6 | Nội dung, ảnh QR và quyền truy cập |
| **Tổng** | **77** | **Đạt** |

## 3. Kế thừa 13 test giữa kỳ

| ID | Trường hợp | Python tương ứng (SQLite) |
|---|---|---|
| TC01 | FullName NULL | test_tc01_null_customer_name |
| TC02 | TotalAmount=0 | test_tc02_zero_total_amount |
| TC03 | OrderStatus sai | test_tc03_invalid_order_status |
| TC04 | Phương thức ngoài phạm vi | test_tc04_invalid_method_name |
| TC05 | Payment.Amount âm | test_tc05_negative_payment |
| TC06 | FK Customer không tồn tại | test_tc06_unknown_customer_fk |
| TC07 | TransactionCode trùng | test_tc07_duplicate_code |
| TC08 | Status giao dịch sai | test_tc08_invalid_payment_status |
| TC09 | Đơn PAID thanh toán lại | test_f03_paid_cancelled_pending_rejected |
| TC10 | Đơn CANCELLED thanh toán | test_f03_paid_cancelled_pending_rejected |
| TC11 | Đơn đã có PENDING | test_f03_paid_cancelled_pending_rejected |
| TC12 | Retry sau FAILED | test_f03_retry_after_failure |
| TC13 | SUCCESS + PAID | test_f04_confirm_success |

Bộ Python không phải lần thực thi PostgreSQL TC01–TC13. Kết quả SQL giữa kỳ đã được ghi trong báo cáo nguồn; phải tái chạy trên PostgreSQL phục vụ cuối kỳ, chưa đánh dấu PASS trước khi thực thi.


## 4. Tiêu chí nghiệp vụ và nghiệm thu

| Chức năng | Điều kiện kiểm tra | Kịch bản |
|---|---|---|
| F01 và F02 | Đúng chủ đơn, số tiền và phương thức | UAT01, UAT02, UAT07 |
| F03 | Không tạo hai giao dịch cùng hoạt động | UAT02, UAT03, B01 |
| F04 | Khách chỉ xem. Thu ngân xác nhận một lần với cả hai phương thức. Thất bại cho phép thử lại | UAT04, B01, UAT05, UAT06 |
| F05 | Lọc lịch sử theo đơn, giữ cả thất bại và thành công | UAT08a |
| QR | Đối chiếu số tiền, mã đơn và mã tham chiếu. Quét không làm thay đổi đơn | UAT10 |

Thu ngân có thể xác nhận giao dịch mô phỏng từ giữa kỳ chưa có QR. Hai yêu cầu xác nhận cạnh tranh chỉ được ghi một lần. Khi tổng tiền đã thay đổi, máy chủ từ chối ghi thành công. Phép thử IPN sử dụng cấu hình giả riêng của Sandbox, không cập nhật giao dịch mock.

## 5. Kiểm tra bổ sung

Dùng [hướng dẫn](UAT_POSTGRES.md) cho UAT08b và UAT09. Có thể chạy scripts/capture_demo.py khi đã cài Playwright và Chromium để thu ảnh giao diện. Kiểm tra riêng [VNPAY Sandbox](VNPAY_SETUP.md) khi có cấu hình thử nghiệm, HTTPS và IPN. Thu ngân không được xác nhận chuyển khoản trong Sandbox.

## Dữ liệu trình diễn mở rộng

SQLite mặc định dùng data/demo9.sqlite3 riêng. Giữ nguyên năm đơn và ba giao dịch giữa kỳ, thêm #006 của An, #007 của Bình, #008 và #009 của Cường. Từng khách có ba đơn. Đơn #003 có giao dịch thất bại nên được xếp riêng ở mục Cần thử lại. Các đơn #005, #006, #009 chưa tạo giao dịch. Bộ lọc không thay đổi trạng thái nghiệp vụ trong CSDL.

Chạy `python -m app.server --midterm` để đối chiếu năm đơn giữa kỳ. Chạy `python scripts/check_demo_orders.py` để kiểm tra ba phiên khách, bộ lọc và xác nhận tiền mặt của thu ngân. Xem [dữ liệu mẫu](../README.md).
