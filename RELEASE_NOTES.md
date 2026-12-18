# Release Notes – Nhóm 10

**v0.2.2 – 18/12/2026 – QR mô phỏng cục bộ**
Project 2: Vehicle Rental – Module 4: Thanh toán; GV Vũ Thị Trà.

## 1. Thành viên và phân công

| Họ tên | MSSV | Nhiệm vụ theo phân công | % đóng góp thực tế |
|---|---|---|---|
| Ngô Hương Giang | 3120224040 | Nhóm trưởng; kiến trúc, CSDL, tích hợp, GitHub | Chờ chốt |
| Nguyễn Sơn Chu | 3120224020 | Nghiệp vụ thanh toán và xác nhận tiền mặt | Chờ chốt |
| Lê Văn Mạnh | 3120224094 | Giao diện và tra cứu lịch sử | Chờ chốt |
| Nguyễn Thanh Trúc | 3120224160 | Tài liệu thiết kế và kiểm thử | Chờ chốt |
| Xayyatiew Phoutsana | 3120224184 | Khảo sát phương án QR; xác nhận công việc đã thực hiện | Chờ chốt |

Phân công là dự kiến; nhóm xác nhận ai thực hiện gì và tỷ lệ thực tế tổng 100% trước nộp. Không suy ra đóng góp chỉ từ commit.

## 2. Thay đổi phiên bản

- Giữ nguyên tiền mặt, thu ngân, lịch sử, phân quyền và schema của v0.2.1.
- Thêm QR demo động chứa đơn vị nhận mẫu, mã đơn, amount, nội dung và TxnRef. Không chứa tài khoản ngân hàng thật, không có khả năng chuyển tiền.
- Màn hình QR mô phỏng cho kết quả SUCCESS, FAILED hoặc hủy, xử lý callback ký thử nghiệm.
- Tích hợp SVG cùng origin và kiểm tra quyền, trạng thái, mode mock, CSRF; không xác nhận chỉ vì quét QR.
- Thêm 6 test QR, tổng 73/73 PASS. Giải mã độc lập thành công QR do endpoint HTTP trả về.

## 3. Hướng dẫn chạy (Windows, Python 3.10+)

Mở thư mục chứa app/ và README.md trong VS Code; Terminal PowerShell:

```powershell
$env:VR4_VNPAY_MODE = "mock"
python -m app.server
```
Mở http://127.0.0.1:8000. Tài khoản mẫu an, binh, cuong, thungan; mật khẩu demo123. Dữ liệu SQLite tự tạo. Không cần pip hoặc hosting. Chạy test bằng terminal riêng: `python -m unittest discover -v`.

- an → đơn #003 → tiền mặt → thu ngân xác nhận.
- binh → đơn #005 → chuyển khoản → Hiển thị mã QR → xem thông tin → chọn kết quả mô phỏng. Retry sau FAILED; xem lịch sử.
- Xem README.md, docs/QUICK_DEMO.md và docs/QR_DEMO.md.

## 4. Kết quả và giới hạn

73/73 Python test qua SQLite/HTTP/mock; QR được giải mã bằng libzbar, khớp dữ liệu. Không thử giao dịch tiền thật; chưa kiểm thử trình duyệt/điện thoại v0.2.2 trên máy nhóm, PostgreSQL TC01–TC13, VNPAY Sandbox thực. QR demo không phải VietQR.
Kho nhóm https://github.com/Giang176/Nhom10-VR4-Thanhtoan, bản trước QR đã push main (6a32d30). Bản này chờ kiểm thử trên máy nhóm và push, chốt đóng góp, cập nhật minh chứng, nộp biểu mẫu trước báo cáo 24 giờ.
