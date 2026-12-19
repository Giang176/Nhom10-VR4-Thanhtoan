"""Unit + integration: không gọi ra mạng, không dùng khóa merchant thật."""
import os
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs, urlencode
from app.vnpay import (GatewayConfig, amount_minor, canonical, signature, signed, valid_signature,
                       parse_callback, outcome, VN_TZ, SANDBOX_URL)
from app.db import Database
from app.service import PaymentService
from app.domain import BusinessError

AN={"role":"customer","customer_id":1}
BINH={"role":"customer","customer_id":2}
CASHIER={"role":"cashier"}
CFG=GatewayConfig("sandbox","TEST0001","unit-test-key-not-a-merchant","https://demo.example.invalid")

def callback(cfg,p,**kwargs):
    d={"vnp_TmnCode":cfg.tmn_code,"vnp_TxnRef":p["TxnRef"],
       "vnp_Amount":str(amount_minor(p["Amount"])),"vnp_ResponseCode":"00","vnp_TransactionStatus":"00",
       "vnp_TransactionNo":str(p["PaymentID"]+100000),"vnp_OrderInfo":"Thanh toan thue xe don "+str(p["RentalOrderID"])}
    d.update(kwargs)
    return signed(d,cfg.secret)

class TestVnpayProtocol(unittest.TestCase):
    def test_protocol_amount(self):
        self.assertEqual(amount_minor(200000),20000000)
        self.assertEqual(amount_minor("150000.50"),15000050)
        for amount in (0,-20,"1.001",10000000000):
            with self.subTest(amount=amount),self.assertRaises(ValueError):
                amount_minor(amount)
    def test_protocol_sorted_urlencoding(self):
        self.assertEqual(canonical({"vnp_Z":"A B:C","vnp_A":"100","vnp_SecureHash":"ignored","vnp_SecureHashType":"ignored"}),
                         "vnp_A=100&vnp_Z=A+B%3AC")
        payload={"vnp_A":"100","vnp_Z":"A B:C"}
        # Known HMAC-SHA512 independently generated via openssl for the literal canonical string.
        self.assertEqual(signature(payload,"test-secret"),
            "c1d8723819110e78355f9735205ea596d09cb343af1606f354566685e0f3a5820c0c6ab590134a4ffc10a5b216df75bb9fb1014fa7bf35922a631e4d11f7942e")
        self.assertTrue(valid_signature(signed(payload,"test-secret"),"test-secret"))
        self.assertFalse(valid_signature(signed(payload,"test-secret"),"different"))
    def test_protocol_duplicate_parameters(self):
        for query in ("vnp_Amount=1&vnp_Amount=2","foo=bar","vnp_TmnCode=%FF"):
            with self.subTest(query=query), self.assertRaises(ValueError):
                parse_callback(query)
    def test_protocol_url(self):
        now=datetime(2026,12,17,15,30,tzinfo=VN_TZ)
        p={**CFG.new_attempt("127.0.0.1",now),"Amount":180000,"RentalOrderID":5}
        url=CFG.payment_url(p)
        u=urlsplit(url); args=parse_callback(u.query)
        self.assertEqual(u.scheme+"://"+u.netloc+u.path,SANDBOX_URL)
        self.assertEqual(args["vnp_Amount"],"18000000")
        self.assertEqual(args["vnp_CreateDate"],"20261217153000")
        self.assertEqual(args["vnp_ExpireDate"],"20261217154500")
        self.assertEqual(args["vnp_BankCode"],"VNBANK")
        self.assertEqual(args["vnp_ReturnUrl"],"https://demo.example.invalid/vnpay/return")
        self.assertTrue(valid_signature(args,CFG.secret))
    def test_sandbox_requires_config(self):
        with patch.dict(os.environ,{"VR4_VNPAY_MODE":"sandbox"},clear=True):
            with self.assertRaises(ValueError): GatewayConfig.from_env()
        env={"VR4_VNPAY_MODE":"sandbox","VR4_VNPAY_TMN_CODE":"TEST0001","VR4_VNPAY_HASH_SECRET":"dummy",
             "VR4_PUBLIC_BASE_URL":"https://demo.example.invalid","VR4_DEMO_PASSWORD":"LongExample123"}
        with patch.dict(os.environ,env,clear=True):
            self.assertEqual(GatewayConfig.from_env().mode,"sandbox")
        with patch.dict(os.environ,{**env,"VR4_PUBLIC_BASE_URL":"http://localhost:8000"},clear=True):
            with self.assertRaises(ValueError): GatewayConfig.from_env()
    def test_nonfinal_states(self):
        for st in ("01","04","05","06","07","09"):
            self.assertIsNone(outcome({"vnp_ResponseCode":"99","vnp_TransactionStatus":st,"vnp_TransactionNo":"1"}))
        self.assertIsNone(outcome({"vnp_ResponseCode":"00","vnp_TransactionStatus":"00","vnp_TransactionNo":"0"}))

