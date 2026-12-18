# Requirement & Design – Vehicle Rental · Module 4 – Thanh toán
**Nhóm 10 · Công nghệ phần mềm · GV Vũ Thị Trà**  
Phiên bản 0.2.2 – 18/12/2026 (QR mô phỏng)

## 1. Phạm vi và thay đổi so với giữa kỳ

Bản giữa kỳ xác định F01–F05, BR01–BR07, bốn bảng quan hệ và hai phương thức tiền mặt/chuyển khoản mô phỏng. Cuối kỳ giữ nguyên hai phương thức, bổ sung QR mô phỏng cục bộ và giữ adapter VNPAY PAY 2.1.0 Sandbox tùy chọn. Đăng nhập và cơ sở dữ liệu đơn thuê dùng dữ liệu mẫu nhằm vận hành độc lập. Không tích hợp tiền thật, tính giá thuê, đặt cọc, trả góp, thanh toán một phần, hoàn tiền, hóa đơn điện tử hay chức năng cho thuê xe ngoài mô-đun. Chế độ mock được ghi rõ là cục bộ, không phải giao dịch Sandbox thật.

| Tác nhân | Trách nhiệm |
|---|---|
| Khách hàng | Xem đơn của mình, chọn phương thức, tạo yêu cầu và tra cứu kết quả/lịch sử |
| Thu ngân | Xem giao dịch, xác nhận tiền mặt; không được xác nhận giao dịch trực tuyến mới |
| Cổng thanh toán | VNPAY Sandbox gửi callback có chữ ký qua IPN và chuyển hướng trình duyệt về Return URL |
| Hệ thống | Kiểm tra quyền, điều kiện, chữ ký, mã tham chiếu, số tiền, khóa và cập nhật trạng thái nguyên tử |

## 2. User Story, chức năng, tiêu chí nghiệm thu

| Mã | User Story | Chức năng | Tiêu chí chấp nhận |
|---|---|---|---|
| US01 | Khách muốn biết số tiền và tình trạng đơn thuê | F01 Xem thông tin | Hiển thị mã đơn, xe, thời gian, tổng tiền, OrderStatus, giao dịch gần nhất hoặc chưa có; không thấy đơn của người khác |
| US02 | Khách muốn chọn cách thanh toán khả dụng | F02 Lựa chọn | Chỉ tiền mặt và chuyển khoản đang hoạt động; mỗi yêu cầu chọn đúng một; từ chối thiếu/sai mã hoặc phương thức bị tắt |
| US03 | Khách muốn tạo thanh toán cho đơn hợp lệ | F03 Thực hiện | Kiểm tra chủ đơn, WAITING_PAYMENT, tiền dương, phương thức hoạt động, chưa PENDING/SUCCESS; tạo Payment PENDING với Amount lấy từ DB; chuyển khoản tạo thêm PaymentGateway, hiển thị QR demo nếu mock hoặc URL VNPAY nếu sandbox; có thể retry sau FAILED |
| US04 | Khách muốn biết kết quả; thu ngân muốn ghi nhận tiền mặt | F04 Kết quả và trạng thái | Chi tiết mã, đơn, phương thức, tiền, ngày, ProcessedAt, trạng thái; tiền mặt do thu ngân; giao dịch trực tuyến mới chỉ qua IPN đúng chữ ký, mã, merchant, số tiền và kết quả xác định; Return URL chỉ đọc; SUCCESS và PAID cùng transaction; FAILED giữ WAITING_PAYMENT |
| US05 | Khách muốn tra cứu mọi lần giao dịch của mình | F05 Lịch sử | Đúng chủ, gồm PENDING/SUCCESS/FAILED; lọc theo đơn hoặc trạng thái; sắp xếp ngày và ID giảm dần; giữ FAILED khi retry, không sửa dữ liệu |

## 3. Quy tắc nghiệp vụ

| Mã | Quy tắc | Triển khai |
|---|---|---|
| BR01 | Chỉ thanh toán/xem đơn thuộc khách đăng nhập | Session, truy vấn tham số hóa CustomerID |
| BR02 | WAITING_PAYMENT, TotalAmount>0 | check_order; CHECK; CreatePayment |
| BR03 | Tiền mặt hoặc chuyển khoản đang hoạt động | PaymentMethod, check_method |
| BR04 | Thanh toán toàn bộ số tiền đơn, không tin amount từ form | Amount lấy từ TotalAmount, đối chiếu lại tại IPN |
| BR05 | Tối đa một PENDING hoặc SUCCESS cho một đơn, bất kể phương thức | Khóa đơn, UX_Payment_ActiveOrder, check_active_payment |
| BR06 (sửa cuối kỳ) | PENDING trước xác nhận; thu ngân xác nhận tiền mặt, IPN xác nhận chuyển khoản mới | require_role, check_confirmation, VNPAY signature + merchant + ref + amount |
| BR07 | SUCCESS→PAID đồng thời; FAILED giữ WAITING_PAYMENT, retry bằng dòng mới | Transaction Database.connect, ConfirmPayment, partial UNIQUE |
| BR08 (bổ sung) | IPN lặp không xử lý lại, không dùng Return URL ghi kết quả | Terminal status check; unique TxnRef/TransactionNo; return_payment chỉ đọc |
| BR09 (bổ sung) | Phân biệt mock và sandbox, không tự giải phóng PENDING khi trạng thái chưa xác định | Mode, TmnCode; chỉ kết thúc trạng thái gateway rõ ràng; giới hạn 15 phút của link không phải tự FAILED |
| BR10 (tương thích) | Chuyển khoản mô phỏng cũ không có PaymentGateway được giữ lịch sử; nếu còn PENDING chỉ được kết thúc FAILED để tạo lần mới | Migration 06 không xóa dữ liệu; confirm từ chối SUCCESS cũ |

