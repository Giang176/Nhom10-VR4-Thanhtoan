# Bàn giao tích hợp VietQR – Xayyatiew Phoutsana

Bản v0.2.1 hoàn thiện phần không QR. Không tự tích hợp QR trong bản này. Nên giữ nguyên phần tiền mặt và lịch sử giao dịch, chọn cơ chế mô phỏng/chuyển khoản phù hợp với yêu cầu của nhóm; demo localhost, không cần hosting, không phát sinh tiền thật.

| File | Vai trò |
|---|---|
| app/service.py | Tạo Payment dựa trên đơn, khóa, trạng thái, lịch sử; hiện tạo PaymentGateway cho chuyển khoản. |
| app/server.py | Route pay, detail, mock, IPN; xác thực, CSRF. CSP default-src 'none', nếu QR là ảnh nội bộ cần cấu hình cho đúng nguồn img-src (không nới CSP toàn bộ). |
| app/views.py | Chi tiết đơn chọn phương thức, chi tiết giao dịch, cổng mock; bản 0.2.1 thêm refresh trạng thái tiền mặt và nhóm thu ngân. |
| app/vnpay.py | Adapter VNPAY hiện có; không dùng chữ ký giả để tuyên bố đã nhận tiền ngân hàng. |
| sql/06_vnpay_extension.sql | Metadata PaymentGateway của cổng hiện có; nếu đổi schema, thêm migration rõ ràng, giữ nguyên 4 bảng giữa kỳ và lịch sử. |
| tests/ | 67 test hiện có, bổ sung test QR và chạy lại. |

## Tiêu chí hoàn thành QR

- QR gắn đúng PaymentID/TxnRef và số tiền lấy từ CSDL, nội dung có mã giao dịch. Không tin số tiền client.
- Đơn không hợp lệ, giao dịch đã thành công/đang xử lý, sai chủ phải bị từ chối; giữ tính năng retry sau FAILED.
- Không đánh dấu SUCCESS chỉ vì QR đã tạo hoặc quét. Nếu mô phỏng xác nhận, ghi rõ cơ chế và phân quyền. Nếu muốn đối soát thật phải có tín hiệu đã xác minh từ nhà cung cấp, không khẳng định hỗ trợ khi chưa thử.
- Dùng dữ liệu giả hoặc cấu hình được phép trên máy cá nhân nếu cần quét thử. Không công khai tài khoản thật, QR thật, API key hay secret; không xác nhận chuyển tiền thật trong demo.
- Bổ sung test liên quan, báo số PASS/FAIL thực tế, cập nhật Requirement & Design (bao gồm Word và sơ đồ phù hợp) cùng Release Notes.

## Đồng bộ main

Nếu Giang đã upload v0.2.1, Sana pull main trước khi sửa. Nếu Sana đã sửa trên nền v0.2.0, Giang không ghi đè nguyên thư mục: phối hợp ghép thay đổi, đặc biệt app/views.py. Không dùng git push --force. Chạy hết test sau khi hợp nhất và demo cả tiền mặt lẫn QR.
