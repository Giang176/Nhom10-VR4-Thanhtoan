# Requirement & Design – Vehicle Rental · Module 4 – Thanh toán
**Nhóm 10 · Công nghệ phần mềm · GV Vũ Thị Trà**  


## 1. Phạm vi và thay đổi so với giữa kỳ

Bản giữa kỳ xác định F01–F05, BR01–BR07, bốn bảng quan hệ và hai phương thức tiền mặt/chuyển khoản mô phỏng. Cuối kỳ giữ nguyên hai phương thức, bổ sung QR mô phỏng cục bộ và giữ adapter VNPAY PAY 2.1.0 Sandbox tùy chọn. Đăng nhập và cơ sở dữ liệu đơn thuê dùng dữ liệu mẫu nhằm vận hành độc lập. Không tích hợp tiền thật, tính giá thuê, đặt cọc, trả góp, thanh toán một phần, hoàn tiền, hóa đơn điện tử hay chức năng cho thuê xe ngoài mô-đun. Chế độ mock được ghi rõ là cục bộ, không phải giao dịch Sandbox thật.

| Tác nhân | Trách nhiệm |
|---|---|
| Khách hàng | Xem đơn của mình, chọn phương thức, tạo yêu cầu và tra cứu kết quả/lịch sử |
| Thu ngân | Tra cứu giao dịch chờ và xác nhận thành công hoặc thất bại cho cả tiền mặt và chuyển khoản mô phỏng |
| Cổng thanh toán | VNPAY Sandbox gửi callback có chữ ký qua IPN và chuyển hướng trình duyệt về Return URL |
| Hệ thống | Kiểm tra quyền, điều kiện, chữ ký, mã tham chiếu, số tiền, khóa và cập nhật trạng thái nguyên tử |

## 2. User Story, chức năng, tiêu chí nghiệm thu

| Mã | User Story | Chức năng | Tiêu chí chấp nhận |
|---|---|---|---|
| US01 | Khách muốn biết số tiền và tình trạng đơn thuê | F01 Xem thông tin | Hiển thị mã đơn, xe, thời gian, tổng tiền, OrderStatus, giao dịch gần nhất hoặc chưa có; không thấy đơn của người khác |
| US02 | Khách muốn chọn cách thanh toán khả dụng | F02 Lựa chọn | Chỉ tiền mặt và chuyển khoản đang hoạt động; mỗi yêu cầu chọn đúng một; từ chối thiếu/sai mã hoặc phương thức bị tắt |
| US03 | Khách muốn tạo thanh toán cho đơn hợp lệ | F03 Thực hiện | Kiểm tra chủ đơn, WAITING_PAYMENT, tiền dương, phương thức hoạt động, chưa PENDING/SUCCESS; tạo Payment PENDING với Amount lấy từ DB; chuyển khoản tạo thêm PaymentGateway, hiển thị QR demo nếu mock hoặc URL VNPAY nếu sandbox; có thể retry sau FAILED |
| US04 | Khách cần biết kết quả. Thu ngân cần ghi nhận thanh toán | F04 Kết quả và trạng thái | AC02 và AC04 áp dụng cho cả hai phương thức mô phỏng. Chỉ thu ngân được xác nhận. Khách theo dõi kết quả. SUCCESS cập nhật PAID cùng lúc. FAILED giữ WAITING_PAYMENT và cho phép thử lại. |
| US05 | Khách muốn tra cứu mọi lần giao dịch của mình | F05 Lịch sử | Đúng chủ, gồm PENDING/SUCCESS/FAILED; lọc theo đơn hoặc trạng thái; sắp xếp ngày và ID giảm dần; giữ FAILED khi retry, không sửa dữ liệu |

## 3. Quy tắc nghiệp vụ

| Mã | Quy tắc | Triển khai |
|---|---|---|
| BR01 | Chỉ thanh toán/xem đơn thuộc khách đăng nhập | Session, truy vấn tham số hóa CustomerID |
| BR02 | WAITING_PAYMENT, TotalAmount>0 | check_order; CHECK; CreatePayment |
| BR03 | Tiền mặt hoặc chuyển khoản đang hoạt động | PaymentMethod, check_method |
| BR04 | Thanh toán toàn bộ số tiền đơn, không tin amount từ form | Amount lấy từ TotalAmount, đối chiếu lại khi thu ngân ghi thành công hoặc khi nhận IPN Sandbox |
| BR05 | Tối đa một PENDING hoặc SUCCESS cho một đơn, bất kể phương thức | Khóa đơn, UX_Payment_ActiveOrder, check_active_payment |
| BR06 | Tạo PENDING, sau đó thu ngân xác nhận tiền mặt và chuyển khoản mô phỏng | require_role, kiểm tra CSRF, check_confirmation và khóa dòng khi ghi |
| BR07 | SUCCESS→PAID đồng thời; FAILED giữ WAITING_PAYMENT, retry bằng dòng mới | Transaction Database.connect, ConfirmPayment, partial UNIQUE |
| BR08 (bổ sung) | IPN lặp không xử lý lại, không dùng Return URL ghi kết quả | Terminal status check; unique TxnRef/TransactionNo; return_payment chỉ đọc |
| BR09 (bổ sung) | Phân biệt mock và sandbox, không tự giải phóng PENDING khi trạng thái chưa xác định | Mode, TmnCode; chỉ kết thúc trạng thái gateway rõ ràng; giới hạn 15 phút của link không phải tự FAILED |
| BR10 | Chuyển khoản mẫu cũ còn PENDING được thu ngân đối chiếu mã giao dịch và số tiền | Xử lý trong chế độ mock kể cả khi thiếu bản ghi PaymentGateway |

