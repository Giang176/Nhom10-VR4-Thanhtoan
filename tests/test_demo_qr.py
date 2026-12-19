import re
import unittest
import xml.etree.ElementTree as ET
from decimal import Decimal
from app.demo_qr import demo_payload, demo_qr_matrix, demo_qr_svg, transfer_reference
from app.vnpay import GatewayConfig
from tests import test_vnpay_http as http_helpers

PAYMENT={"Mode":"mock","RentalOrderID":3,"Amount":Decimal("200000.00"),
         "TxnRef":"ABCDEF0123456789ABCDEF0123456789"}

class TestDemoQR(unittest.TestCase):
    def test_payload_contains_order_amount_reference_no_bank_details(self):
        payload=demo_payload(PAYMENT)
        self.assertIn("DEMO ONLY | NO REAL PAYMENT",payload)
        self.assertIn("RECEIVER: VEHICLE RENTAL (DEMO)",payload)
        self.assertIn("ORDER: 003",payload)
        self.assertIn("AMOUNT: 200000 VND",payload)
        self.assertIn(transfer_reference(PAYMENT),payload)
        self.assertIn(PAYMENT["TxnRef"],payload)
        self.assertNotIn("https://",payload)
        self.assertNotIn("BANK ACCOUNT",payload)

    def test_each_payment_has_different_qr(self):
        p2={**PAYMENT,"TxnRef":"C"*32}
        self.assertNotEqual(demo_payload(PAYMENT),demo_payload(p2))
        self.assertNotEqual(demo_qr_svg(PAYMENT),demo_qr_svg(p2))

    def test_svg_shape_and_quiet_zone(self):
        matrix=demo_qr_matrix(PAYMENT)
        n=len(matrix)
        self.assertEqual((n-17)%4,0)  # module count for standard version.
        self.assertTrue(all(len(row)==n for row in matrix))
        svg=ET.fromstring(demo_qr_svg(PAYMENT))
        ns="{http://www.w3.org/2000/svg}"
        self.assertEqual(svg.get("viewBox"),f"0 0 {n+8} {n+8}")
        encoded=svg.find(ns+"path").get("d")
        # Reconstruct displayed dark modules from the SVG commands; verify the image,
        # including its 4-module white border, matches the actual encoded matrix.
        grid=[[False]*n for _ in range(n)]
        for x,y,w,w2 in re.findall(r"M(\d+),(\d+)h(\d+)v1h-(\d+)z",encoded):
            x,y,w,w2=map(int,(x,y,w,w2))
            self.assertEqual(w,w2)
            self.assertGreaterEqual(x,4)
            self.assertGreaterEqual(y,4)
            self.assertLessEqual(x+w,n+4)
            self.assertLess(y,n+4)
            for i in range(w):
                grid[y-4][x-4+i]=True
        self.assertEqual(grid,matrix)

    def test_qr_refuses_sandbox_data(self):
        with self.assertRaises(ValueError):
            demo_payload({**PAYMENT,"Mode":"sandbox"})

class TestDemoQRHTTP(unittest.TestCase):
    # Reuse helpers without inheriting existing test methods.
    start=http_helpers.TestVnpayHTTP.start
    request=http_helpers.TestVnpayHTTP.request
    login=http_helpers.TestVnpayHTTP.login
    create=http_helpers.TestVnpayHTTP.create
    def test_qr_route_only_owner_pending_mock(self):
        self.start(GatewayConfig())
        cookie,csrf,_=self.login("an")
        payment=self.create(cookie,csrf)
        _,_,body=self.request(payment,cookie=cookie)
        self.assertIn("Hiển thị mã QR",body)
        gateway=re.search(r'href="(/vnpay/mock/\d+)"',body)[1]
        status,_,body=self.request(gateway,cookie=cookie)
        self.assertEqual(status,200)
        self.assertIn("Thanh toán bằng QR",body)
        qr=re.search(r'src="(/vnpay/mock/\d+/qr.svg)"',body)[1]
        status,h,body=self.request(qr,cookie=cookie)
        self.assertEqual(status,200)
        self.assertIn("image/svg+xml",h["Content-Type"])
        self.assertIn("img-src 'self'",h["Content-Security-Policy"])
        ET.fromstring(body)
        self.assertEqual(self.request(qr)[0],303)
        other,_,_=self.login("binh")
        self.assertEqual(self.request(qr,cookie=other)[0],404)
        cashier,ctoken,_=self.login("thungan")
        self.assertEqual(self.request(qr,cookie=cashier)[0],403)
        status,_,_=self.request(gateway,{"csrf":csrf,"decision":"SUCCESS"},cookie)
        self.assertEqual(status,403)
        self.assertEqual(self.request(qr,cookie=cookie)[0],200)
        self.assertEqual(self.request(payment+"/confirm",{"csrf":ctoken,"result":"SUCCESS"},cashier)[0],303)
        self.assertEqual(self.request(qr,cookie=cookie)[0],409)
        status,h,_=self.request(gateway,cookie=cookie)
        self.assertEqual((status,h.get("Location")),(303,payment))
    def test_mock_qr_disabled_in_sandbox(self):
        from tests.test_vnpay import CFG
        self.start(CFG)
        cookie,csrf,_=self.login("an")
        payment=self.create(cookie,csrf)
        self.assertEqual(self.request("/vnpay/mock/"+payment.split("/")[-1]+"/qr.svg",cookie=cookie)[0],404)
