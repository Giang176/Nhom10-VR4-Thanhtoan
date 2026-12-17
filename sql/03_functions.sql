BEGIN;
CREATE OR REPLACE FUNCTION "CreatePayment"(
    p_customer_id INT, p_order_id INT, p_method_id INT
) RETURNS INT
LANGUAGE plpgsql
AS $$
DECLARE
    v_owner_id INT;
    v_total NUMERIC(12,2);
    v_order_status VARCHAR(20);
    v_method_active BOOLEAN;
    v_payment_id INT;
BEGIN
    SELECT "CustomerID", "TotalAmount", "OrderStatus"
      INTO v_owner_id, v_total, v_order_status
      FROM "RentalOrder"
     WHERE "RentalOrderID" = p_order_id
       FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Rental order % does not exist', p_order_id;
    END IF;
    IF v_owner_id <> p_customer_id THEN
        RAISE EXCEPTION 'Customer cannot pay another customer''s order';
    END IF;
    IF v_order_status <> 'WAITING_PAYMENT' OR v_total <= 0 THEN
        RAISE EXCEPTION 'Rental order is not eligible for payment';
    END IF;

    SELECT "IsActive" INTO v_method_active
      FROM "PaymentMethod" WHERE "PaymentMethodID" = p_method_id FOR SHARE;
    IF NOT FOUND OR v_method_active IS DISTINCT FROM TRUE THEN
        RAISE EXCEPTION 'Payment method is missing or inactive';
    END IF;
    IF EXISTS (
        SELECT 1 FROM "Payment"
         WHERE "RentalOrderID" = p_order_id
           AND "Status" IN ('PENDING', 'SUCCESS')
    ) THEN
        RAISE EXCEPTION 'Order already has a pending or successful payment';
    END IF;

    v_payment_id := nextval(pg_get_serial_sequence('"Payment"', 'PaymentID'));
    INSERT INTO "Payment"
        ("PaymentID", "RentalOrderID", "PaymentMethodID", "Amount", "Status", "TransactionCode")
    VALUES
        (v_payment_id, p_order_id, p_method_id, v_total,
         'PENDING', 'TXN-' || LPAD(v_payment_id::TEXT, GREATEST(6, LENGTH(v_payment_id::TEXT)), '0'));
    RETURN v_payment_id;
END;
$$;

-- Both the payment result and order status are updated in one transaction.
-- For a FAILED result, the order stays WAITING_PAYMENT and can be retried.
CREATE OR REPLACE FUNCTION "ConfirmPayment"(
    p_payment_id INT, p_success BOOLEAN
) RETURNS VOID
LANGUAGE plpgsql
AS $$
DECLARE
    v_order_id INT;
    v_payment_status VARCHAR(20);
    v_order_status VARCHAR(20);
BEGIN
    IF p_success IS NULL THEN RAISE EXCEPTION 'Result is required'; END IF;
    SELECT "RentalOrderID" INTO v_order_id
      FROM "Payment" WHERE "PaymentID" = p_payment_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Payment % does not exist', p_payment_id;
    END IF;

    -- Lock in the same order as CreatePayment to avoid conflicting lock order.
    SELECT "OrderStatus" INTO v_order_status
      FROM "RentalOrder" WHERE "RentalOrderID" = v_order_id FOR UPDATE;
    SELECT "Status" INTO v_payment_status
      FROM "Payment" WHERE "PaymentID" = p_payment_id FOR UPDATE;

    IF v_order_status <> 'WAITING_PAYMENT' OR v_payment_status <> 'PENDING' THEN
        RAISE EXCEPTION 'Only pending payments of waiting orders may be confirmed';
    END IF;

    UPDATE "Payment"
       SET "Status" = CASE WHEN p_success THEN 'SUCCESS' ELSE 'FAILED' END,
           "ProcessedAt" = CURRENT_TIMESTAMP
     WHERE "PaymentID" = p_payment_id;
    IF p_success THEN
        UPDATE "RentalOrder"
           SET "OrderStatus" = 'PAID'
         WHERE "RentalOrderID" = v_order_id;
    END IF;
END;
$$;
COMMIT;
