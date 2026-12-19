# Vehicle Rental – Module 4: Thanh toán | Nhóm 10

**Công nghệ phần mềm · GV Vũ Thị Trà**  
Trường Đại học Sư phạm – Đại học Đà Nẵng, Khoa Toán – Tin  

**Thu ngân xác nhận cả tiền mặt và chuyển khoản QR mô phỏng.** Khách tạo yêu cầu và xem kết quả. Mã QR chỉ chứa thông tin đối chiếu. Chỉ khi thu ngân xác nhận thành công thì đơn mới chuyển sang PAID. Sau thất bại, khách có thể thử lại và lịch sử vẫn giữ lần cũ.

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

1. Dừng server cũ bằng Ctrl+C, giải nén gói vào **thư mục riêng**, mở thư mục chứa README.md trong VS Code.
2. Bấm đúp RUN_DEMO.bat hoặc chạy PowerShell:

   ```powershell
   $env:VR4_VNPAY_MODE = "mock"
   python -m app.server
   ```

   Nếu không có lệnh python, dùng `py -3 -m app.server`. Không cần pip ở chế độ SQLite.
3. Mở http://127.0.0.1:8000. Mặc định tự tạo file data/demo9.sqlite3; không xóa CSDL của bản cũ.
4. Dừng bằng Ctrl+C. Cổng khác: `python -m app.server --port 8001`.
5. Muốn khôi phục SQLite mock về dữ liệu mẫu, dừng server, chạy `python -m app.server --reset-demo` rồi nhập RESET. Không dùng cho dữ liệu cần giữ. Không reset trong chế độ Sandbox.

### Nhận biết ba tài khoản trên trang đơn thuê

Mỗi tài khoản có 3 đơn khi khởi tạo. Mỗi dòng dưới đây là một tình huống trình diễn. Tất cả khách đều có thể chọn tiền mặt hoặc chuyển khoản mô phỏng cho đơn đủ điều kiện.

| Tài khoản | Đơn giữa kỳ | Đơn bổ sung | Thao tác gợi ý |
|---|---|---|---|
| an · Nguyễn Văn An | #001 đã trả tiền mặt, #003 chuyển khoản thất bại | #006 cần thanh toán | So sánh Thanh toán lại ở #003 với Thanh toán ở #006 |
| binh · Trần Thị Bình | #002 chờ xác nhận chuyển khoản, #005 cần thanh toán | #007 đã trả bằng QR mô phỏng | Tạo QR mới cho #005 và xem lịch sử #007 |
| cuong · Lê Văn Cường | #004 đã hủy | #008 chờ xác nhận tiền mặt, #009 cần thanh toán | Kiểm tra #004 bị chặn và thu ngân xử lý #008 |

**Cần thử lại** là bộ lọc cho đơn đang chờ thanh toán có giao dịch gần nhất thất bại. **Cần thanh toán** dành cho đơn chưa tạo giao dịch. Cả hai vẫn dùng WAITING_PAYMENT. Tổng tiền có thể trả ngay bao gồm cả hai nhóm. Thống kê thay đổi khi thao tác.

Thu ngân đăng nhập bằng **thungan** ở cửa sổ ẩn danh. Kiểm tra mã đơn và số tiền khi chọn giao dịch. Mã giao dịch và mã đơn có thể khác nhau.

Mặc định máy chủ tạo data/demo9.sqlite3 riêng, giữ nguyên data/demo.sqlite3 cũ. Vì vậy đơn #002 bắt đầu ở trạng thái chờ trong bộ mới. Chạy `python -m app.server --midterm` để dùng riêng 5 đơn gốc trong data/midterm.sqlite3. Dữ liệu PostgreSQL, Sandbox, đường dẫn SQLite tùy chỉnh và các bộ kiểm thử gốc vẫn dùng bộ nền. Dùng `python scripts/check_demo_orders.py` để kiểm tra bộ 9 đơn trên SQLite tạm.

Mật khẩu mock mặc định: **demo123** (tất cả đều là tài khoản mẫu). Dùng server localhost, không mở mock ra Internet.

### Kịch bản trình diễn

