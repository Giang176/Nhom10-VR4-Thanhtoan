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
| Xayyatiew Phoutsana | 3120224184 | Khảo sát QR, hỗ trợ tích hợp và cập nhật kho | Chờ chốt |

Phân công trên cần đối chiếu phần việc thực tế; nhóm chốt tỷ lệ tổng 100% trước nộp. Không suy ra đóng góp chỉ từ commit.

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

- **Kiểm thử tự động:** 73/73 Python test PASS qua SQLite/HTTP/mock; máy nhóm chạy ngày 18/12/2026, Terminal hiển thị `Ran 73 tests in 8.462s`, `OK`.
- **Nghiệm thu QR thủ công:** giao dịch #004, đơn thuê #003 Yamaha Grande, 200.000đ, mã tham chiếu trùng giữa màn hình QR và chi tiết; IPN mô phỏng 00, Payment SUCCESS, Order PAID, lịch sử lưu lần FAILED cũ. QR được giải mã độc lập bằng libzbar; người thao tác xác nhận quét được bằng điện thoại (chưa có ảnh quét trên điện thoại).
- **Giới hạn:** QR demo không phải VietQR; không phát sinh tiền thật. Chưa thực thi PostgreSQL TC01–TC13 cuối kỳ hoặc VNPAY Sandbox chính thức. Cần kiểm tra thủ công tiền mặt và các ca thất bại/hủy QR ở v0.2.2 nếu cần.

## 5. Phát hành trên GitHub

Kho nhóm: https://github.com/Giang176/Nhom10-VR4-Thanhtoan

Ngày 18/12/2026, đã push v0.2.2 lên nhánh `main`, giữ lịch sử trước đó (`6a32d30`).

| Commit | Nội dung |
|---|---|
| `f3daabf` | Tích hợp thanh toán QR mô phỏng |
| `c1954b2` | Cập nhật tài liệu và kiểm thử QR mô phỏng |

Ảnh kiểm thử và thao tác push đã được đưa vào báo cáo cuối kỳ. Tỷ lệ đóng góp và việc nộp biểu mẫu còn chờ nhóm xác nhận.
