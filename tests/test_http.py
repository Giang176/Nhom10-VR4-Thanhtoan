import http.client
import re
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode
from app.db import Database
from app.server import make_server
from unittest.mock import patch

class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=TemporaryDirectory()
        cls.patcher=patch.dict("os.environ",{"VR4_DEMO_PASSWORD":"demo123"})
        cls.patcher.start()
        cls.server=make_server(Database(Path(cls.tmp.name)/"http.sqlite"), port=0)
        cls.thread=Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.tmp.cleanup()
        cls.patcher.stop()
    def request(self,path,fields=None,cookie=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        headers={"Content-Type":"application/x-www-form-urlencoded"} if fields is not None else {}
        if cookie: headers["Cookie"]=cookie
        c.request("POST" if fields is not None else "GET",path,urlencode(fields) if fields is not None else None,headers)
        r=c.getresponse(); data=r.read().decode("utf8"); result=r.status,dict(r.getheaders()),data
        c.close()
        return result
    def login(self,username):
        status,h,_=self.request("/login",{"username":username,"password":"demo123"})
        self.assertEqual(status,303)
        cookie=h["Set-Cookie"].split(";")[0]
        home="/cashier" if username=="thungan" else "/orders"
        status,h,body=self.request(home,cookie=cookie)
        self.assertEqual(status,200)
        csrf=re.search(r'name="csrf" value="([^"]+)"',body)[1]
        return cookie,csrf
    def test_login_and_unauthorized(self):
        self.assertEqual(self.request("/orders")[0],303)
        self.assertEqual(self.request("/login",{"username":"an","password":"wrong"})[0],401)
        self.assertIn("Đăng nhập",self.request("/login")[2])
    def test_role_and_csrf(self):
        cookie,token=self.login("an")
        self.assertEqual(self.request("/orders/5",cookie=cookie)[0],404)
        self.assertEqual(self.request("/payments/2",cookie=cookie)[0],404)
        self.assertEqual(self.request("/cashier",cookie=cookie)[0],403)
        self.assertEqual(self.request("/orders/3/pay",{"method_id":"1"},cookie)[0],403)
        self.assertEqual(self.request("/payments/2/confirm",{"csrf":token,"result":"SUCCESS"},cookie)[0],403)
        self.assertEqual(self.request("/orders/3/pay",{"csrf":token},cookie)[0],400)
    def test_end_to_end(self):
        cookie,token=self.login("binh")
        self.assertIn("Yamaha Janus",self.request("/orders/5",cookie=cookie)[2])
        status,headers,_=self.request("/orders/5/pay",{"csrf":token,"method_id":"1","amount":"1","customer_id":"1"},cookie)
        self.assertEqual(status,303)
        url=headers["Location"]
        self.assertIn("180.000",self.request(url,cookie=cookie)[2])
        self.assertIn("PENDING",self.request(url,cookie=cookie)[2])
        cashier,ctoken=self.login("thungan")
        self.assertIn("Xác nhận thành công",self.request(url,cookie=cashier)[2])
        status,_,_=self.request(url+"/confirm",{"csrf":ctoken,"result":"SUCCESS"},cashier)
        self.assertEqual(status,303)
        self.assertIn("SUCCESS",self.request(url,cookie=cookie)[2])
        self.assertIn("PAID",self.request(url,cookie=cookie)[2])
        self.assertIn("180.000",self.request("/history?order_id=5&status=SUCCESS",cookie=cookie)[2])
        self.assertEqual(self.request("/logout",{"csrf":token},cookie)[0],303)
        self.assertEqual(self.request("/orders",cookie=cookie)[0],303)
