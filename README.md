# Vehicle Rental – Module 4: Thanh toán | Nhóm 10

**Công nghệ phần mềm · GV Vũ Thị Trà**  
Trường Đại học Sư phạm – Đại học Đà Nẵng, Khoa Toán – Tin  
Phiên bản **v0.2.2 – 18/12/2026 (QR mô phỏng cục bộ)**. Đã push lên nhánh `main` tại commit `c1954b2`.

Hai phương thức của một mô-đun:

- **Tiền mặt:** tạo PENDING, thu ngân xác nhận SUCCESS/FAILED.
- **Chuyển khoản:** mặc định hiển thị QR mô phỏng chứa đơn vị nhận, mã đơn, số tiền và nội dung. Khách chọn kết quả mô phỏng, hệ thống xử lý callback có chữ ký thử nghiệm. VNPAY Sandbox vẫn là adapter tùy chọn, chưa nghiệm thu thực tế. QR demo không phải VietQR, không chuyển tiền bằng app ngân hàng.

Một đơn thuê chỉ có tối đa một giao dịch PENDING hoặc SUCCESS tại một thời điểm. Không dùng để thanh toán tiền thật.

## 1. Gói sản phẩm cuối kỳ

| Yêu cầu | Tệp / thư mục |
|---|---|
| Requirement & Design | [docs/Requirement_Design.md](docs/Requirement_Design.md), docs/Requirement_Design_Nhom10.docx, docs/diagrams/ |
| Source Code | app/, static/, sql/ |
| Unit Test | tests/, [docs/Test_Plan.md](docs/Test_Plan.md), [docs/test-results.txt](docs/test-results.txt) |
| Release Notes | [RELEASE_NOTES.md](RELEASE_NOTES.md), README.md |

**Hướng dẫn demo nhanh:** [docs/QUICK_DEMO.md](docs/QUICK_DEMO.md). **Thiết kế QR:** [docs/QR_DEMO.md](docs/QR_DEMO.md).

## 2. Chạy thử ngay (Windows, Python 3.10+)

1. Dừng server cũ bằng Ctrl+C, giải nén v0.2.2 vào **thư mục riêng**, mở thư mục chứa README.md trong VS Code.
2. Bấm đúp RUN_DEMO.bat hoặc chạy PowerShell:

   ```powershell
   $env:VR4_VNPAY_MODE = "mock"
   python -m app.server
   ```

   Nếu không có lệnh python, dùng `py -3 -m app.server`. Không cần pip ở chế độ SQLite.
3. Mở http://127.0.0.1:8000. Mặc định tự tạo file data/demo.sqlite3; không xóa CSDL của bản cũ.
4. Dừng bằng Ctrl+C. Cổng khác: `python -m app.server --port 8001`.
5. Muốn khôi phục SQLite mock về dữ liệu mẫu, dừng server, chạy `python -m app.server --reset-demo` rồi nhập RESET. Không dùng cho dữ liệu cần giữ. Không reset trong chế độ Sandbox.

| Tài khoản | Vai trò | Đơn mẫu |
|---|---|---|
| an | Nguyễn Văn An – khách | #001 đã thanh toán, #003 đã thất bại và có thể thử lại |
| binh | Trần Thị Bình – khách | #002 PENDING chuyển khoản mô phỏng cũ, #005 chưa thanh toán |
| cuong | Lê Văn Cường – khách | #004 đã hủy |
| thungan | Thu ngân | Tra cứu giao dịch, xác nhận tiền mặt |

Mật khẩu mock mặc định: **demo123** (tất cả đều là tài khoản mẫu). Dùng server localhost, không mở mock ra Internet.

### Kịch bản chạy cả hai phương thức

- Đăng nhập an → đơn #003 → Tiền mặt → tạo yêu cầu (PENDING).
- Mở cửa sổ ẩn danh khác, đăng nhập thungan → chọn giao dịch mới → xác nhận thành công (SUCCESS, PAID).
- Đăng nhập binh → đơn #005 → Chuyển khoản → tạo PENDING → Hiển thị mã QR → chọn thất bại hoặc hủy. Kiểm tra FAILED và đơn vẫn WAITING_PAYMENT.
- Trở lại đơn #005 → tạo lần mới → Hiển thị mã QR → chọn thành công. Kiểm tra SUCCESS và đơn PAID; lịch sử vẫn có FAILED.
- Đối với #002 PENDING từ dữ liệu giữa kỳ: thu ngân chỉ có thể kết thúc yêu cầu **mô phỏng cũ** là FAILED để khách tạo lần thanh toán mới qua VNPAY; không được đánh dấu thành công thủ công.

## 3. Kết nối VNPAY Sandbox chính thức (cần merchant + HTTPS)

**Không dùng thẻ, OTP, tài khoản ngân hàng thật.** Đọc chi tiết [docs/VNPAY_SETUP.md](docs/VNPAY_SETUP.md).

