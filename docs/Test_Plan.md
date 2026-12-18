# Unit Test và kế hoạch nghiệm thu

Nhóm 10 – Module 4 – Thanh toán, v0.2.2.

## 1. Phân loại kiểm thử

- **Unit test**: `tests/test_domain.py`, 12 test độc lập database.
- **Integration test**: `tests/test_service.py`, 18 test dịch vụ + CSDL SQLite; `tests/test_midterm_constraints.py`, 8 test ràng buộc tương ứng TC01–TC08.
- **HTTP end-to-end**: `tests/test_http.py`, 3 test gồm xác thực, phân quyền, CSRF và luồng khách hàng ↔ thu ngân.
- **PostgreSQL SQL test**: `sql/04_midterm_tests.sql`, 13 ca kế thừa giữa kỳ; yêu cầu chạy lại riêng trên CSDL mới có dữ liệu mẫu chưa thay đổi.

Chạy `python -m unittest discover -v`. Mỗi integration test tạo file DB tạm rồi xóa khi xong; test HTTP mở server cổng tạm trên localhost. Log gốc: test-results.txt.

- **VNPAY tests bổ sung**: tests/test_vnpay.py (18 test unit/integration) và tests/test_vnpay_http.py (2 test HTTP). Dùng merchant giả, ký callback offline, không gọi mạng. Tổng bộ Python v0.2.0: 61 test.
- **Kết quả bản 0.2.2**: 73/73 PASS, gồm 67 test v0.2.1 và 6 test QR bổ sung, xem log test-results.txt ngày 18/12/2026. Máy nhóm chạy lại 73/73 PASS trong 8,462 giây (18/12/2026), có ảnh Terminal trong báo cáo. Không phải kết quả chạy PostgreSQL hoặc Sandbox thật.

## 2. Đối chiếu yêu cầu với test đã tự động hóa

| Phạm vi | Test đại diện | Kỳ vọng |
|---|---|---|
| F01, BR01 | test_f01_order_and_latest; test_f01_no_transaction; test_f01_access_other_customer | Đúng số tiền/xe/trạng thái, không thấy đơn của người khác, xử lý chưa có giao dịch |
| F02, BR03 | test_f02_active_methods; test_missing_or_inactive_method | Chỉ phương thức đang bật; từ chối mã không tồn tại hoặc bị tắt |
| F03, BR02/04/05 | test_f03_create_pending_full_amount; test_f03_paid_cancelled_pending_rejected; test_f03_wrong_owner_denied | Tạo PENDING với Amount đúng tổng tiền; từ chối sai chủ/đơn không hợp lệ |
| F03, BR05 | test_f03_concurrent_double_submit; test_db_partial_unique | Hai yêu cầu cùng đơn chỉ một được tạo |
| F03/F04, BR07 | test_f03_retry_after_failure; test_f04_failure_retry_and_preserve | Dòng FAILED giữ nguyên; retry tạo giao dịch mới |
| F04, BR06/07 | test_f04_confirm_success; test_f04_customer_cannot_confirm_or_read_others; test_terminal_payment | SUCCESS cùng PAID, chỉ thu ngân mới xác nhận, không xác nhận lại |
| F04, NFR02 | test_f04_transaction_rolls_back; test_db_processed_at_constraint | Khi cập nhật đơn lỗi, Payment vẫn PENDING; timestamp theo trạng thái |
| F05, NFR01/03 | test_f05_scope_filters_and_order; test_f05_equal_timestamp_tiebreaker | Lọc đúng chủ/đơn/trạng thái, đúng thứ tự, nếu trùng ngày dùng ID, danh sách rỗng |
| Web, NFR01/02 | test_login_and_unauthorized; test_role_and_csrf; test_end_to_end | Đăng nhập đúng, quyền/CSRF, từ chối form thiếu phương thức; không tin số tiền và CustomerID từ form, hoàn chỉnh PENDING → SUCCESS/PAID |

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

## 4. Thực nghiệm trên máy nhóm (nghiệm thu một phần v0.2.2)

