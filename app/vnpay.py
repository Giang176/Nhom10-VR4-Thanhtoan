"""Giao thức VNPAY PAY 2.1.0; sandbox chính thức và mock tách biệt."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha512
import hmac
import os
import re
from urllib.parse import urlencode, urlsplit, parse_qsl
from uuid import uuid4
from ipaddress import ip_address

SANDBOX_URL = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
VN_TZ = timezone(timedelta(hours=7))
IGNORE_HASH = {"vnp_SecureHash", "vnp_SecureHashType"}

def amount_minor(amount):
    value = Decimal(str(amount)) * 100
    if not value.is_finite() or value <= 0 or value != value.to_integral_value() or value > 999999999999:
        raise ValueError("Số tiền không phù hợp với VNPAY (VND x 100, tối đa 12 chữ số).")
    return int(value)

def canonical(params):
    return urlencode(sorted((k, str(v)) for k, v in params.items()
                            if k.startswith("vnp_") and k not in IGNORE_HASH and v not in (None, "")))

def signature(params, secret):
    return hmac.new(secret.encode("utf-8"), canonical(params).encode("utf-8"), sha512).hexdigest()

def signed(params, secret):
    clean = {k:str(v) for k,v in params.items() if k.startswith("vnp_") and k not in IGNORE_HASH}
    return {**clean,"vnp_SecureHash":signature(clean,secret)}

def valid_signature(params, secret):
    provided = params.get("vnp_SecureHash", "")
    return bool(re.fullmatch(r"[0-9a-fA-F]{128}",provided)) and hmac.compare_digest(signature(params,secret),provided.lower())

def parse_callback(query):
    """Chặn khóa lặp/ký tự lỗi; không lấy dữ liệu ngoài nhóm vnp_."""
    if len(query)>8192:
        raise ValueError("Query quá dài")
    pairs=parse_qsl(query,keep_blank_values=True,max_num_fields=35,encoding="utf-8",errors="strict")
    result={}
    for k,v in pairs:
        if not re.fullmatch(r"vnp_[A-Za-z0-9_]{1,40}",k) or k in result:
            raise ValueError("Tham số không hợp lệ hoặc bị lặp")
        result[k]=v
    return result

@dataclass(frozen=True)
class GatewayConfig:
    mode: str = "mock"
    tmn_code: str = "LOCAL001"
    secret: str = field(default="vr4-local-only-test-secret-not-a-real-merchant-key",repr=False)
    base_url: str = ""
    @classmethod
    def from_env(cls):
        mode=os.getenv("VR4_VNPAY_MODE","mock").strip().lower()
        if mode=="mock":
            return cls()
        if mode!="sandbox":
            raise ValueError("VR4_VNPAY_MODE chỉ nhận mock hoặc sandbox.")
        tmn=os.getenv("VR4_VNPAY_TMN_CODE","").strip()
        secret=os.getenv("VR4_VNPAY_HASH_SECRET","")
        base=os.getenv("VR4_PUBLIC_BASE_URL","").rstrip("/")
        u=urlsplit(base)
        if not re.fullmatch(r"[A-Za-z0-9]{8}",tmn) or not secret:
            raise ValueError("Cần cấu hình TmnCode (8 ký tự) và HashSecret Sandbox.")
        if (u.scheme!="https" or not u.hostname or u.username or u.password or u.path or u.query or u.fragment
            or u.hostname in ("localhost","127.0.0.1","::1") or any(c.isspace() for c in base)):
            raise ValueError("VR4_PUBLIC_BASE_URL phải là HTTPS công khai, không có đường dẫn.")
        if len(os.getenv("VR4_DEMO_PASSWORD",""))<12 or os.getenv("VR4_DEMO_PASSWORD")=="demo123":
            raise ValueError("Chế độ sandbox cần mật khẩu demo riêng từ 12 ký tự trở lên.")
        return cls(mode,tmn,secret,base)
    @property
    def secure_cookie(self):
        return self.mode=="sandbox"
    @property
    def return_url(self):
        return self.base_url+"/vnpay/return"
    def new_attempt(self, ip, now=None):
        now=now or datetime.now(VN_TZ)
        try:
            ip=str(ip_address(ip))
        except ValueError:
            ip="127.0.0.1"
        return {"Mode":self.mode,"TmnCode":self.tmn_code,"TxnRef":uuid4().hex.upper(),
                "CreateDate":now.strftime("%Y%m%d%H%M%S"),
                "ExpireDate":(now+timedelta(minutes=15)).strftime("%Y%m%d%H%M%S"),
                "IpAddress":ip}
    def payment_url(self, payment):
        if self.mode!="sandbox" or payment["Mode"]!=self.mode or payment["TmnCode"]!=self.tmn_code:
            raise ValueError("Cấu hình Sandbox không khớp giao dịch.")
        p={"vnp_Version":"2.1.0","vnp_Command":"pay","vnp_TmnCode":self.tmn_code,
           "vnp_Amount":str(amount_minor(payment["Amount"])),"vnp_BankCode":"VNBANK",
           "vnp_CreateDate":payment["CreateDate"],"vnp_ExpireDate":payment["ExpireDate"],
           "vnp_CurrCode":"VND","vnp_IpAddr":payment["IpAddress"],"vnp_Locale":"vn",
           "vnp_OrderInfo":f"Thanh toan thue xe don {payment['RentalOrderID']}",
           "vnp_OrderType":"other","vnp_ReturnUrl":self.return_url,"vnp_TxnRef":payment["TxnRef"]}
        return SANDBOX_URL+"?"+canonical(p)+"&vnp_SecureHash="+signature(p,self.secret)
    def check_callback(self, params):
        if not valid_signature(params,self.secret) or params.get("vnp_TmnCode")!=self.tmn_code:
            return "97"
        required={"vnp_TxnRef":r"[A-F0-9]{32}", "vnp_Amount":r"[0-9]{1,12}",
                  "vnp_ResponseCode":r"[0-9]{2}", "vnp_TransactionStatus":r"[0-9]{2}",
                  "vnp_TransactionNo":r"[0-9]{1,15}"}
        if any(not re.fullmatch(pattern,params.get(key,"")) for key,pattern in required.items()):
            return "99"
        return "00"

def outcome(params):
    """Chỉ kết thúc các trạng thái rõ ràng, không retry khi còn bất định."""
    code=params["vnp_ResponseCode"]
    status=params["vnp_TransactionStatus"]
    if code=="00" and status=="00" and int(params["vnp_TransactionNo"])>0:
        return "SUCCESS"
    if code!="00" and status=="02":
        return "FAILED"
    return None

def mock_callback(cfg, payment, decision):
    if cfg.mode!="mock" or payment["Mode"]!="mock" or decision not in ("SUCCESS","FAILED","CANCEL"):
        raise ValueError("Mô phỏng không hợp lệ.")
    code,status={"SUCCESS":("00","00"),"FAILED":("09","02"),"CANCEL":("24","02")}[decision]
    params={"vnp_TmnCode":cfg.tmn_code,"vnp_TxnRef":payment["TxnRef"],
            "vnp_Amount":str(amount_minor(payment["Amount"])),"vnp_ResponseCode":code,
            "vnp_TransactionStatus":status, "vnp_TransactionNo":str(payment["PaymentID"]) if decision=="SUCCESS" else "0",
            "vnp_PayDate":datetime.now(VN_TZ).strftime("%Y%m%d%H%M%S"),
            "vnp_OrderInfo":f"Thanh toan thue xe don {payment['RentalOrderID']}"}
    return signed(params,cfg.secret)

IPN_MESSAGES={"00":"Confirm Success","01":"Order not found","02":"Order already confirmed",
              "04":"Invalid amount","97":"Invalid signature","99":"Unconfirmed or invalid request"}
def ipn_reply(code):
    return {"RspCode":code,"Message":IPN_MESSAGES[code]}
