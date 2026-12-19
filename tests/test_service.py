import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from app.db import Database
from app.service import PaymentService
from app.domain import BusinessError

AN={"role":"customer","customer_id":1}
BINH={"role":"customer","customer_id":2}
CUONG={"role":"customer","customer_id":3}
CASHIER={"role":"cashier"}

class TestService(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Database(Path(self.tmp.name)/"test.sqlite")
        self.db.initialize_demo()
        self.s=PaymentService(self.db)

    def test_f01_order_and_latest(self):
        orders=self.s.orders(AN)
        self.assertEqual([r["RentalOrderID"] for r in orders],[1,3])
        order,latest=self.s.order(AN,3)
        self.assertEqual(order["TotalAmount"],200000)
        self.assertEqual(latest["Status"],"FAILED")
        self.assertTrue(order["CanPay"])
    def test_f01_no_transaction(self):
        order,latest=self.s.order(BINH,5)
        self.assertIsNone(latest)
    def test_f01_access_other_customer(self):
        with self.assertRaises(BusinessError): self.s.order(AN,5)
        with self.assertRaises(BusinessError): self.s.order(AN,999)
    def test_f02_active_methods(self):
        self.assertEqual([m["MethodName"] for m in self.s.methods(AN)],["Tiền mặt","Chuyển khoản"])
        with self.db.connect(write=True) as c:
            c.execute('UPDATE "PaymentMethod" SET "IsActive"=FALSE WHERE "PaymentMethodID"=2')
        self.assertEqual(len(self.s.methods(AN)),1)
        with self.assertRaises(BusinessError): self.s.create(AN,3,2)
        with self.assertRaises(BusinessError): self.s.create(AN,3,999)
    def test_f03_create_pending_full_amount(self):
        pid=self.s.create(BINH,5,1)
        p=self.s.detail(BINH,pid)
        self.assertEqual((p["Amount"],p["Status"],p["OrderStatus"]),(180000,"PENDING","WAITING_PAYMENT"))
        self.assertIsNone(p["ProcessedAt"])
        self.assertIsNotNone(p["PaymentDate"])
        self.assertTrue(p["TransactionCode"].startswith("TXN-"))
    def test_f03_paid_cancelled_pending_rejected(self):
        for actor,oid in [(AN,1),(CUONG,4),(BINH,2)]:
            with self.subTest(oid=oid), self.assertRaises(BusinessError): self.s.create(actor,oid,1)
    def test_f03_wrong_owner_denied(self):
        with self.assertRaises(BusinessError): self.s.create(AN,5,1)
    def test_f03_retry_after_failure(self):
        pid=self.s.create(AN,3,2)
        self.assertNotEqual(pid,3)
        rows=self.s.history(AN,3)
        self.assertEqual([r["Status"] for r in rows],["PENDING","FAILED"])
        self.assertEqual(len({r["TransactionCode"] for r in rows}),2)
    def test_f03_concurrent_double_submit(self):
        def create():
            try:
                return self.s.create(BINH,5,1)
            except BusinessError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            values=list(pool.map(lambda _:create(), range(2)))
        self.assertEqual(sum(v is not None for v in values),1)
        self.assertEqual(len(self.s.history(BINH,5)),1)
    def test_mock_callback_cannot_finalize_qr(self):
        from tests.test_vnpay import callback
        pid=self.s.create(AN,3,2)
        p=self.s.detail(AN,pid)
        self.assertEqual(self.s.process_ipn(callback(self.s.gateway,p)),"99")
        self.assertEqual(self.s.detail(AN,pid)["Status"],"PENDING")
        with self.assertRaises(BusinessError):
            self.s.confirm(AN,pid,"SUCCESS")
        with self.assertRaises(BusinessError):
            self.s.confirm(CASHIER,pid,"CANCEL")
        self.assertEqual(self.s.detail(AN,pid)["OrderStatus"],"WAITING_PAYMENT")

    def test_qr_concurrent_cashiers(self):
        pid=self.s.create(AN,3,2)
        def confirm(val):
            try:
                self.s.confirm(CASHIER,pid,val)
                return val
            except BusinessError as exc:
                self.assertEqual(exc.status,409)
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(confirm,["SUCCESS","FAILED"]))
        payment=self.s.detail(AN,pid)
        self.assertCountEqual(results,[payment["Status"],None])
        self.assertEqual(payment["OrderStatus"],"PAID" if payment["Status"]=="SUCCESS" else "WAITING_PAYMENT")
        self.assertIsNotNone(payment["ProcessedAt"])
        self.assertIsNone(payment["ResponseCode"])

    def test_qr_amount_changed_no_success(self):
        pid=self.s.create(AN,3,2)
        with self.db.connect(write=True) as cx:
            cx.execute('UPDATE "RentalOrder" SET "TotalAmount"=123456 WHERE "RentalOrderID"=3')
        with self.assertRaises(BusinessError):
            self.s.confirm(CASHIER,pid,"SUCCESS")
        self.assertIsNone(self.s.detail(AN,pid)["ProcessedAt"])
        self.s.confirm(CASHIER,pid,"FAILED")
        self.assertEqual(self.s.detail(AN,pid)["OrderStatus"],"WAITING_PAYMENT")

    def test_f04_confirm_success(self):
        pid=self.s.create(AN,3,1)
        self.s.confirm(CASHIER,pid,"SUCCESS")
        p=self.s.detail(AN,pid)
        self.assertEqual((p["Status"],p["OrderStatus"]),("SUCCESS","PAID"))
        self.assertIsNotNone(p["ProcessedAt"])
        with self.assertRaises(BusinessError): self.s.confirm(CASHIER,pid,"FAILED")
        with self.assertRaises(BusinessError): self.s.create(AN,3,1)
    def test_f04_failure_retry_and_preserve(self):
        self.s.confirm(CASHIER,2,"FAILED")
        self.assertEqual(self.s.detail(BINH,2)["OrderStatus"],"WAITING_PAYMENT")
        self.assertEqual(self.s.detail(BINH,2)["Status"],"FAILED")
        self.assertIsNotNone(self.s.detail(BINH,2)["ProcessedAt"])
        pid=self.s.create(BINH,2,2)
        self.assertEqual(self.s.detail(BINH,pid)["Status"],"PENDING")
        self.assertEqual(len(self.s.history(BINH,2)),2)
    def test_f04_transaction_rolls_back(self):
        # Ép cập nhật trạng thái đơn thất bại; Payment phải vẫn PENDING.
        pid=self.s.create(AN,3,1)
        with self.db.connect(write=True) as cx:
            cx.execute("""CREATE TRIGGER fail_update BEFORE UPDATE ON "RentalOrder"
            BEGIN SELECT RAISE(ABORT,'simulated error'); END""")
        with self.assertRaises(sqlite3.IntegrityError): self.s.confirm(CASHIER,pid,"SUCCESS")
        p=self.s.detail(AN,pid)
        self.assertEqual((p["Status"],p["OrderStatus"],p["ProcessedAt"]),("PENDING","WAITING_PAYMENT",None))
    def test_f04_customer_cannot_confirm_or_read_others(self):
        with self.assertRaises(BusinessError): self.s.confirm(BINH,2,"SUCCESS")
        with self.assertRaises(BusinessError): self.s.detail(AN,2)
        with self.assertRaises(BusinessError): self.s.confirm(CASHIER,999,"SUCCESS")
    def test_f05_scope_filters_and_order(self):
        pid=self.s.create(AN,3,1)
        self.assertEqual([p["PaymentID"] for p in self.s.history(AN)],[pid,3,1])
        self.assertEqual([p["PaymentID"] for p in self.s.history(AN,3,"FAILED")],[3])
        self.assertEqual(self.s.history(AN,2),[])
        self.assertEqual(self.s.history(CUONG),[])
        with self.assertRaises(BusinessError): self.s.history(AN,status="OTHER")
    def test_f05_equal_timestamp_tiebreaker(self):
        pid=self.s.create(AN,3,1)
        with self.db.connect(write=True) as cx:
            cx.execute('UPDATE "Payment" SET "PaymentDate"=? WHERE "PaymentID" IN (3,?)',
                       ("2026-10-03 08:35:00",pid))
        self.assertEqual([p["PaymentID"] for p in self.s.history(AN,3)],[pid,3])
    def test_db_partial_unique(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db.connect(write=True) as c:
                c.execute('INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","TransactionCode") VALUES (2,1,250000,?)',("DUP",))
    def test_db_processed_at_constraint(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db.connect(write=True) as c:
                c.execute('INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","Status","TransactionCode") VALUES (5,1,180000,?,?)',("SUCCESS","BAD"))
    def test_db_seed_idempotent(self):
        self.db.initialize_demo()
        self.assertEqual(len(self.s.history(CASHIER)),3)