class TestVnpayService(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.db=Database(Path(t.name)/"test.sqlite")
        self.db.initialize_demo()
        self.s=PaymentService(self.db,CFG)
        self.pid=self.s.create(AN,3,2)
        self.p=self.s.detail(AN,self.pid)
    def test_ipn_success_and_metadata(self):
        self.assertEqual(self.p["Status"],"PENDING")
        self.assertEqual(self.s.process_ipn(callback(CFG,self.p)),"00")
        updated=self.s.detail(AN,self.pid)
        self.assertEqual((updated["Status"],updated["OrderStatus"]),("SUCCESS","PAID"))
        self.assertEqual(updated["ResponseCode"],"00")
        self.assertEqual(updated["TransactionStatus"],"00")
        self.assertIsNotNone(updated["GatewayTransactionNo"])
    def test_ipn_error_paths_do_not_modify(self):
        valid=callback(CFG,self.p)
        altered={**valid,"vnp_Amount":"10"}
        cases=[(altered,"97"),(callback(CFG,self.p,vnp_TmnCode="OTHER001"),"97"),
               (callback(CFG,self.p,vnp_Amount="100"),"04"),
               (callback(CFG,self.p,vnp_TxnRef="A"*32),"01"),
               (callback(CFG,self.p,vnp_ResponseCode="99",vnp_TransactionStatus="01"),"99"),
               (callback(CFG,self.p,vnp_ResponseCode="00",vnp_TransactionStatus="00",vnp_TransactionNo="0"),"99")]
        for params,expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(self.s.process_ipn(params),expected)
                self.assertEqual(self.s.detail(AN,self.pid)["Status"],"PENDING")
    def test_ipn_replay_is_idempotent(self):
        params=callback(CFG,self.p)
        self.assertEqual(self.s.process_ipn(params),"00")
        first=self.s.detail(AN,self.pid)
        self.assertEqual(self.s.process_ipn(params),"02")
        self.assertEqual(self.s.detail(AN,self.pid),first)
    def test_ipn_return_only_read(self):
        p=self.s.return_payment(AN,callback(CFG,self.p))
        self.assertEqual((p["Status"],p["OrderStatus"]),("PENDING","WAITING_PAYMENT"))
        self.assertIsNone(self.s.return_payment(None,callback(CFG,self.p)))
        with self.assertRaises(BusinessError):
            self.s.return_payment(BINH,callback(CFG,self.p))
    def test_ipn_failed_then_retry(self):
        old=callback(CFG,self.p,vnp_ResponseCode="24",vnp_TransactionStatus="02",vnp_TransactionNo="0")
        self.assertEqual(self.s.process_ipn(old),"00")
        self.assertEqual(self.s.detail(AN,self.pid)["Status"],"FAILED")
        self.assertEqual(self.s.detail(AN,self.pid)["OrderStatus"],"WAITING_PAYMENT")
        pid2=self.s.create(AN,3,2)
        p2=self.s.detail(AN,pid2)
        self.assertNotEqual(p2["TxnRef"],self.p["TxnRef"])
        self.assertEqual(self.s.process_ipn(callback(CFG,p2)),"00")
        self.assertEqual(self.s.process_ipn(old),"02")
        self.assertEqual([x["Status"] for x in self.s.history(AN,3)],["SUCCESS","FAILED","FAILED"])
    def test_cash_and_online_mutually_exclusive(self):
        with self.assertRaises(BusinessError): self.s.create(AN,3,1)
        with self.assertRaises(BusinessError): self.s.confirm(CASHIER,self.pid,"SUCCESS")
        self.assertEqual(self.s.detail(AN,self.pid)["Status"],"PENDING")
    def test_sandbox_cannot_confirm_legacy_transfers(self):
        with self.assertRaises(BusinessError):
            self.s.confirm(CASHIER,2,"SUCCESS")
        with self.assertRaises(BusinessError):
            self.s.confirm(CASHIER,2,"FAILED")
        self.assertEqual(self.s.detail(BINH,2)["Status"],"PENDING")
    def test_concurrent_ipn_only_one_applies(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(self.s.process_ipn,[callback(CFG,self.p)]*2))
        self.assertCountEqual(results,["00","02"])
    def test_gateway_transaction_reference_unique(self):
        second=self.s.create(BINH,5,2)
        p2=self.s.detail(BINH,second)
        self.assertEqual(self.s.process_ipn(callback(CFG,self.p,vnp_TransactionNo="123")),"00")
        self.assertEqual(self.s.process_ipn(callback(CFG,p2,vnp_TransactionNo="123")),"99")
        self.assertEqual(self.s.detail(BINH,second)["Status"],"PENDING")
    def test_old_mock_cannot_confirm_sandbox(self):
        mock=GatewayConfig()
        mock_params=callback(mock,self.p)
        self.assertEqual(self.s.process_ipn(mock_params),"97")
        self.assertEqual(PaymentService(self.db,mock).process_ipn(mock_params),"99")
    def test_transaction_rolls_back_if_metadata_fails(self):
        with self.db.connect(write=True) as cx:
            cx.execute('''CREATE TRIGGER gateway_abort BEFORE UPDATE ON "PaymentGateway"
                       BEGIN SELECT RAISE(ABORT, 'simulated error'); END''')
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.process_ipn(callback(CFG,self.p))
        p=self.s.detail(AN,self.pid)
        self.assertEqual((p["Status"],p["OrderStatus"]),("PENDING","WAITING_PAYMENT"))
        self.assertIsNone(p["ResponseCode"])
    def test_migration_keeps_old_rows(self):
        # Recreate legacy DB: current schema's original 4 tables only.
        with self.db.connect(write=True) as cx:
            cx.execute('DROP TABLE "PaymentGateway"')
        self.db.initialize_demo()
        with self.db.connect() as cx:
            self.assertEqual(cx.one('SELECT COUNT(*) AS n FROM "Payment"')["n"],4)
            self.assertEqual(cx.one('SELECT COUNT(*) AS n FROM "PaymentGateway"')["n"],0)