## 4. Quy trình và trạng thái

```mermaid
flowchart TD
 A[Khách chọn đơn] --> B{Đủ điều kiện thanh toán?}
 B -- Không --> X[Từ chối]
 B -- Có --> C[Chọn một phương thức]
 C --> D[Tạo Payment PENDING]
 D --> E{Phương thức}
 E -- Tiền mặt --> F[Thu ngân đối chiếu]
 E -- Chuyển khoản mô phỏng --> G[Khách xem QR và mã tham chiếu]
 G --> F
 F --> K{Thu ngân xác nhận}
 K -- Chưa xác nhận --> W[Giữ PENDING]
 K -- Thành công --> L[Payment SUCCESS + Order PAID]
 K -- Thất bại --> M[Payment FAILED và Order WAITING_PAYMENT]
 M --> N[Giữ lịch sử, cho retry]
 L --> O[Tra cứu lịch sử]
 N --> O
```

| Trạng thái hiện tại | Sự kiện hợp lệ | Trạng thái sau |
|---|---|---|
| Không có Payment | Tạo yêu cầu đủ điều kiện | PENDING, ProcessedAt NULL |
| PENDING tiền mặt hoặc chuyển khoản mô phỏng | Thu ngân xác nhận đã thu | SUCCESS, ProcessedAt; Order PAID |
| PENDING tiền mặt hoặc chuyển khoản mô phỏng | Thu ngân xác nhận thất bại | FAILED; Order WAITING_PAYMENT |
| PENDING chuyển khoản Sandbox | IPN xác minh: ResponseCode 00 và TransactionStatus 00, TransactionNo khác 0 | SUCCESS, ProcessedAt; Order PAID |
| PENDING chuyển khoản Sandbox | IPN xác minh: ResponseCode khác 00 và TransactionStatus 02 | FAILED; Order WAITING_PAYMENT |
| PENDING chuyển khoản Sandbox | Return URL, IPN không hợp lệ, trạng thái không rõ, hết hạn link | Không đổi |
| SUCCESS/FAILED | Callback lặp | Không đổi (RspCode 02) |
| FAILED | Retry | Giữ giao dịch cũ; tạo Payment mới PENDING |

## 5. Kiến trúc

```mermaid
flowchart LR
 C[Browser khách/thu ngân] --> H[HTTP routes + Session]
 H --> V[HTML views]
 H --> S[PaymentService]
 S --> D[Domain rules]
 S --> G[VNPAY adapter]
 G -->|URL ký| C
 C -->|Sandbox link| P[VNPAY Sandbox]
 P -->|GET IPN| H
 P -->|Return URL| C
 H --> M[QR mô phỏng để đối chiếu]
 S --> DB[(PostgreSQL / SQLite)]
```

| File | Chức năng |
|---|---|
| app/domain.py | Business rules độc lập I/O |
| app/auth.py | Session và tài khoản demo |
| app/server.py | HTTP route, CSRF, parse callback, JSON, không log query chứa chữ ký |
| app/vnpay.py | Cấu hình môi trường, chuẩn hóa tham số, HMAC-SHA512, URL PAY, xác minh IPN Sandbox |
| app/service.py | F01–F05, quyền, khóa, IPN, cập nhật nguyên tử, history |
| app/db.py | DB adapter, transaction, migration mock |
| app/views.py, static/style.css | Giao diện và biểu mẫu, escape dữ liệu |
| sql/ | Schema gốc, dữ liệu mẫu, hàm SQL, test, migration PaymentGateway |
| tests/ | Unit, integration, HTTP test |

Chạy PostgreSQL như thiết kế gốc (4 bảng và 2 hàm PL/pgSQL), có bảng mở rộng; SQLite dùng demo độc lập. CSDL mock và sandbox tách file mặc định.

## 6. Thiết kế dữ liệu

