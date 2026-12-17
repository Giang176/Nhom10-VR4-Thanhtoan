BEGIN;
INSERT INTO "Customer" ("CustomerID", "FullName", "Phone", "Email") VALUES
(1, 'Nguyễn Văn An', '0901000001', 'an@example.com'),
(2, 'Trần Thị Bình', '0901000002', 'binh@example.com'),
(3, 'Lê Văn Cường', '0901000003', 'cuong@example.com');
INSERT INTO "RentalOrder"
    ("RentalOrderID", "CustomerID", "VehicleInfo", "TotalAmount", "OrderDate", "OrderStatus")
VALUES
(1, 1, 'Honda Vision',    150000, '2026-10-01 09:00:00', 'PAID'),
(2, 2, 'Honda Air Blade',250000, '2026-10-02 10:00:00', 'WAITING_PAYMENT'),
(3, 1, 'Yamaha Grande',  200000, '2026-10-03 08:30:00', 'WAITING_PAYMENT'),
(4, 3, 'Honda Winner X', 300000, '2026-10-04 14:00:00', 'CANCELLED'),
(5, 2, 'Yamaha Janus',   180000, '2026-10-05 08:00:00', 'WAITING_PAYMENT');
INSERT INTO "PaymentMethod" ("PaymentMethodID", "MethodName", "IsActive") VALUES
(1, 'Tiền mặt', TRUE),
(2, 'Chuyển khoản', TRUE);
INSERT INTO "Payment"
    ("PaymentID", "RentalOrderID", "PaymentMethodID", "Amount",
     "PaymentDate", "ProcessedAt", "Status", "TransactionCode")
VALUES
(1, 1, 1, 150000, '2026-10-01 09:05:00', '2026-10-01 09:06:00', 'SUCCESS', 'TXN-000001'),
(2, 2, 2, 250000, '2026-10-02 10:05:00', NULL,                  'PENDING', 'TXN-000002'),
(3, 3, 2, 200000, '2026-10-03 08:35:00', '2026-10-03 08:40:00', 'FAILED',  'TXN-000003');
SELECT setval(pg_get_serial_sequence('"Customer"', 'CustomerID'), 3, TRUE);
SELECT setval(pg_get_serial_sequence('"RentalOrder"', 'RentalOrderID'), 5, TRUE);
SELECT setval(pg_get_serial_sequence('"PaymentMethod"', 'PaymentMethodID'), 2, TRUE);
SELECT setval(pg_get_serial_sequence('"Payment"', 'PaymentID'), 3, TRUE);
COMMIT;
