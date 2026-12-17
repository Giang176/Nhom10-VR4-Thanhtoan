BEGIN;

-- Basic counts: 3 customers, 5 orders, 2 methods, 3 payments.
SELECT (SELECT COUNT(*) FROM "Customer") AS customers,
       (SELECT COUNT(*) FROM "RentalOrder") AS rental_orders,
       (SELECT COUNT(*) FROM "PaymentMethod") AS methods,
       (SELECT COUNT(*) FROM "Payment") AS payments;

DO $$
DECLARE
    v_ok BOOLEAN;
    v_new_id INT;
BEGIN
    -- TC01: Customer must have a name.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "Customer" ("FullName") VALUES (NULL);
    EXCEPTION WHEN not_null_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC01 PASS: null customer name rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC01 FAILED'; END IF;

    -- TC02: RentalOrder total amount must be greater than zero.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "RentalOrder" ("CustomerID", "VehicleInfo", "TotalAmount", "OrderDate")
        VALUES (1, 'Test', 0, CURRENT_TIMESTAMP);
    EXCEPTION WHEN check_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC02 PASS: zero total amount rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC02 FAILED'; END IF;

    -- TC03: RentalOrder status must be in the allowed list.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "RentalOrder" ("CustomerID", "VehicleInfo", "TotalAmount", "OrderDate", "OrderStatus")
        VALUES (1, 'Test', 100000, CURRENT_TIMESTAMP, 'INVALID');
    EXCEPTION WHEN check_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC03 PASS: invalid order status rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC03 FAILED'; END IF;

    -- TC04: Only the two defined payment methods are allowed.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "PaymentMethod" ("MethodName", "IsActive") VALUES ('Ví điện tử', TRUE);
    EXCEPTION WHEN check_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC04 PASS: invalid payment method rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC04 FAILED'; END IF;

    -- TC05: Payment amount must be positive.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "Payment" ("RentalOrderID", "PaymentMethodID", "Amount",
                              "Status", "TransactionCode")
        VALUES (3, 1, -100, 'PENDING', 'TXN-NEGATIVE');
    EXCEPTION WHEN check_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC05 PASS: negative amount rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC05 FAILED'; END IF;

    -- TC06: Reject unknown customer foreign key.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "RentalOrder" ("CustomerID", "VehicleInfo", "TotalAmount", "OrderDate")
        VALUES (999, 'Invalid', 50000, CURRENT_TIMESTAMP);
    EXCEPTION WHEN foreign_key_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC06 PASS: unknown customer rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC06 FAILED'; END IF;

    -- TC07: Reject duplicate transaction code.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "Payment" ("RentalOrderID", "PaymentMethodID", "Amount",
                               "ProcessedAt", "Status", "TransactionCode")
        VALUES (3, 1, 200000, CURRENT_TIMESTAMP, 'FAILED', 'TXN-000001');
    EXCEPTION WHEN unique_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC07 PASS: duplicate code rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC07 FAILED'; END IF;

    -- TC08: Unknown payment status.
    v_ok := FALSE;
    BEGIN
        INSERT INTO "Payment" ("RentalOrderID", "PaymentMethodID", "Amount",
                               "Status", "TransactionCode")
        VALUES (3, 1, 200000, 'OTHER', 'TXN-INVALID');
    EXCEPTION WHEN check_violation THEN
        v_ok := TRUE; RAISE NOTICE 'TC08 PASS: invalid status rejected';
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC08 FAILED'; END IF;

    -- TC09: Paid order cannot be paid again.
    v_ok := FALSE;
    BEGIN
        PERFORM "CreatePayment"(1, 1, 2);
    EXCEPTION WHEN OTHERS THEN
        v_ok := TRUE; RAISE NOTICE 'TC09 PASS: paid order rejected (%)', SQLERRM;
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC09 FAILED'; END IF;

    -- TC10: Canceled order cannot be paid.
    v_ok := FALSE;
    BEGIN
        PERFORM "CreatePayment"(3, 4, 1);
    EXCEPTION WHEN OTHERS THEN
        v_ok := TRUE; RAISE NOTICE 'TC10 PASS: canceled order rejected (%)', SQLERRM;
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC10 FAILED'; END IF;

    -- TC11: An order with PENDING payment cannot create another one.
    v_ok := FALSE;
    BEGIN
        PERFORM "CreatePayment"(2, 2, 1);
    EXCEPTION WHEN OTHERS THEN
        v_ok := TRUE; RAISE NOTICE 'TC11 PASS: second pending payment rejected (%)', SQLERRM;
    END;
    IF NOT v_ok THEN RAISE EXCEPTION 'TC11 FAILED'; END IF;

    -- TC12: Order 3 has FAILED and is eligible for retry.
    v_new_id := "CreatePayment"(1, 3, 2);
    IF (SELECT "Status" FROM "Payment" WHERE "PaymentID" = v_new_id) <> 'PENDING'
    THEN RAISE EXCEPTION 'TC12 FAILED'; END IF;
    RAISE NOTICE 'TC12 PASS: retry created payment %', v_new_id;

    -- TC13: Confirm SUCCESS updates both payment and order atomically.
    PERFORM "ConfirmPayment"(v_new_id, TRUE);
    IF (SELECT "OrderStatus" FROM "RentalOrder" WHERE "RentalOrderID" = 3) <> 'PAID'
       OR (SELECT "Status" FROM "Payment" WHERE "PaymentID" = v_new_id) <> 'SUCCESS'
    THEN RAISE EXCEPTION 'TC13 FAILED'; END IF;
    RAISE NOTICE 'TC13 PASS: payment SUCCESS and order PAID';
END;
$$;

-- Undo the sample retry/confirmation; original seed rows remain unchanged.
ROLLBACK;
