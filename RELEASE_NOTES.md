# Release Notes – Nhóm 10

**v0.2.1 – bản hoàn thiện trước VietQR (17/12/2026)**  
Project 2: Vehicle Rental – Module 4: Thanh toán  
GV Vũ Thị Trà – Công nghệ phần mềm

## 1. Thành viên và thông tin đóng góp

Bảng xác định nhiệm vụ và tình trạng, không tự ghi nhận công việc chưa thực hiện. Sau khi tích hợp QR, nhóm xác nhận ai thực hiện gì và % đóng góp thực tế (tổng 100%) theo yêu cầu của cô.

| Họ tên | MSSV | Vai trò / nhiệm vụ | % thực tế |
|---|---|---|---|
| Ngô Hương Giang | 3120224040 | Nhóm trưởng; tổng hợp, rà soát nghiệp vụ, tài liệu, kiểm thử và quản lý GitHub | Chờ nhóm xác nhận |
| Nguyễn Sơn Chu | 3120224020 | Thành viên; phần đóng góp thực tế cần nhóm xác nhận | Chờ xác nhận |
| Lê Văn Mạnh | 3120224094 | Thành viên; phần đóng góp thực tế cần nhóm xác nhận | Chờ xác nhận |
| Nguyễn Thanh Trúc | 3120224160 | Thành viên; phần đóng góp thực tế cần nhóm xác nhận | Chờ xác nhận |
| Xayyatiew Phoutsana | 3120224184 | Tiếp tục tích hợp VietQR và kiểm thử QR (chưa hoàn thành trong bản này) | Chờ xác nhận |

## 2. Thay đổi v0.2.1

- Giữ nguyên schema, luồng nghiệp vụ, tiền mặt, chuyển khoản VNPAY mock cục bộ và adapter Sandbox từ v0.2.0.
- Giao diện chi tiết đơn nêu lý do cụ thể khi không được thanh toán. Trang tiền mặt PENDING có nút làm mới trạng thái; nhấn tạo yêu cầu không có nghĩa đã thu tiền.
- Thu ngân phân riêng tiền mặt đang chờ, chuyển khoản trực tuyến chờ cổng và chuyển khoản mock cũ để tránh xác nhận nhầm.
- Bổ sung 6 kiểm thử nghiệm thu HTTP độc lập, chạy toàn bộ suite 67/67 PASS.
- Hoàn thiện Requirement & Design (Word + Markdown, UML/ERD), Test Plan, minh chứng log, kịch bản demo và hướng dẫn tích hợp QR.
- Không thêm, không cấu hình VietQR; nhường riêng phần đó cho Sana.

## 3. Chạy ngay (Windows)

Mở thư mục chứa app/, README.md bằng VS Code. Terminal PowerShell:

```powershell
$env:VR4_VNPAY_MODE = "mock"
python -m app.server
```

Truy cập http://127.0.0.1:8000 (Python 3.10+, SQLite, không cần pip). Tài khoản mẫu an, binh, cuong, thungan; mật khẩu demo123. Chạy lại test: `python -m unittest discover -v`.

Xem README.md, docs/QUICK_DEMO.md và docs/Test_Plan.md. PostgreSQL tùy chọn theo README; VNPAY Sandbox chính thức chỉ khai thác khi có merchant và HTTPS, không phải điều kiện của demo local.

## 4. Kết quả và giới hạn

- Đã thực thi: 67/67 Python test offline, bao gồm rule, tích hợp SQLite, HTTP, kiểm thử mock callback.
- Chưa thực thi trong môi trường này: PostgreSQL TC01–TC13, VNPAY Sandbox chính thức, browser UAT v0.2.1 (Chromium binary không có). Không phát sinh giao dịch thật.
- Chưa tích hợp và chưa nghiệm thu QR; không mô tả là đã hỗ trợ quét VietQR.
- Kết quả phiên bản tích hợp cuối phải được chạy lại, cập nhật tài liệu, minh chứng và xác nhận đóng góp trước nộp.

## 5. Bàn giao và phát hành

- Kho nhóm: https://github.com/Giang176/Nhom10-VR4-Thanhtoan.
- Cả nhóm commit/push trực tiếp main; phải đồng bộ main, không force push. Nếu Sana đang sửa code, không ghi đè các file của bạn.
- Chưa xác nhận đã đưa bản này lên GitHub hoặc nộp biểu mẫu. Nhóm trưởng cần chốt Release Notes sau khi tích hợp, xác minh link công khai và nộp tại biểu mẫu cô trước buổi báo cáo ít nhất 24 giờ.
