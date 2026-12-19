import unittest
import http.client
import json
import re
from threading import Thread
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode, urlsplit
from html import unescape
from unittest.mock import patch
from app.db import Database
from app.server import make_server
from app.vnpay import GatewayConfig, parse_callback, valid_signature
from tests.test_vnpay import CFG, callback

class TestVnpayHTTP(unittest.TestCase):
    def start(self, cfg):
        temp=TemporaryDirectory(); self.addCleanup(temp.cleanup)
        patcher=patch.dict("os.environ",{"VR4_DEMO_PASSWORD":"demo123"})
        patcher.start(); self.addCleanup(patcher.stop)
        server=make_server(Database(Path(temp.name)/"db.sqlite"),port=0,gateway=cfg)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join()))
        self.server=server
    def request(self,path,fields=None,cookie=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        headers={"Content-Type":"application/x-www-form-urlencoded"} if fields is not None else {}
        if cookie: headers["Cookie"]=cookie
        c.request("POST" if fields is not None else "GET",path,urlencode(fields) if fields is not None else None,headers)
        r=c.getresponse(); result=r.status,dict(r.getheaders()),r.read().decode()
        c.close();return result
    def login(self,name):
        status,h,_=self.request("/login",{"username":name,"password":"demo123"})
        self.assertEqual(status,303)
        cookie=h["Set-Cookie"].split(";")[0]
        status,_,body=self.request("/orders" if name!="thungan" else "/cashier",cookie=cookie)
        self.assertEqual(status,200)
        return cookie,re.search(r'name="csrf" value="([^"]+)"',body)[1],h
    def create(self,cookie,csrf,order=3):
        status,h,_=self.request(f"/orders/{order}/pay",{"csrf":csrf,"method_id":"2"},cookie)
        self.assertEqual(status,303)
        return h["Location"]
    def test_mock_qr_only_cashier_decides(self):
        self.start(GatewayConfig())
        cookie,csrf,_=self.login("an")
        cashier,ct,_=self.login("thungan")
        for result in ("FAILED","SUCCESS"):
            loc=self.create(cookie,csrf)
            body=self.request(loc,cookie=cookie)[2]
            link=re.search(r'href="(/vnpay/mock/\d+)"',body)[1]
            self.assertNotIn("/confirm",body)
            self.assertNotIn("IPN",body)
            self.assertIn('title="PENDING"',body)
            status,_,qr=self.request(link,cookie=cookie)
            self.assertEqual(status,200)
            self.assertIn("QR DEMO · KHÔNG CHUYỂN TIỀN THẬT",qr)
            self.assertIn("Làm mới trạng thái",qr)
            self.assertNotIn('name="decision"',qr)
            self.assertNotIn('name="result"',qr)
            self.assertNotIn('/confirm',qr)
            for val in ("SUCCESS","FAILED","CANCEL"):
                self.assertEqual(self.request(link,{"csrf":csrf,"decision":val},cookie)[0],403)
            self.assertEqual(self.request(loc+"/confirm",{"csrf":csrf,"result":result,"role":"cashier"},cookie)[0],403)
            self.assertEqual(self.request(loc+"/confirm",{"csrf":"wrong","result":result},cashier)[0],403)
            self.assertIn(loc,self.request("/cashier",cookie=cashier)[2])
            body=self.request(loc,cookie=cashier)[2]
            self.assertIn('title="PENDING"',body)
            self.assertIn("Xác nhận thành công",body)
            self.assertIn("Xác nhận thất bại",body)
            self.assertIn("Nội dung giao dịch",body)
            status,h,_=self.request(loc+"/confirm",{"csrf":ct,"result":result},cashier)
            self.assertEqual((status,h.get("Location")),(303,loc))
            self.assertNotIn(loc,self.request("/cashier",cookie=cashier)[2])
            body=self.request(loc,cookie=cookie)[2]
            self.assertIn('title="'+result+'"',body)
            self.assertIn('title="PAID"' if result=="SUCCESS" else 'title="WAITING_PAYMENT"',body)
            self.assertEqual(self.request(loc+"/confirm",{"csrf":ct,"result":result},cashier)[0],409)
        self.assertEqual(json.loads(self.request("/vnpay/ipn")[2])["RspCode"],"99")
    def test_sample_bank_transfer_cashier_confirm(self):
        self.start(GatewayConfig())
        cashier,ct,_=self.login("thungan")
        self.assertIn("Xác nhận thành công",self.request("/payments/2",cookie=cashier)[2])
        self.assertEqual(self.request("/payments/2/confirm",{"csrf":ct,"result":"SUCCESS"},cashier)[0],303)
        p=self.server.service.detail({"role":"customer","customer_id":2},2)
        self.assertEqual((p["Status"],p["OrderStatus"]),("SUCCESS","PAID"))
    def test_sandbox_signed_links_and_ipn(self):
        self.start(CFG)
        cookie,csrf,h=self.login("binh")
        self.assertIn("Secure",h["Set-Cookie"]); self.assertIn("SameSite=Lax",h["Set-Cookie"])
        location=self.create(cookie,csrf,5)
        _,_,body=self.request(location,cookie=cookie)
        href=unescape(re.search(r'href="(https://sandbox\.vnpayment\.vn/paymentv2/vpcpay\.html[^"]+)"',body)[1])
        params=parse_callback(urlsplit(href).query)
        self.assertTrue(valid_signature(params,CFG.secret))
        actor={"role":"customer","customer_id":2}
        p=self.server.service.detail(actor,int(location.split("/")[-1]))
        signed_callback=callback(CFG,p)
        return_url="/vnpay/return?"+urlencode(signed_callback)
        self.assertIn("Đang chờ",self.request(return_url,cookie=cookie)[2])
        self.assertEqual(self.server.service.detail(actor,p["PaymentID"])["Status"],"PENDING")
        cashier,token,_=self.login("thungan")
        self.assertEqual(self.request(location+"/confirm",{"csrf":token,"result":"SUCCESS"},cashier)[0],403)
        self.assertEqual(self.request("/vnpay/mock/"+str(p["PaymentID"]),cookie=cookie)[0],404)
        ipn="/vnpay/ipn?"+urlencode(signed_callback)
        self.assertEqual(json.loads(self.request(ipn)[2])["RspCode"],"00")
        self.assertEqual(json.loads(self.request(ipn)[2])["RspCode"],"02")
        self.assertEqual(json.loads(self.request(ipn+"&vnp_Amount=1")[2])["RspCode"],"99")
        self.assertIn("Thành công",self.request(return_url,cookie=cookie)[2])