1. Chuẩn bị merchant **Sandbox riêng cho Vehicle Rental** (TmnCode và HashSecret), đăng ký/tra cứu cấu hình tại https://sandbox.vnpayment.vn/devreg/.
2. Chuẩn bị địa chỉ HTTPS công khai ổn định cho ứng dụng (hosting hoặc reverse proxy/tunnel HTTPS tới localhost:8000). Không công khai mock. Dùng dữ liệu mẫu, mật khẩu riêng, tắt truy cập công khai khi kiểm thử xong.
3. Cấu hình URL IPN ở cổng quản lý merchant/hỗ trợ VNPAY: `https://TEN_MIEN_CUA_NHOM/vnpay/ipn`. Return URL mà app gửi khi tạo giao dịch: `https://TEN_MIEN_CUA_NHOM/vnpay/return`. IPN phải tiếp cận được từ máy chủ VNPAY, không đòi đăng nhập.
4. Dừng phiên mock; chạy từ PowerShell:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\RUN_SANDBOX.ps1
   ```

   Nhập TmnCode, HashSecret, public HTTPS base URL (không thêm path) và mật khẩu demo riêng ít nhất 12 ký tự. Secret được nhập ẩn, không lưu vào mã nguồn. Chế độ sandbox tự dùng data/sandbox.sqlite3 khác với demo.sqlite3 nếu không cấu hình đường dẫn/CSDL khác.
5. Truy cập **địa chỉ HTTPS công khai** (không phải localhost vì cookie Secure); đăng nhập bằng username mẫu và mật khẩu riêng vừa cấu hình. Chọn Chuyển khoản, bấm Mở VNPAY Sandbox. Dùng dữ liệu test do VNPAY cấp tại tài liệu/cổng sandbox. Không ghi HashSecret vào ảnh minh chứng.
6. Sau trả về, nếu còn PENDING, nhấn Làm mới trạng thái và kiểm tra IPN. Không chuyển PAID từ Return URL, không đổi thủ công, không tạo lần mới khi PENDING.

**Đã test offline cách tạo liên kết và xử lý callback ký mẫu; chưa thực thi một giao dịch thực qua Sandbox.** Còn cần được VNPAY cấp cấu hình, thiết lập IPN và xác nhận end-to-end thực tế.

## 4. PostgreSQL (thiết kế gốc + bảng mở rộng)

Thực hiện trên database riêng, không ghi đè dữ liệu giữa kỳ. Trong pgAdmin 4 chạy theo thứ tự:

- sql/01_schema.sql – bốn bảng gốc, ràng buộc, index.
- sql/02_seed.sql – dữ liệu mẫu (chỉ chạy một lần).
- sql/03_functions.sql – CreatePayment, ConfirmPayment.
- sql/06_vnpay_extension.sql – bảng PaymentGateway liên kết 1-0/1 với Payment, index duy nhất. Nếu nâng cấp database v0.1 đã có bốn bảng, sao lưu trước và **chỉ chạy 06**.
- sql/04_midterm_tests.sql – SQL TC01–TC13 của giữa kỳ; chạy trên dữ liệu mẫu nguyên trạng. ROLLBACK có chủ đích, sequence có thể tăng.
- sql/05_queries.sql – truy vấn minh họa.

Thiết lập kết nối:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-postgres.txt
$env:VR4_DATABASE_URL = "host=localhost port=5432 dbname=vehicle_rental_payment_final user=postgres password=MAT_KHAU_CUA_BAN"
$env:VR4_VNPAY_MODE = "mock"
.\.venv\Scripts\python.exe -m app.server
```

Không commit mật khẩu DB; tách database demo với database chạy Sandbox. Khi sử dụng sandbox và venv, nhập biến môi trường theo docs/VNPAY_SETUP.md, chạy python của venv. Xóa biến VR4_DATABASE_URL để quay về SQLite. Môi trường phát triển hiện không có server PostgreSQL, nên cần tái kiểm chứng trên máy nhóm.

## 5. Kiểm thử tự động

```powershell
python -m unittest discover -v
```

Hoặc bấm RUN_TESTS.bat. Kết quả: **73/73 PASS** (67 test nền + 6 test QR mới). Ngày 18/12/2026, chạy lại trên máy nhóm: `Ran 73 tests in 8.462s`, `OK`. Các test dùng CSDL SQLite riêng, HTTP localhost và merchant giả để kiểm chứng logic; không truy cập VNPAY thật. Xem log trong docs/test-results.txt và [tổng hợp nghiệm thu](docs/evidence/README.md).

## 6. Trước khi nộp

- Đã kiểm tra thủ công luồng QR thành công trên trình duyệt máy nhóm: đơn #003, 200.000đ, Payment SUCCESS, Order PAID; lịch sử giữ giao dịch FAILED cũ. Nhóm xác nhận quét được QR bằng điện thoại, chưa có ảnh kết quả quét. Kiểm tra lại tiền mặt ở bản mới và các ca thất bại/hủy, giao diện hẹp nếu cần (docs/QUICK_DEMO.md).
- Chạy lại PostgreSQL nếu dùng; VNPAY Sandbox chính thức chỉ là tùy chọn, chưa kiểm chứng. Không cần hosting cho cổng mock.
- Đã có minh chứng giao diện QR, kết quả và Terminal 73 test trong báo cáo riêng; chốt phân công/% đóng góp thực tế (tổng 100%).
- Đã push bản v0.2.2 lên GitHub: commit `f3daabf` (QR), `c1954b2` (tài liệu và kiểm thử). Không commit data/, .env, .venv/, khóa merchant, mật khẩu.
- Nhóm trưởng xác nhận quyền truy cập và nộp link tại https://forms.gle/8jHnU12tYgBpRQuFA trước giờ báo cáo ít nhất 24 giờ.

Bản v0.2.2 đã tích hợp QR mô phỏng, không yêu cầu tài khoản ngân hàng ảo/thật. Kiểm tra QR bằng camera/ứng dụng quét mã thông thường; trang QR không tự đánh dấu đã thanh toán. Đã chạy lại 73 kiểm thử và kiểm tra luồng QR thành công trên máy nhóm, đã push v0.2.2. Chốt tỷ lệ đóng góp thực tế; chưa xác nhận nộp biểu mẫu.

Hướng dẫn đưa code lên nhánh main: [docs/GITHUB_UPDATE.md](docs/GITHUB_UPDATE.md).
