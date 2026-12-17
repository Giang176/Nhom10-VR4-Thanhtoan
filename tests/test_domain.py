import unittest
from app.domain import BusinessError, check_order, check_method, check_active_payment, check_confirmation, require_role

class TestDomain(unittest.TestCase):
    def setUp(self):
        self.order = {"CustomerID":1, "OrderStatus":"WAITING_PAYMENT", "TotalAmount":200000}

    def test_valid_order(self):
        check_order(self.order, 1)
    def test_wrong_owner(self):
        with self.assertRaises(BusinessError): check_order(self.order, 2)
    def test_missing_order(self):
        with self.assertRaises(BusinessError): check_order(None, 1)
    def test_ineligible_order(self):
        for status in ["PAID","CANCELLED"]:
            with self.subTest(status=status), self.assertRaises(BusinessError):
                check_order({**self.order,"OrderStatus":status},1)
    def test_nonpositive_total(self):
        with self.assertRaises(BusinessError): check_order({**self.order,"TotalAmount":0},1)
    def test_active_method(self):
        check_method({"IsActive":True})
    def test_missing_or_inactive_method(self):
        for method in [None, {"IsActive":False}]:
            with self.subTest(method=method), self.assertRaises(BusinessError): check_method(method)
    def test_existing_active_payment(self):
        with self.assertRaises(BusinessError): check_active_payment({"PaymentID":2})
        check_active_payment(None)
    def test_valid_confirmation(self):
        for result in ["SUCCESS","FAILED"]:
            check_confirmation({"Status":"PENDING"},self.order,result)
    def test_invalid_result(self):
        for result in [None,"OTHER","PENDING"]:
            with self.subTest(result=result), self.assertRaises(BusinessError):
                check_confirmation({"Status":"PENDING"},self.order,result)
    def test_terminal_payment(self):
        for status in ["SUCCESS","FAILED"]:
            with self.subTest(status=status), self.assertRaises(BusinessError):
                check_confirmation({"Status":status},self.order,"SUCCESS")
    def test_cashier_permission(self):
        with self.assertRaises(BusinessError): require_role({"role":"customer"},"cashier")
        require_role({"role":"cashier"},"cashier")
