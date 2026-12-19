"""Dịch vụ F01–F05; quyền lấy từ phiên đăng nhập, không lấy từ form."""
from uuid import uuid4
from .vnpay import GatewayConfig, amount_minor, outcome
from .domain import (BusinessError, check_order, check_method, check_active_payment,
                     check_confirmation, require_role)

PAYMENT_SELECT = '''
SELECT p.*, r."CustomerID", r."VehicleInfo", r."OrderStatus", c."FullName",
       m."MethodName", g."Mode", g."TxnRef", g."TmnCode", g."CreateDate", g."ExpireDate",
       g."IpAddress", g."GatewayTransactionNo", g."ResponseCode", g."TransactionStatus"
FROM "Payment" p
JOIN "RentalOrder" r ON r."RentalOrderID" = p."RentalOrderID"
JOIN "Customer" c ON c."CustomerID" = r."CustomerID"
JOIN "PaymentMethod" m ON m."PaymentMethodID" = p."PaymentMethodID"
LEFT JOIN "PaymentGateway" g ON g."PaymentID" = p."PaymentID"
'''
SORT = ' ORDER BY p."PaymentDate" DESC, p."PaymentID" DESC'

class PaymentService:
    def __init__(self, db, gateway=None):
        self.db = db
        self.gateway = gateway or GatewayConfig()

    def orders(self, actor):
        require_role(actor, "customer")
        with self.db.connect() as cx:
            return cx.all('''SELECT r.*,
                (SELECT m."MethodName" FROM "Payment" p JOIN "PaymentMethod" m
                  ON m."PaymentMethodID"=p."PaymentMethodID" WHERE p."RentalOrderID"=r."RentalOrderID"
                  ORDER BY p."PaymentDate" DESC, p."PaymentID" DESC LIMIT 1) AS "LastMethod",
                (SELECT p."Status" FROM "Payment" p WHERE p."RentalOrderID"=r."RentalOrderID"
                  ORDER BY p."PaymentDate" DESC, p."PaymentID" DESC LIMIT 1) AS "PaymentStatus"
                FROM "RentalOrder" r WHERE r."CustomerID"=? ORDER BY r."RentalOrderID"''',
                (actor["customer_id"],))

    def order(self, actor, order_id):
        require_role(actor, "customer")
        with self.db.connect() as cx:
            order = cx.one('SELECT * FROM "RentalOrder" WHERE "RentalOrderID"=? AND "CustomerID"=?',
                           (order_id, actor["customer_id"]))
            if not order:
                raise BusinessError("Không tìm thấy đơn thuê của bạn.", 404)
            latest = cx.one(PAYMENT_SELECT + ' WHERE p."RentalOrderID"=?' + SORT + ' LIMIT 1', (order_id,))
            active = cx.one('''SELECT "PaymentID" FROM "Payment" WHERE "RentalOrderID"=?
                               AND "Status" IN ('PENDING','SUCCESS')''', (order_id,))
            order["CanPay"] = order["OrderStatus"] == "WAITING_PAYMENT" and order["TotalAmount"] > 0 and not active
            return order, latest

    def methods(self, actor):
        require_role(actor, "customer")
        with self.db.connect() as cx:
            return cx.all('SELECT * FROM "PaymentMethod" WHERE "IsActive"=TRUE ORDER BY "PaymentMethodID"')

    def create(self, actor, order_id, method_id, ip="127.0.0.1"):
        require_role(actor, "customer")
        with self.db.connect(write=True) as cx:
            order = cx.lock('SELECT * FROM "RentalOrder" WHERE "RentalOrderID"=?', (order_id,))
            check_order(order, actor["customer_id"])
            method = cx.one('SELECT * FROM "PaymentMethod" WHERE "PaymentMethodID"=?' +
                            (' FOR SHARE' if cx.pg else ''), (method_id,))
            check_method(method)
            check_active_payment(cx.one('''SELECT "PaymentID" FROM "Payment" WHERE "RentalOrderID"=?
                                  AND "Status" IN ('PENDING','SUCCESS')''', (order_id,)))
            online = method["MethodName"] == "Chuyển khoản"
            if online:
                try:
                    amount_minor(order["TotalAmount"])
                except ValueError as exc:
                    raise BusinessError(str(exc)) from exc
            if cx.pg:
                pid = cx.one('SELECT "CreatePayment"(?,?,?) AS id', (actor["customer_id"], order_id, method_id))["id"]
            else:
                code = "TXN-" + uuid4().hex.upper()
                cur = cx.execute('''INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","TransactionCode")
                                    VALUES (?,?,?,?)''', (order_id, method_id, order["TotalAmount"], code))
                pid = cur.lastrowid
            if online:
                g = self.gateway.new_attempt(ip)
                cx.execute('''INSERT INTO "PaymentGateway" ("PaymentID","Mode","TmnCode","TxnRef","CreateDate","ExpireDate","IpAddress")
                              VALUES (?,?,?,?,?,?,?)''', (pid,g["Mode"],g["TmnCode"],g["TxnRef"],g["CreateDate"],g["ExpireDate"],g["IpAddress"]))
            return pid

    def _apply_result(self, cx, payment, result):
        if cx.pg:
            cx.execute('SELECT "ConfirmPayment"(?,?)', (payment["PaymentID"], result == "SUCCESS"))
        else:
            cx.execute('UPDATE "Payment" SET "Status"=?, "ProcessedAt"=CURRENT_TIMESTAMP WHERE "PaymentID"=?',
                       (result, payment["PaymentID"]))
            if result == "SUCCESS":
                cx.execute('UPDATE "RentalOrder" SET "OrderStatus"=? WHERE "RentalOrderID"=?',
                           ("PAID", payment["RentalOrderID"]))

    def confirm(self, actor, payment_id, result):
        require_role(actor, "cashier")
        with self.db.connect(write=True) as cx:
            payment = cx.one('SELECT * FROM "Payment" WHERE "PaymentID"=?', (payment_id,))
            if not payment:
                raise BusinessError("Không tìm thấy giao dịch.", 404)
            order = cx.lock('SELECT * FROM "RentalOrder" WHERE "RentalOrderID"=?', (payment["RentalOrderID"],))
            payment = cx.lock('SELECT * FROM "Payment" WHERE "PaymentID"=?', (payment_id,))
            # Phân quyền theo bản ghi đã khóa, không lấy loại giao dịch từ biểu mẫu.
            gateway = cx.lock('SELECT "Mode" FROM "PaymentGateway" WHERE "PaymentID"=?',
                              (payment_id,))
            method = cx.one('SELECT "MethodName" FROM "PaymentMethod" WHERE "PaymentMethodID"=?',
                            (payment["PaymentMethodID"],))
            if gateway or method["MethodName"] == "Chuyển khoản":
                # Bao gồm cả giao dịch chuyển khoản mẫu chưa có PaymentGateway.
                if self.gateway.mode != "mock" or (gateway and gateway["Mode"] != "mock"):
                    raise BusinessError("Thu ngân không được xác nhận giao dịch Sandbox.", 403)
            if result == "SUCCESS" and payment["Amount"] != order["TotalAmount"]:
                raise BusinessError("Số tiền giao dịch khác tổng tiền đơn thuê. Hãy đối chiếu lại.", 409)
            check_confirmation(payment, order, result)
            self._apply_result(cx, payment, result)

    def process_ipn(self, params):
        """Không dùng session; chỉ nhận kết quả từ callback đã xác thực."""
        if self.gateway.mode != "sandbox":
            return "99"
        code=self.gateway.check_callback(params)
        if code!="00":
            return code
        with self.db.connect(write=True) as cx:
            attempt = cx.one('''SELECT g.*,p."RentalOrderID" FROM "PaymentGateway" g
                JOIN "Payment" p ON p."PaymentID"=g."PaymentID" WHERE g."TxnRef"=?''', (params["vnp_TxnRef"],))
            if not attempt or attempt["Mode"]!=self.gateway.mode or attempt["TmnCode"]!=self.gateway.tmn_code:
                return "01"
            order = cx.lock('SELECT * FROM "RentalOrder" WHERE "RentalOrderID"=?', (attempt["RentalOrderID"],))
            payment = cx.lock('SELECT * FROM "Payment" WHERE "PaymentID"=?', (attempt["PaymentID"],))
            if not payment or not order:
                return "01"
            try:
                expected=amount_minor(payment["Amount"])
                total_matches=expected==amount_minor(order["TotalAmount"])
            except ValueError:
                return "04"
            if int(params["vnp_Amount"])!=expected or not total_matches:
                return "04"
            if payment["Status"]!="PENDING":
                return "02"
            result=outcome(params)
            if result is None or order["OrderStatus"]!="WAITING_PAYMENT":
                # Trạng thái chưa rõ ràng: giữ nguyên, không cho phép tạo giao dịch mới.
                return "99"
            transaction_no=str(int(params["vnp_TransactionNo"]))
            if transaction_no=="0":
                transaction_no=None
            if transaction_no and cx.one('''SELECT "PaymentID" FROM "PaymentGateway"
                WHERE "Mode"=? AND "TmnCode"=? AND "GatewayTransactionNo"=? AND "PaymentID"<>?''',
                (attempt["Mode"],attempt["TmnCode"],transaction_no,payment["PaymentID"])):
                return "99"
            check_confirmation(payment,order,result)
            self._apply_result(cx,payment,result)
            cx.execute('''UPDATE "PaymentGateway" SET "GatewayTransactionNo"=?,"ResponseCode"=?,"TransactionStatus"=?
                WHERE "PaymentID"=?''',(transaction_no,params["vnp_ResponseCode"],params["vnp_TransactionStatus"],payment["PaymentID"]))
            return "00"

    def return_payment(self, actor, params):
        """Read-only; kể cả chữ ký hợp lệ thì Return URL không chuyển PAID."""
        if self.gateway.check_callback(params)!="00":
            raise BusinessError("Phản hồi VNPAY không hợp lệ.",400)
        if not actor:
            return None
        with self.db.connect() as cx:
            p = cx.one(PAYMENT_SELECT + ' WHERE g."TxnRef"=? AND g."Mode"=? AND g."TmnCode"=?',
                       (params["vnp_TxnRef"],self.gateway.mode,self.gateway.tmn_code))
            if not p or (actor["role"]=="customer" and p["CustomerID"]!=actor["customer_id"]):
                raise BusinessError("Không tìm thấy giao dịch.",404)
            if amount_minor(p["Amount"])!=int(params["vnp_Amount"]):
                raise BusinessError("Số tiền phản hồi không khớp.",400)
            return p

    def detail(self, actor, payment_id):
        if not actor or actor["role"] not in ("customer", "cashier"):
            raise BusinessError("Không được phép truy cập.", 403)
        sql, params = PAYMENT_SELECT + ' WHERE p."PaymentID"=?', [payment_id]
        if actor["role"] == "customer":
            sql += ' AND r."CustomerID"=?'
            params.append(actor["customer_id"])
        with self.db.connect() as cx:
            payment = cx.one(sql, params)
            if not payment:
                raise BusinessError("Không tìm thấy giao dịch.", 404)
            return payment

    def history(self, actor, order_id=None, status=None):
        if not actor or actor["role"] not in ("customer", "cashier"):
            raise BusinessError("Không được phép truy cập.", 403)
        if status and status not in ("PENDING", "SUCCESS", "FAILED"):
            raise BusinessError("Bộ lọc trạng thái không hợp lệ.")
        sql, params = PAYMENT_SELECT + " WHERE 1=1", []
        if actor["role"] == "customer":
            sql += ' AND r."CustomerID"=?'
            params.append(actor["customer_id"])
        if order_id is not None:
            sql += ' AND p."RentalOrderID"=?'
            params.append(order_id)
        if status:
            sql += ' AND p."Status"=?'
            params.append(status)
        with self.db.connect() as cx:
            return cx.all(sql + SORT, params)