```mermaid
erDiagram
 CUSTOMER ||--o{ RENTAL_ORDER : owns
 RENTAL_ORDER ||--o{ PAYMENT : has
 PAYMENT_METHOD ||--o{ PAYMENT : uses
 PAYMENT ||--o| PAYMENT_GATEWAY : extends
 CUSTOMER {
   int CustomerID PK
   varchar FullName
   varchar Phone
   varchar Email
 }
 RENTAL_ORDER {
   int RentalOrderID PK
   int CustomerID FK
   varchar VehicleInfo
   numeric TotalAmount
   timestamp OrderDate
   varchar OrderStatus
 }
 PAYMENT_METHOD {
   int PaymentMethodID PK
   varchar MethodName UK
   boolean IsActive
 }
 PAYMENT {
   int PaymentID PK
   int RentalOrderID FK
   int PaymentMethodID FK
   numeric Amount
   timestamp PaymentDate
   timestamp ProcessedAt
   varchar Status
   varchar TransactionCode UK
 }
 PAYMENT_GATEWAY {
   int PaymentID PK,FK
   varchar Mode
   varchar TmnCode
   varchar TxnRef UK
   varchar CreateDate
   varchar ExpireDate
   varchar IpAddress
   varchar GatewayTransactionNo
   varchar ResponseCode
   varchar TransactionStatus
 }
```

4 bảng gốc giữ nguyên tên/cột, không xóa dữ liệu.
| Bảng | Kiểu và ràng buộc |
|---|---|
| Customer | CustomerID INT identity PK; FullName VARCHAR(100) NOT NULL; Phone VARCHAR(20), Email VARCHAR(100) |
| RentalOrder | RentalOrderID INT identity PK; CustomerID FK; VehicleInfo VARCHAR(200); TotalAmount NUMERIC(12,2)>0; OrderDate TIMESTAMP; OrderStatus VARCHAR(20) CHECK WAITING_PAYMENT/PAID/CANCELLED |
| PaymentMethod | PaymentMethodID INT identity PK; MethodName VARCHAR(50) UNIQUE CHECK Tiền mặt/Chuyển khoản; IsActive BOOLEAN DEFAULT TRUE |
| Payment | PaymentID INT identity PK; RentalOrderID FK, PaymentMethodID FK; Amount NUMERIC(12,2)>0; PaymentDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP; ProcessedAt TIMESTAMP; Status VARCHAR(20) CHECK PENDING/SUCCESS/FAILED; TransactionCode VARCHAR(50) UNIQUE |
| PaymentGateway (mới) | PaymentID INT PK+FK; Mode VARCHAR(10) CHECK mock/sandbox; TmnCode VARCHAR(8); TxnRef VARCHAR(32) UNIQUE; CreateDate, ExpireDate VARCHAR(14); IpAddress VARCHAR(45); GatewayTransactionNo VARCHAR(15), ResponseCode, TransactionStatus VARCHAR(2) nullable |

PaymentGateway có tối đa một dòng cho mỗi Payment trực tuyến mới, không chứa HashSecret. Chỉ lưu mã giao dịch và mã trạng thái đã ghi nhận. UNIQUE theo Mode,TmnCode,GatewayTransactionNo khi khác NULL ngăn dùng cùng mã cổng cho hai Payment. Giao dịch tiền mặt và lịch sử chuyển khoản mô phỏng cũ không có dòng mở rộng.

UX_Payment_ActiveOrder: unique theo RentalOrderID khi Status IN ('PENDING','SUCCESS'). CHECK ProcessedAt NULL khi PENDING, khác NULL khi SUCCESS/FAILED. Khi retry phải tạo giao dịch mới. PostgreSQL khóa dòng Order→Payment, SQLite dùng BEGIN IMMEDIATE; SQLite không thay thế ngữ nghĩa kiểu NUMERIC/khóa dòng của PostgreSQL.

## 7. HTTP và giao thức VNPAY

Thông báo IPN, chữ ký và Return URL bên dưới chỉ áp dụng cho kết nối Sandbox tùy chọn. Ở chế độ mock, xác nhận của thu ngân không tạo dữ liệu IPN.

| Route | Method | Quyền / xử lý |
|---|---|---|
| /login | GET/POST | Tài khoản demo, tạo session |
| /logout | POST | Session và CSRF |
| /orders; /orders/{id} | GET | Khách đúng chủ, F01/F02 |
| /orders/{id}/pay | POST | Khách, CSRF, F03 |
| /payments/{id} | GET | Khách đúng chủ/thu ngân, chi tiết F04 |
| /cashier | GET | Thu ngân xem giao dịch chờ |
| /payments/{id}/confirm | POST | Thu ngân, CSRF, giao dịch chờ. Cho phép tiền mặt và chuyển khoản mô phỏng. Chặn chuyển khoản Sandbox |
| /history?order_id=&status= | GET | Lọc đúng quyền, F05 |
| /vnpay/mock/{id} | GET | Chủ giao dịch xem QR mô phỏng đang chờ. POST từ biểu mẫu cũ bị từ chối với HTTP 403 |
| /vnpay/mock/{id}/qr.svg | GET | Owner, PENDING, mode mock, giao dịch còn khả dụng; trả SVG mã QR |
| /vnpay/ipn | GET | Chỉ mode sandbox, không session; xác minh callback, JSON RspCode/Message |
| /vnpay/return | GET | Xác minh chữ ký, chỉ đọc, kiểm tra chủ nếu có session; không cập nhật DB |

