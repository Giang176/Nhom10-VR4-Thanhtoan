"""Các ca nghiệm thu tự động qua HTTP và SQLite, không gọi mạng/bank thật."""
import http.client
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlencode
from unittest.mock import patch

from app.db import Database
from app.server import make_server
from app.vnpay import GatewayConfig


class CashAcceptance(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict("os.environ", {"VR4_DEMO_PASSWORD": "demo123"})
        env.start()
        self.addCleanup(env.stop)
        self.db = Database(Path(self.tmp.name) / "uat.sqlite3")
        self.server = make_server(self.db, port=0, gateway=GatewayConfig())
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def http(self, path, fields=None, cookie=None):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        headers = {"Cookie": cookie} if cookie else {}
        if fields is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        try:
            c.request("GET" if fields is None else "POST", path,
                      None if fields is None else urlencode(fields), headers)
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read().decode("utf8")
        finally:
            c.close()

    def login(self, user):
        status, h, _ = self.http("/login", {"username": user, "password": "demo123"})
        self.assertEqual(status, 303)
        cookie = h["Set-Cookie"].split(";")[0]
        home = "/cashier" if user == "thungan" else "/orders"
        status, _, body = self.http(home, cookie=cookie)
        self.assertEqual(status, 200)
        return cookie, re.search(r'name="csrf" value="([^"]+)"', body)[1]

    def cash(self, cookie, token, order=3):
        code, headers, _ = self.http(f"/orders/{order}/pay",
            {"csrf": token, "method_id": "1", "amount": "1"}, cookie)
        self.assertEqual(code, 303)
        return headers["Location"]

    def test_uat_cash_success_and_refresh(self):
        cookie, token = self.login("an")
        url = self.cash(cookie, token)
        status, _, body = self.http(url, cookie=cookie)
        self.assertEqual(status, 200)
        self.assertIn("200.000", body)
        self.assertIn("Làm mới trạng thái", body)
        self.assertIn("PENDING", body)
        cashier, ct = self.login("thungan")
        self.assertIn("Tiền mặt chờ thu ngân", self.http("/cashier", cookie=cashier)[2])
        self.assertEqual(303, self.http(url+"/confirm", {"csrf":ct, "result":"SUCCESS"}, cashier)[0])
        body = self.http(url, cookie=cookie)[2]
        self.assertIn("SUCCESS", body)
        self.assertIn("PAID", body)
        with self.db.connect() as cx:
            self.assertEqual("PAID", cx.one('SELECT "OrderStatus" FROM "RentalOrder" WHERE "RentalOrderID"=3')["OrderStatus"])
        self.assertEqual(409, self.http(url+"/confirm", {"csrf":ct, "result":"SUCCESS"}, cashier)[0])

    def test_uat_cash_failed_retry(self):
        cookie, token = self.login("an")
        url = self.cash(cookie, token)
        cashier, ct = self.login("thungan")
        self.assertEqual(303, self.http(url+"/confirm", {"csrf":ct,"result":"FAILED"}, cashier)[0])
        body = self.http(url, cookie=cookie)[2]
        self.assertIn("FAILED", body)
        self.assertIn("WAITING_PAYMENT", body)
        self.assertIn("Kiểm tra và thanh toán lại", body)
        new = self.cash(cookie, token)
        self.assertNotEqual(url,new)
        body = self.http("/history?order_id=3&status=FAILED", cookie=cookie)[2]
        self.assertIn(url,body)
        self.assertNotIn(new,body)

    def test_uat_disabled_order_reasons(self):
        an, t = self.login("an")
        self.assertIn("Đơn đã thanh toán", self.http("/orders/1",cookie=an)[2])
        self.assertEqual(409,self.http("/orders/1/pay",{"csrf":t,"method_id":"1"},an)[0])
        cuong,t2 = self.login("cuong")
        self.assertIn("Đơn đã hủy",self.http("/orders/4",cookie=cuong)[2])
        self.assertEqual(409,self.http("/orders/4/pay",{"csrf":t2,"method_id":"1"},cuong)[0])
        self.cash(an,t)
        self.assertIn("Đơn đang có giao dịch chờ xử lý",self.http("/orders/3",cookie=an)[2])
        self.assertEqual(409,self.http("/orders/3/pay",{"csrf":t,"method_id":"2"},an)[0])

    def test_uat_cashier_queue_and_permission(self):
        an,t = self.login("an")
        payment = self.cash(an,t)
        cashier,_ = self.login("thungan")
        body = self.http("/cashier",cookie=cashier)[2]
        self.assertIn("Tiền mặt chờ thu ngân",body)
        self.assertIn("Chuyển khoản trực tuyến",body)
        self.assertIn("Chuyển khoản mô phỏng cũ",body)
        self.assertIn(payment,body)
        self.assertEqual(403,self.http(payment+"/confirm",{"csrf":t,"result":"SUCCESS"},an)[0])
        self.assertEqual(403,self.http("/cashier",cookie=an)[0])

    def test_uat_history_scope_and_empty(self):
        an,_=self.login("an")
        body=self.http("/history?order_id=2",cookie=an)[2]
        self.assertIn("Không có giao dịch phù hợp",body)
        self.assertNotIn("TXN-000002",body)
        cashier,_=self.login("thungan")
        self.assertIn("TXN-000002",self.http("/history?order_id=2&status=PENDING",cookie=cashier)[2])
        self.assertEqual(400,self.http("/history?status=INVALID",cookie=an)[0])
        self.assertEqual(404,self.http("/payments/2",cookie=an)[0])

    def test_uat_cash_csrf_invalid(self):
        an,t=self.login("an")
        url=self.cash(an,t)
        cashier,_=self.login("thungan")
        self.assertEqual(403,self.http(url+"/confirm",{"csrf":"wrong","result":"SUCCESS"},cashier)[0])
        self.assertIn("PENDING",self.http(url,cookie=an)[2])
