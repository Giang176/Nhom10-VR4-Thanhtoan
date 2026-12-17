"""Chạy lại ý nghĩa TC01–TC08 bằng schema tương thích SQLite."""
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app.db import Database

class TestMidtermConstraints(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db=Database(Path(temp.name)/"constraints.sqlite")
        self.db.initialize_demo()

    def rejected(self,sql,params=()):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db.connect(write=True) as c:
                c.execute(sql,params)

    def test_tc01_null_customer_name(self):
        self.rejected('INSERT INTO "Customer" ("FullName") VALUES (NULL)')
    def test_tc02_zero_total_amount(self):
        self.rejected('INSERT INTO "RentalOrder" ("CustomerID","VehicleInfo","TotalAmount","OrderDate") VALUES (1,?,0,CURRENT_TIMESTAMP)',("Test",))
    def test_tc03_invalid_order_status(self):
        self.rejected('INSERT INTO "RentalOrder" ("CustomerID","VehicleInfo","TotalAmount","OrderDate","OrderStatus") VALUES (1,?,1,CURRENT_TIMESTAMP,?)',("Test","INVALID"))
    def test_tc04_invalid_method_name(self):
        self.rejected('INSERT INTO "PaymentMethod" ("MethodName") VALUES (?)',("Ví điện tử",))
    def test_tc05_negative_payment(self):
        self.rejected('INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","TransactionCode") VALUES (3,1,-100,?)',("TEST-NEGATIVE",))
    def test_tc06_unknown_customer_fk(self):
        self.rejected('INSERT INTO "RentalOrder" ("CustomerID","VehicleInfo","TotalAmount","OrderDate") VALUES (999,?,1,CURRENT_TIMESTAMP)',("Test",))
    def test_tc07_duplicate_code(self):
        self.rejected('INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","ProcessedAt","Status","TransactionCode") VALUES (3,1,200000,CURRENT_TIMESTAMP,?,?)',("FAILED","TXN-000001"))
    def test_tc08_invalid_payment_status(self):
        self.rejected('INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","Status","TransactionCode") VALUES (3,1,200000,?,?)',("OTHER","TEST-INVALID"))