| ID | Hành động | Kết quả mong đợi | Kết quả thực tế |
|---|---|---|---|
| UAT01 | Đăng nhập an, xem đơn 1/3, mở lịch sử | Hiển thị đúng chủ, số tiền, SUCCESS/FAILED | Chờ chạy |
| UAT02 | Tạo thanh toán tiền mặt cho đơn 3 | PENDING, 200.000 VND; đơn WAITING_PAYMENT | Chờ chạy |
| UAT03 | Hai tab cùng tạo yêu cầu cho một đơn | Chỉ một giao dịch PENDING được tạo | Chờ chạy |
| UAT04 | Thu ngân xác nhận thành công | SUCCESS, ProcessedAt có giá trị, đơn PAID | Chờ chạy |
| UAT05 | Bình tạo chuyển khoản cho đơn 5; cổng mock trả FAILED hoặc Sandbox gửi IPN lỗi cuối | FAILED, đơn WAITING_PAYMENT | Chờ chạy |
| UAT06 | Retry đơn 5 rồi nhận IPN thành công | Giao dịch mới SUCCESS, lưu FAILED cũ | Chờ chạy |
| UAT07 | Cường xem đơn hủy, hoặc An truy cập đơn của Bình | Từ chối thanh toán hoặc trang 404 | Chờ chạy |
| UAT08 | Tra cứu lọc, màn hình hẹp, tải lại sau thanh toán | Đúng dữ liệu, không tràn bố cục ngoài vùng bảng | Chờ chạy |
| UAT09 | PostgreSQL TC01–TC13 | Mỗi TC PASS, rollback mẫu | Chờ chạy |
| UAT10 | An tạo chuyển khoản QR đơn #003, quét QR, chọn thành công, xem chi tiết và lịch sử | QR đúng số tiền/ref; SUCCESS, PAID, giữ FAILED cũ | PASS thủ công ngày 18/12/2026, ảnh giao diện trong báo cáo; quét điện thoại do người thao tác xác nhận, chưa có ảnh điện thoại |

## 5. Minh chứng cần thu

Ảnh/video thực hiện trên trình duyệt: đăng nhập hai vai trò, F01–F05, trước khi xác nhận PENDING, kết quả SUCCESS + PAID, thất bại + retry, lịch sử lọc. Chụp Terminal chạy Python tests, Messages pgAdmin TC01–TC13, truy vấn hai bảng Payment/RentalOrder để đối chiếu. Không tạo kết quả giả và không ghi mật khẩu CSDL thật vào minh chứng.


## 6. Kiểm thử bổ sung VNPAY

| ID | Kiểm thử | Kết quả mong đợi | Kết quả tự động |
|---|---|---|---|
| VN01 | Amount x100, chuẩn hóa, vector HMAC đối chiếu OpenSSL | Đúng đơn vị và chữ ký | PASS |
| VN02 | Link PAY 2.1.0, VNBANK, VND, TxnRef, GMT+7/15 phút, HTTPS Return URL | URL Sandbox đúng cấu trúc, chữ ký hợp lệ | PASS |
| VN03 | Thiếu config, URL không HTTPS, query trùng | Từ chối | PASS |
| VN04 | IPN ký hợp lệ, đúng merchant/ref/amount | SUCCESS + PAID, metadata | PASS |
| VN05 | Thay giá trị sau ký, sai merchant, sai ref, sai amount | 97/01/04, không đổi DB | PASS |
| VN06 | Callback lặp và song song | Một lần 00, lần sau 02 | PASS |
| VN07 | Return URL có chữ ký trước IPN, truy cập sai chủ | Không thay đổi trạng thái, 404 khi sai chủ | PASS |
| VN08 | FAILED/hủy rồi retry | WAITING_PAYMENT, ref mới và lịch sử cũ | PASS |
| VN09 | PENDING online + chọn tiền mặt, thu ngân xác nhận online | Từ chối | PASS |
| VN10 | Trùng GatewayTransactionNo, callback mock gửi cho sandbox | Từ chối | PASS |
| VN11 | Lỗi cập nhật metadata trong cùng transaction | rollback cả Payment/Order | PASS |
| VN12 | Trạng thái gateway chưa rõ | PENDING, không retry | PASS |
| VN13 | Migration giữ dữ liệu, giao dịch chuyển khoản cũ không SUCCESS thủ công | Giữ dữ liệu, chỉ đóng FAILED cũ | PASS |
| VN14 | HTTP mock thất bại, retry thành công | Giao diện Return và chi tiết đúng trạng thái | PASS |
| VN15 | HTTP sandbox config giả, link ký, IPN không cookie, Secure/Lax, mock bị tắt | Return đọc, IPN cập nhật 00, replay 02 | PASS |

Các dòng VN là nhóm tiêu chí được bao phủ bởi 20 test bổ sung (không phải số test method). PASS chỉ áp dụng kiểm thử Python offline.

## 7. Nghiệm thu Sandbox thật (chưa thực nghiệm)

