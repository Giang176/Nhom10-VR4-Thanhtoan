"""Ứng dụng web chạy localhost, không cần framework bên ngoài."""
import argparse
import json
import logging
import os
import re
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from datetime import datetime
from hmac import compare_digest
from .db import Database, ROOT
from .service import PaymentService
from .auth import Sessions
from .domain import BusinessError, require_role
from . import views
from .demo_qr import demo_qr_svg
from .vnpay import GatewayConfig, parse_callback, ipn_reply, VN_TZ

class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        # Không log toàn bộ URL vì callback chứa chữ ký và thông tin giao dịch.
        self.log_message('%s %s %s', self.command, urlsplit(self.path).path, str(code))
    def gateway_link(self, payment):
        g=self.server.service.gateway
        if payment["Status"] != "PENDING" or payment["Mode"] != g.mode:
            return None
        if g.mode == "mock":
            # QR thông tin có thể đọc trong suốt thời gian chờ thu ngân.
            return f'/vnpay/mock/{payment["PaymentID"]}'
        if (payment["TmnCode"] != g.tmn_code or
                payment["ExpireDate"] < datetime.now(VN_TZ).strftime("%Y%m%d%H%M%S")):
            return None
        return g.payment_url(payment)
    def ipn(self, query):
        code="99"
        try:
            if self.server.service.gateway.mode=="sandbox":
                code=self.server.service.process_ipn(parse_callback(query))
        except ValueError:
            code="99"
        except Exception:
            logging.error("VNPAY IPN: xử lý CSDL không thành công")
        return self.reply(200,json.dumps(ipn_reply(code)), "application/json; charset=utf-8")
    def reply(self, code, content, ctype="text/html; charset=utf-8", cookie=None, location=None):
        body = content.encode("utf8") if isinstance(content,str) else content
        self.send_response(code)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        if cookie:
            self.send_header("Set-Cookie",cookie)
        if location:
            self.send_header("Location",location)
        self.end_headers()
        self.wfile.write(body)
    def redirect(self, path, cookie=None):
        self.reply(303, "", cookie=cookie, location=path)
    def token(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie",""))
            return cookie["vr4_session"].value if "vr4_session" in cookie else ""
        except Exception:
            return ""
    def actor(self):
        return self.server.sessions.get(self.token())
    def form(self):
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            raise BusinessError("Định dạng biểu mẫu không hợp lệ.",415)
        try:
            length = int(self.headers.get("Content-Length","0"))
            if not 0 <= length <= 8192:
                raise BusinessError("Biểu mẫu quá lớn.",413)
            body = self.rfile.read(length).decode("utf8")
            values = parse_qs(body, keep_blank_values=True, max_num_fields=12)
            if any(len(v)!=1 for v in values.values()):
                raise BusinessError("Biểu mẫu chứa dữ liệu trùng.")
            return {k:v[0] for k,v in values.items()}
        except (ValueError, UnicodeError):
            raise BusinessError("Dữ liệu biểu mẫu không hợp lệ.")
    @staticmethod
    def positive(value):
        if not re.fullmatch(r"[0-9]{1,10}",value or "") or not 1<=int(value)<=2147483647:
            raise BusinessError("Mã phải là số nguyên dương.")
        return int(value)
    def do_GET(self):
        self.dispatch(False)
    def do_POST(self):
        self.dispatch(True)
    def dispatch(self, post):
        actor = self.actor()
        try:
            self.route(post, actor)
        except BusinessError as exc:
            self.reply(exc.status, views.error_page(exc.status,str(exc),actor))
        except Exception:
            logging.exception("Request failed")
            self.reply(500,views.error_page(500,"Lỗi xử lý. Vui lòng kiểm tra log và cấu hình CSDL.",actor))
    def route(self, post, actor):
        url = urlsplit(self.path)
        path = url.path
        s = self.server.service
        if path=="/vnpay/ipn" and not post:
            return self.ipn(url.query)
        if path=="/vnpay/return" and not post and s.gateway.mode=="sandbox":
            try:
                params=parse_callback(url.query)
            except ValueError:
                raise BusinessError("Phản hồi VNPAY không hợp lệ.")
            payment=s.return_payment(actor,params)
            return self.reply(200,views.gateway_return(actor,payment,s.gateway.mode))
        if path=="/style.css" and not post:
            return self.reply(200,(ROOT/"static"/"style.css").read_bytes(),"text/css; charset=utf-8")
        if path=="/login":
            if not post:
                return self.reply(200,views.login(sandbox=s.gateway.mode=="sandbox"))
            f = self.form()
            token = self.server.sessions.login(f.get("username","").strip(),f.get("password",""))
            if not token:
                return self.reply(401,views.login("Tên đăng nhập hoặc mật khẩu không đúng.",sandbox=s.gateway.mode=="sandbox"))
            self.server.sessions.logout(self.token())
            return self.redirect("/",f"vr4_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=28800"+("; Secure" if s.gateway.secure_cookie else ""))
        if not actor:
            return self.redirect("/login") if not post else self.reply(401,views.error_page(401,"Vui lòng đăng nhập.",None))
        if not post and path=="/":
            return self.redirect("/orders" if actor["role"]=="customer" else "/cashier")
        if post:
            f = self.form()
            if not compare_digest(f.get("csrf","").encode(),actor["csrf"].encode()):
                raise BusinessError("Phiên biểu mẫu không hợp lệ. Hãy tải lại trang.",403)
            if path=="/logout":
                self.server.sessions.logout(self.token())
                return self.redirect("/login","vr4_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"+("; Secure" if s.gateway.secure_cookie else ""))
            match = re.fullmatch(r"/orders/(\d+)/pay",path)
            if match:
                require_role(actor,"customer")
                pid = s.create(actor,self.positive(match[1]),self.positive(f.get("method_id")),self.client_address[0])
                return self.redirect(f"/payments/{pid}")
            match = re.fullmatch(r"/vnpay/mock/(\d+)",path)
            if match:
                # Chặn cả biểu mẫu chọn kết quả còn mở từ giao diện cũ.
                raise BusinessError("Khách chỉ được xem QR. Thu ngân xác nhận tại chi tiết giao dịch.",403)
            match = re.fullmatch(r"/payments/(\d+)/confirm",path)
            if match:
                s.confirm(actor,self.positive(match[1]),f.get("result"))
                return self.redirect(f"/payments/{match[1]}")
        else:
            if path=="/orders":
                return self.reply(200,views.orders(actor,s.orders(actor),parse_qs(url.query).get("show",["all"])[0],s.gateway.mode=="sandbox"))
            match = re.fullmatch(r"/orders/(\d+)",path)
            if match:
                order, latest = s.order(actor,self.positive(match[1]))
                return self.reply(200,views.order_detail(actor,order,latest,s.methods(actor),s.gateway.mode))
            match = re.fullmatch(r"/vnpay/mock/(\d+)/qr.svg",path)
            if match:
                require_role(actor,"customer")
                if s.gateway.mode!="mock":
                    raise BusinessError("QR mô phỏng chỉ dùng cục bộ.",404)
                p=s.detail(actor,self.positive(match[1]))
                if not self.gateway_link(p) or p["Mode"]!="mock":
                    raise BusinessError("Giao dịch không còn khả dụng.",409)
                return self.reply(200,demo_qr_svg(p),"image/svg+xml; charset=utf-8")
            match = re.fullmatch(r"/vnpay/mock/(\d+)",path)
            if match:
                require_role(actor,"customer")
                if s.gateway.mode!="mock":
                    raise BusinessError("Chức năng chỉ dành cho demo cục bộ.",404)
                p=s.detail(actor,self.positive(match[1]))
                if p["Mode"] != "mock":
                    raise BusinessError("Giao dịch không có mã QR mô phỏng.",404)
                if p["Status"] != "PENDING":
                    return self.redirect(f'/payments/{p["PaymentID"]}')
                return self.reply(200,views.mock_gateway(actor,p))
            match = re.fullmatch(r"/payments/(\d+)",path)
            if match:
                p=s.detail(actor,self.positive(match[1]))
                return self.reply(200,views.payment_detail(actor,p,self.gateway_link(p) if actor["role"]=="customer" else None, s.gateway.mode))
            if path=="/history":
                q = parse_qs(url.query)
                order_id = self.positive(q["order_id"][0]) if q.get("order_id") else None
                status = q.get("status",[None])[0]
                return self.reply(200,views.history(actor,s.history(actor,order_id,status),order_id,status))
            if path=="/cashier":
                require_role(actor,"cashier")
                return self.reply(200,views.cashier(actor,s.history(actor,status="PENDING"),s.gateway.mode))
        raise BusinessError("Trang không tồn tại.",404)

def make_server(db, host="127.0.0.1", port=8000, gateway=None):
    db.initialize_demo()
    server = ThreadingHTTPServer((host,port),Handler)
    server.sessions = Sessions()
    server.service = PaymentService(db,gateway or GatewayConfig())
    return server

def main():
    parser = argparse.ArgumentParser(description="Vehicle Rental Module 4")
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--reset-demo",action="store_true",help="Xóa dữ liệu SQLite mô phỏng và tạo lại mẫu")
    parser.add_argument("--midterm", action="store_true", help="Dùng bộ 5 đơn riêng phục vụ đối chiếu giữa kỳ")
    args = parser.parse_args()
    db = Database.from_env()
    try:
        gateway=GatewayConfig.from_env()
    except ValueError as exc:
        parser.error(str(exc))
    if args.midterm:
        if gateway.mode != "mock" or db.pg or os.getenv("VR4_SQLITE_PATH"):
            parser.error("--midterm chỉ dùng với SQLite mô phỏng mặc định")
        db = Database(ROOT / "data" / "midterm.sqlite3")
    elif not db.pg and gateway.mode == "mock" and not os.getenv("VR4_SQLITE_PATH"):
        db = Database(ROOT / "data" / "demo9.sqlite3")
    if args.reset_demo:
        if gateway.mode=="sandbox":
            parser.error("Không reset dữ liệu khi đang kết nối VNPAY Sandbox.")
        if db.pg:
            parser.error("--reset-demo chỉ dành cho SQLite, không xóa PostgreSQL")
        if db.path.exists() and input(f"Xóa dữ liệu demo {db.path}? Nhập RESET: ")!="RESET":
            return
        db.path.unlink(missing_ok=True)
    server = make_server(db,port=args.port,gateway=gateway)
    if not args.midterm and not db.pg and gateway.mode=="mock" and not os.getenv("VR4_SQLITE_PATH"):
        from .demo_orders import add_demo_orders
        add_demo_orders(db)
    print(f"Vehicle Rental · {'PostgreSQL' if db.pg else 'SQLite demo'} · VNPAY {gateway.mode} · http://127.0.0.1:{args.port}",flush=True)
    if gateway.mode=="sandbox":
        print("Public Return URL:",gateway.return_url," | IPN:",gateway.base_url+"/vnpay/ipn",flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__=="__main__":
    main()