Cookie HttpOnly, SameSite=Lax (để trả về top-level GET từ VNPAY), Secure khi sandbox. Mật khẩu demo riêng trong sandbox; CSP không cho form-action ngoài origin, nên chuyển đến cổng qua liên kết đã ký từ màn hình giao dịch.

Tạo tham số PAY 2.1.0, amount nhân 100, VND, VNBANK, thời gian GMT+7, TxnRef riêng mỗi lần, Return URL public HTTPS. Sắp xếp khóa vnp_ và URL encode; HMAC-SHA512 với secret bảo mật; không ký lại trường SecureHash/SecureHashType. So sánh chữ ký constant-time, từ chối khóa query trùng.

IPN: kiểm tra chữ ký và merchant trước đọc DB; tìm TxnRef, kiểm tra Mode/TmnCode, lock Order rồi Payment, kiểm tra amount và trạng thái, đối chiếu TransactionNo. Với kết quả xác định, cập nhật Payment, Order, metadata trong một transaction. Replay trả 02; sai amount 04; sai chữ ký 97; không thấy 01; lỗi hoặc chưa xác định 99; ghi nhận 00.

Tài liệu tham chiếu chính thức: https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html và https://sandbox.vnpayment.vn/apis/docs/faqs/. Xem docs/VNPAY_SETUP.md để cấu hình và nghiệm thu. Không tích hợp production.

## 8. Yêu cầu phi chức năng và truy vết kiểm thử

| Mã | Yêu cầu | Test |
|---|---|---|
| NFR01 | Cách ly dữ liệu, role, CSRF, không tin client | HTTP 403/404; service owner tests |
| NFR02 | Tính nhất quán, chống trùng cả hai phương thức | Concurrent submit, partial unique, callback race, rollback |
| NFR03 | Lịch sử và truy vết giao dịch | FAILED giữ nguyên, mã ref/cổng, timestamp |
| NFR04 | Có thể kiểm thử tự động và chạy PostgreSQL | Python unittest, SQL TC01–TC13, UAT |
| NFR05 | Xác thực kết quả cổng | HMAC, sai merchant, sai ref, sai amount, replay, Return URL read-only |
| NFR06 | Tách môi trường, bảo mật demo | Không commit secret, mock không hoạt động khi sandbox, public HTTPS và secure cookie |

Cả 77 ca kiểm thử Python đều đạt. Bộ nghiệm thu có 12/12 kịch bản đạt: 10 HTTP/SQLite và 2 mục kiểm tra thủ công bổ sung gồm bố cục màn hình hẹp và PostgreSQL (13/13 ca SQL). Chưa thực hiện giao dịch qua Sandbox. Xem [bảng nghiệm thu](evidence/UAT.md).


## 9. QR mô phỏng và sơ đồ bổ sung

Các sơ đồ nằm trong diagrams/. Mã QR chứa tên đơn vị nhận mô phỏng, mã đơn, số tiền, nội dung và mã tham chiếu. Khách quét để đối chiếu, sau đó bấm Làm mới trạng thái. Chỉ thu ngân có thể ghi kết quả cho giao dịch mô phỏng. Dữ liệu QR và giấy phép bộ mã hóa được mô tả trong [hướng dẫn QR](QR_DEMO.md) và app/vendor/.

## Dữ liệu trình diễn mở rộng

SQLite mặc định dùng data/demo9.sqlite3 riêng. Giữ nguyên năm đơn và ba giao dịch giữa kỳ, thêm #006 của An, #007 của Bình, #008 và #009 của Cường. Từng khách có ba đơn. Đơn #003 có giao dịch thất bại nên được xếp riêng ở mục Cần thử lại. Các đơn #005, #006, #009 chưa tạo giao dịch. Bộ lọc không thay đổi trạng thái nghiệp vụ trong CSDL.

Chạy `python -m app.server --midterm` để đối chiếu năm đơn giữa kỳ. Chạy `python scripts/check_demo_orders.py` để kiểm tra ba phiên khách, bộ lọc và xác nhận tiền mặt của thu ngân. Xem [dữ liệu mẫu](../README.md).