1. Cửa sổ thường đăng nhập **binh**, chọn đơn **#005**, chọn **Chuyển khoản**, tạo yêu cầu và mở mã QR.
2. Cửa sổ ẩn danh đăng nhập **thungan**, chọn **Chuyển khoản chờ thu ngân → Chi tiết** của đơn #005, đối chiếu 180.000 đồng và mã tham chiếu rồi xác nhận thành công hoặc thất bại.
3. Khách bấm **Làm mới trạng thái**. Nếu thất bại, tạo yêu cầu mới. Nếu thành công, xem lịch sử và kiểm tra đơn đã thanh toán.
4. Dùng **an** và đơn **#003** cho tiền mặt. Dùng **binh** và đơn **#002** để xem giao dịch chuyển khoản mẫu từ giữa kỳ, chưa có QR.

Đọc [hướng dẫn hai cửa sổ](docs/QUICK_DEMO.md). Không dùng thông tin ngân hàng thật. Chế độ Sandbox tùy chọn chỉ nhận kết quả chuyển khoản qua IPN hợp lệ.

## 3. Kết nối VNPAY Sandbox chính thức (cần merchant + HTTPS)

**Không dùng thẻ, OTP, tài khoản ngân hàng thật.** Đọc chi tiết [docs/VNPAY_SETUP.md](docs/VNPAY_SETUP.md).

1. Chuẩn bị merchant **Sandbox riêng cho Vehicle Rental** (TmnCode và HashSecret), đăng ký/tra cứu cấu hình tại https://sandbox.vnpayment.vn/devreg/.
2. Chuẩn bị địa chỉ HTTPS công khai ổn định cho ứng dụng (hosting hoặc reverse proxy/tunnel HTTPS tới localhost:8000). Không công khai mock. Dùng dữ liệu mẫu, mật khẩu riêng, tắt truy cập công khai khi kiểm thử xong.
3. Cấu hình URL IPN ở cổng quản lý merchant/hỗ trợ VNPAY: `https://TEN_MIEN_CUA_NHOM/vnpay/ipn`. Return URL mà app gửi khi tạo giao dịch: `https://TEN_MIEN_CUA_NHOM/vnpay/return`. IPN phải tiếp cận được từ máy chủ VNPAY, không đòi đăng nhập.
4. Dừng phiên mock; chạy từ PowerShell:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\RUN_SANDBOX.ps1
   ```

   Nhập TmnCode, HashSecret, public HTTPS base URL (không thêm path) và mật khẩu demo riêng ít nhất 12 ký tự. Secret được nhập ẩn, không lưu vào mã nguồn. Chế độ sandbox tự dùng data/sandbox.sqlite3 khác với demo9.sqlite3 nếu không cấu hình đường dẫn/CSDL khác.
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

Không commit mật khẩu DB; tách database demo với database chạy Sandbox. Khi sử dụng sandbox và venv, nhập biến môi trường theo docs/VNPAY_SETUP.md, chạy python của venv. Xóa biến VR4_DATABASE_URL để quay về SQLite. Bộ kiểm thử SQL TC01–TC13 đã được tái kiểm chứng trên PostgreSQL 18 bằng pgAdmin, đạt 13/13 ca. Xem [minh chứng nghiệm thu](docs/evidence/uat_manual/README.md). Nghiệm thu này xác nhận lớp SQL; luồng web kết nối trực tiếp PostgreSQL chưa được nghiệm thu end-to-end.

## 5. Kiểm thử tự động

```powershell
python -m unittest discover -v
```

Hoặc bấm RUN_TESTS.bat. Cả **77/77** ca Python đều đạt. Chạy `python scripts/acceptance_http.py --output data/uat-check` để kiểm tra lại mà vẫn giữ bộ minh chứng gốc. Xem [kết quả nghiệm thu](docs/evidence/UAT.md) và [kế hoạch kiểm thử](docs/Test_Plan.md).

## 6. Trước khi nộp

- Đã hoàn thành 12/12 kịch bản nghiệm thu: 10 HTTP/SQLite, UAT08b giao diện màn hình hẹp và UAT09 PostgreSQL (13/13 ca SQL). Xem [minh chứng](docs/evidence/uat_manual/README.md). Kết nối Sandbox thực tế chưa được nghiệm thu.
- Đối chiếu [phân công](RELEASE_NOTES.md) và [cập nhật kho trên nhánh main](docs/GITHUB_UPDATE.md). Giữ khóa, mật khẩu và dữ liệu cục bộ ngoài Git.
- Nhóm trưởng kiểm tra quyền xem kho, nộp [biểu mẫu](https://forms.gle/8jHnU12tYgBpRQuFA) trước giờ báo cáo ít nhất 24 giờ.