## 4. Quy trình và trạng thái

```mermaid
flowchart TD
 A[Khách chọn đơn] --> B{Đủ điều kiện thanh toán?}
 B -- Không --> X[Từ chối]
 B -- Có --> C[Chọn một phương thức]
 C --> D[Tạo Payment PENDING]
 D --> E{Phương thức}
 E -- Tiền mặt --> F[Thu ngân xác nhận đã nhận tiền]
 E -- Chuyển khoản --> G[Tạo PaymentGateway; QR demo hoặc URL ký HMAC]
 G --> H[VNPAY Sandbox hoặc trang QR mock cục bộ]
 H --> I[IPN: xác minh chữ ký, merchant, ref, amount]
 H --> R[Return URL chỉ đọc CSDL]
 I --> J{Kết quả xác định?}
 J -- Không --> W[Giữ PENDING]
 J -- Có --> K{Thành công?}
 F --> K
 K -- Có --> L[Payment SUCCESS + Order PAID]
 K -- Không --> M[Payment FAILED; Order WAITING_PAYMENT]
 M --> N[Giữ lịch sử, cho retry]
 L --> O[Tra cứu lịch sử]
 N --> O
```

| Trạng thái hiện tại | Sự kiện hợp lệ | Trạng thái sau |
|---|---|---|
| Không có Payment | Tạo yêu cầu đủ điều kiện | PENDING, ProcessedAt NULL |
| PENDING tiền mặt | Thu ngân xác nhận đã thu | SUCCESS, ProcessedAt; Order PAID |
| PENDING tiền mặt | Thu ngân xác nhận thất bại | FAILED; Order WAITING_PAYMENT |
| PENDING chuyển khoản mới | IPN xác minh: ResponseCode 00 và TransactionStatus 00, TransactionNo khác 0 | SUCCESS, ProcessedAt; Order PAID |
| PENDING chuyển khoản mới | IPN xác minh: ResponseCode khác 00 và TransactionStatus 02 | FAILED; Order WAITING_PAYMENT |
| PENDING chuyển khoản mới | Return URL, IPN không hợp lệ, trạng thái không rõ, hết hạn link | Không đổi |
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
 G --> M[Mock signed callback cục bộ]
 S --> DB[(PostgreSQL / SQLite)]
```

| File | Chức năng |
|---|---|
| app/domain.py | Business rules độc lập I/O |
| app/auth.py | Session và tài khoản demo |
| app/server.py | HTTP route, CSRF, parse callback, JSON, không log query chứa chữ ký |
| app/vnpay.py | Cấu hình môi trường, chuẩn hóa tham số, HMAC-SHA512, URL PAY, ký mock, xác minh |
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

| Route | Method | Quyền / xử lý |
|---|---|---|
| /login | GET/POST | Tài khoản demo, tạo session |
| /logout | POST | Session và CSRF |
| /orders; /orders/{id} | GET | Khách đúng chủ, F01/F02 |
| /orders/{id}/pay | POST | Khách, CSRF, F03 |
| /payments/{id} | GET | Khách đúng chủ/thu ngân, chi tiết F04 |
| /cashier | GET | Thu ngân xem giao dịch chờ |
| /payments/{id}/confirm | POST | Thu ngân, CSRF, tiền mặt hoặc đóng FAILED chuyển khoản mô phỏng cũ |
| /history?order_id=&status= | GET | Lọc đúng quyền, F05 |
| /vnpay/mock/{id} | GET/POST | Khách đúng chủ, chỉ mode mock; GET hiển thị QR và trạng thái, POST CSRF, tạo callback ký thử nghiệm |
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

Đã xác minh 73 test Python offline: 67 test nền và 6 test QR. Máy nhóm chạy lại 73/73 PASS trong 8,462 giây ngày 18/12/2026. QR được giải mã độc lập từ SVG trả về HTTP và ảnh thực tế, khớp dữ liệu. Kiểm tra trình duyệt đơn #003: SUCCESS/PAID, giữ giao dịch FAILED cũ. Giao diện tiền mặt và quy tắc giao dịch giữ nguyên; chưa nghiệm thu thủ công toàn bộ bản mới, PostgreSQL và Sandbox chính thức. QR demo không phải VietQR. Đã push main tại c1954b2.


## 9. QR mô phỏng và sơ đồ bổ sung

Các hình UML, kiến trúc và ERD có tại docs/diagrams/. QR là dữ liệu text UTF-8/ASCII từ Payment và PaymentGateway: đơn vị nhận demo, mã đơn, amount (VND), nội dung và TxnRef. Không chứa số tài khoản, ngân hàng, URL chuyển tiền hoặc thông tin khách hàng. app/demo_qr.py sinh SVG bằng encoder MIT được giữ kèm giấy phép. QR chỉ hiển thị khi đúng chủ, PENDING, mode mock và liên kết còn hiệu lực. Quét QR không làm thay đổi trạng thái. POST có CSRF và callback mock đã ký mới ghi kết quả. Không đổi schema; đọc QR_DEMO.md để xem đặc tả và test.