| ID | Thao tác | Điều kiện nghiệm thu | Kết quả |
|---|---|---|---|
| SB01 | Merchant cấu hình IPN HTTPS; khách mở link VNPAY Sandbox | Tới cổng chính thức, đúng amount và ref | Chờ |
| SB02 | Thanh toán nội địa bằng dữ liệu VNPAY test | IPN hợp lệ, Payment SUCCESS và Order PAID | Chờ |
| SB03 | Hủy/thất bại | IPN lỗi cuối => FAILED; chưa xác định => PENDING | Chờ |
| SB04 | Return trước IPN, refresh; gửi lại callback | Không tự thay đổi; không thành công trùng | Chờ |
| SB05 | PostgreSQL và đối chiếu PaymentGateway | DB đúng, metadata khớp, chạy lại test gốc | Chờ |

Không dùng kết quả test offline làm minh chứng đã thanh toán với VNPAY thật. Chụp ảnh/videoclip thực tế sau khi chạy trên máy nhóm, che thông tin cấu hình nhạy cảm.


## 8. Kiểm thử nghiệm thu HTTP bổ sung (v0.2.1)

File `tests/test_cash_acceptance.py` dùng server HTTP cổng ngẫu nhiên và DB mới riêng cho mỗi test. Đây là kiểm thử tự động mức tích hợp, không phải thao tác trình duyệt thủ công.

| Mã | Ca kiểm thử | Kỳ vọng và kết quả đã xác minh |
|---|---|---|
| AT01 | test_uat_cash_success_and_refresh | Số tiền 200.000; PENDING; refresh sau xác nhận thấy SUCCESS/PAID; xác nhận trùng bị từ chối — PASS |
| AT02 | test_uat_cash_failed_retry | FAILED giữ WAITING_PAYMENT; tạo giao dịch khác; lọc lịch sử chỉ thấy FAILED — PASS |
| AT03 | test_uat_disabled_order_reasons | Đơn đã trả, đã hủy, đang PENDING có lý do cụ thể; POST sai trạng thái → 409 — PASS |
| AT04 | test_uat_cashier_queue_and_permission | Thu ngân phân nhóm tiền mặt/online/cũ; khách không truy cập hoặc tự xác nhận — PASS |
| AT05 | test_uat_history_scope_and_empty | Lọc đúng chủ, không lộ dữ liệu, lọc sai → 400, giao dịch khác chủ → 404 — PASS |
| AT06 | test_uat_cash_csrf_invalid | CSRF sai → 403, trạng thái vẫn PENDING — PASS |

**Tổng số test bản trước QR v0.2.1:** 67/67 PASS. Không sửa kết quả thủ công. Mã test và log đầy đủ là minh chứng kỹ thuật. Không chạy PostgreSQL do môi trường này không có PostgreSQL server. Lần kiểm thử phát triển trước QR không có Chromium tương thích. Ngày 18/12/2026, nhóm thực hiện luồng QR thủ công trên máy nhóm (UAT10). Script `scripts/capture_demo.py` là công cụ tùy chọn để thu ảnh thật bằng Playwright/Chromium, chưa nghiệm thu thành công ở môi trường này. Không dùng ảnh cũ như minh chứng phiên bản mới.

## 9. Kiểm thử QR mô phỏng v0.2.2

| Mã | Ca kiểm thử | Kết quả |
|---|---|---|
| QR01 | Payload ghi rõ demo, đúng đơn vị nhận, mã đơn, amount, nội dung, ref; không có URL/tài khoản ngân hàng | PASS |
| QR02 | Hai lần thanh toán có mã tham chiếu khác thì QR khác | PASS |
| QR03 | SVG khớp ma trận mã và có quiet zone 4 module | PASS |
| QR04 | Từ chối tạo payload với mode sandbox | PASS |
| QR05 | Route HTTP chỉ trả SVG cho chủ đơn PENDING mock; từ chối khách khác, thu ngân, chưa đăng nhập và giao dịch kết thúc | PASS |
| QR06 | Route QR bị vô hiệu ở Sandbox | PASS |

Tổng: 73/73 PASS. Đã giải mã độc lập QR từ SVG thật của route HTTP, khớp payload (docs/evidence/qr-decode.txt). Không phát sinh tiền thật. QR được giải mã độc lập từ ảnh trình duyệt máy nhóm; người thao tác xác nhận quét được bằng điện thoại (chưa có ảnh điện thoại). Không sử dụng app ngân hàng. UAT10 thành công; các ca thủ công khác và PostgreSQL/Sandbox thực chưa nghiệm thu đầy đủ. Giấy phép encoder kèm app/vendor/.
