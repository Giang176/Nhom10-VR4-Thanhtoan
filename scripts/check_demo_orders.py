"""Kiểm tra ba phiên khách và nâng cấp bộ đơn mẫu trên SQLite tạm."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import build_opener, HTTPCookieProcessor
from unittest.mock import patch
import sys, re, os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.db import Database
from app.demo_orders import add_demo_orders
from app.server import make_server
from app.service import PaymentService

def check():
    with TemporaryDirectory() as tmp, patch.dict(os.environ,{"VR4_DEMO_PASSWORD":"demo123"}):
        db=Database(Path(tmp)/"demo.sqlite3")
        db.initialize_demo()
        service=PaymentService(db)

        with db.connect() as cx:
            old=cx.all('SELECT * FROM "Payment" ORDER BY "PaymentID"')
        assert add_demo_orders(db)
        db.initialize_demo()
        assert not add_demo_orders(db)
        with db.connect() as cx:
            assert old==cx.all('SELECT * FROM "Payment" WHERE "PaymentID"<=3 ORDER BY "PaymentID"')
            assert cx.one('SELECT * FROM "RentalOrder" WHERE "RentalOrderID"=2')["OrderStatus"]=="WAITING_PAYMENT"
            assert cx.one('SELECT count(*) AS n FROM "RentalOrder"')["n"]==9
        assert service.detail({"role":"customer","customer_id":2},4)["Mode"]=="mock"
        print("PASS: Giu 3 giao dich giua ky va khong them trung sau khoi dong lai.")
        srv=make_server(db,port=0)
        Thread(target=srv.serve_forever,daemon=True).start()
        base=f"http://127.0.0.1:{srv.server_port}"
        try:
            for user,name,groups in [
                ("an","Nguyễn Văn An",[[6],[3],[],[1],[]]),
                ("binh","Trần Thị Bình",[[5],[],[2],[7],[]]),
                ("cuong","Lê Văn Cường",[[9],[],[8],[],[4]])]:
                client=build_opener(HTTPCookieProcessor())
                page=client.open(base+"/login",f"username={user}&password=demo123".encode()).read().decode()
                assert "Đơn thuê của "+name in page
                def ids(html):
                    return [int(n) for n in re.findall(r"ĐƠN #(\d+)",html)]
                assert ids(page)==sum(groups,[])
                for key,expected in zip(["open","retry","pending","paid","cancelled"],groups):
                    assert ids(client.open(base+"/orders?show="+key).read().decode())==expected
                print("PASS",user,ids(page))
            cashier={"role":"cashier"}
            service.confirm(cashier,5,"SUCCESS")
            assert not add_demo_orders(db)
            assert service.detail(cashier,5)["OrderStatus"]=="PAID"
            print("PASS: Thu ngan xac nhan tien mat #008, ket qua duoc giu lai.")
        finally:
            srv.shutdown()
            srv.server_close()

if __name__=="__main__":
    check()
