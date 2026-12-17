"""Tài khoản cố định chỉ phục vụ diễn tập, không dùng cho hệ thống thật."""
import os, secrets, time
from threading import Lock
from hmac import compare_digest

ACCOUNTS = {
    "an": {"name": "Nguyễn Văn An", "role":"customer", "customer_id":1},
    "binh": {"name": "Trần Thị Bình", "role":"customer", "customer_id":2},
    "cuong": {"name": "Lê Văn Cường", "role":"customer", "customer_id":3},
    "thungan": {"name":"Nhân viên thu ngân", "role":"cashier"},
}
TTL = 8 * 3600
class Sessions:
    def __init__(self):
        self.items, self.lock = {}, Lock()
    def login(self, username, password):
        if username not in ACCOUNTS or not compare_digest(password.encode(), os.getenv("VR4_DEMO_PASSWORD", "demo123").encode()):
            return None
        token = secrets.token_urlsafe(32)
        actor = {**ACCOUNTS[username], "csrf":secrets.token_urlsafe(32), "expires":time.time()+TTL}
        with self.lock:
            self.items = {k:v for k,v in self.items.items() if v["expires"]>time.time()}
            self.items[token] = actor
        return token
    def get(self, token):
        with self.lock:
            actor = self.items.get(token)
            if actor and actor["expires"]>time.time():
                return actor.copy()
            self.items.pop(token, None)
            return None
    def logout(self, token):
        with self.lock:
            self.items.pop(token, None)
