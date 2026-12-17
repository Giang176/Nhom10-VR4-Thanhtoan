BEGIN;
-- Bảng mở rộng cho lần thanh toán trực tuyến; không sửa/xóa dữ liệu 4 bảng gốc.
CREATE TABLE IF NOT EXISTS "PaymentGateway" (
    "PaymentID" INT PRIMARY KEY NOT NULL REFERENCES "Payment" ("PaymentID"),
    "Mode" VARCHAR(10) NOT NULL CHECK ("Mode" IN ('mock','sandbox')),
    "TmnCode" VARCHAR(8) NOT NULL,
    "TxnRef" VARCHAR(32) NOT NULL UNIQUE,
    "CreateDate" VARCHAR(14) NOT NULL,
    "ExpireDate" VARCHAR(14) NOT NULL,
    "IpAddress" VARCHAR(45) NOT NULL,
    "GatewayTransactionNo" VARCHAR(15),
    "ResponseCode" VARCHAR(2),
    "TransactionStatus" VARCHAR(2)
);
CREATE UNIQUE INDEX IF NOT EXISTS "UX_Gateway_TransactionNo"
    ON "PaymentGateway" ("Mode","TmnCode","GatewayTransactionNo")
    WHERE "GatewayTransactionNo" IS NOT NULL;
COMMIT;
