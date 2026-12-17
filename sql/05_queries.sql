-- Các truy vấn chỉ đọc
SELECT r."RentalOrderID", r."VehicleInfo", r."TotalAmount", r."OrderStatus",
       p."TransactionCode", p."Status" AS "PaymentStatus"
  FROM "RentalOrder" r
  LEFT JOIN LATERAL (
      SELECT "TransactionCode", "Status"
        FROM "Payment" p
       WHERE p."RentalOrderID" = r."RentalOrderID"
       ORDER BY p."PaymentDate" DESC, p."PaymentID" DESC
       LIMIT 1
  ) p ON TRUE
 WHERE r."RentalOrderID" = 3 AND r."CustomerID" = 1;

-- F02: list active payment methods.
SELECT "PaymentMethodID", "MethodName"
  FROM "PaymentMethod"
 WHERE "IsActive" = TRUE ORDER BY "PaymentMethodID";

-- F04: result of a given payment for its owner.
SELECT p."TransactionCode", p."Amount", p."Status", p."PaymentDate",
       p."ProcessedAt", r."OrderStatus"
  FROM "Payment" p
  JOIN "RentalOrder" r ON r."RentalOrderID" = p."RentalOrderID"
 WHERE p."PaymentID" = 3 AND r."CustomerID" = 1;

-- F05: history by customer with optional filters. Change values once in params:
-- order_id=NULL means all orders; payment_status=NULL means all statuses.
WITH params AS (
    SELECT 1::INT AS customer_id, NULL::INT AS order_id,
           NULL::VARCHAR(20) AS payment_status
)
SELECT p."PaymentID", p."TransactionCode", r."RentalOrderID",
       m."MethodName", p."Amount", p."Status", p."PaymentDate", p."ProcessedAt"
  FROM "Payment" p
  JOIN "RentalOrder" r ON r."RentalOrderID" = p."RentalOrderID"
  JOIN "PaymentMethod" m ON m."PaymentMethodID" = p."PaymentMethodID"
 CROSS JOIN params q
 WHERE r."CustomerID" = q.customer_id
   AND (q.order_id IS NULL OR r."RentalOrderID" = q.order_id)
   AND (q.payment_status IS NULL OR p."Status" = q.payment_status)
 ORDER BY p."PaymentDate" DESC, p."PaymentID" DESC;
