"""Quy tắc nghiệp vụ thuần, độc lập giao diện và cơ sở dữ liệu."""
class BusinessError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status

def check_order(order, customer_id):
    if not order or order["CustomerID"] != customer_id:
        raise BusinessError("Không tìm thấy đơn thuê của bạn.", 404)
    if order["OrderStatus"] != "WAITING_PAYMENT" or order["TotalAmount"] <= 0:
        raise BusinessError("Đơn không đủ điều kiện thanh toán.", 409)

def check_method(method):
    if not method or not method["IsActive"]:
        raise BusinessError("Phương thức không tồn tại hoặc đã bị tắt.")

def check_active_payment(active):
    if active:
        raise BusinessError("Đơn đã có giao dịch đang chờ hoặc thành công.", 409)

def check_confirmation(payment, order, result):
    if result not in ("SUCCESS", "FAILED"):
        raise BusinessError("Kết quả phải là SUCCESS hoặc FAILED.")
    if not payment or not order:
        raise BusinessError("Không tìm thấy giao dịch.", 404)
    if payment["Status"] != "PENDING" or order["OrderStatus"] != "WAITING_PAYMENT":
        raise BusinessError("Chỉ xác nhận giao dịch PENDING của đơn đang chờ.", 409)

def require_role(actor, role):
    if not actor or actor["role"] != role:
        raise BusinessError("Bạn không có quyền thực hiện thao tác này.", 403)
