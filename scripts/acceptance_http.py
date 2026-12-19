"""Nghiệm thu độc lập qua HTTP localhost + SQLite mới; không gọi VNPAY thật.
Chạy từ root: python scripts/acceptance_http.py --output docs/evidence/uat_http
"""
import argparse, http.client, json, os, platform, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread, Barrier
from urllib.parse import urlencode
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import Database
from app.server import make_server
from app.vnpay import GatewayConfig
from app.demo_qr import demo_payload, demo_qr_matrix

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/evidence/uat_http")
    out = Path(parser.parse_args().output)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    def record(case, description, observed, result="PASS"):
        results.append(dict(case=case, description=description, observed=observed, result=result))
        print(f"{case} {result}: {observed}", flush=True)
    with TemporaryDirectory() as tmp, patch.dict(os.environ, {"VR4_DEMO_PASSWORD":"demo123"}):
        db=Database(Path(tmp)/"acceptance.sqlite3")
        server=make_server(db,port=0,gateway=GatewayConfig())
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        def req(path, fields=None, cookie=None):
            h={"Cookie":cookie} if cookie else {}
            if fields is not None: h["Content-Type"]="application/x-www-form-urlencoded"
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=8)
            try:
                c.request("GET" if fields is None else "POST",path,None if fields is None else urlencode(fields),h)
                r=c.getresponse()
                return r.status,dict(r.getheaders()),r.read().decode("utf-8")
            finally: c.close()
        def login(name):
            status,h,_=req("/login",{"username":name,"password":"demo123"})
            assert status==303,(name,status)
            cookie=h["Set-Cookie"].split(";")[0]
            status,_,html=req("/cashier" if name=="thungan" else "/orders",cookie=cookie)
            assert status==200
            return cookie,re.search(r'name="csrf" value="([^"]+)"',html)[1],html
        def pay(order,method,session):
            c,t,_=session
            return req(f"/orders/{order}/pay",{"csrf":t,"method_id":str(method),"amount":"1"},c)
        def row(pid):
            with db.connect() as cx:
                return cx.one('SELECT p.*,r."OrderStatus",g."Mode",g."TxnRef",g."ResponseCode",g."TransactionStatus" FROM "Payment" p JOIN "RentalOrder" r ON p."RentalOrderID"=r."RentalOrderID" LEFT JOIN "PaymentGateway" g ON p."PaymentID"=g."PaymentID" WHERE p."PaymentID"=?',(pid,))
        def create_qr(session):
            c,t,_=session
            code,h,_=pay(5,2,session); assert code==303
            loc=h["Location"]; pid=int(loc.split("/")[-1])
            code,_,body=req(loc,cookie=c);assert code==200 and 'title="PENDING"' in body
            route=re.search(r'href="(/vnpay/mock/\d+)"',body)[1]
            code,_,body=req(route,cookie=c); assert code==200 and "Thanh toán bằng QR" in body
            assert "180.000" in body and "KHÔNG CHUYỂN TIỀN THẬT" in body
            qr=re.search(r'src="(/vnpay/mock/\d+/qr.svg)"',body)[1]
            code,h,svg=req(qr,cookie=c)
            assert code==200 and "image/svg+xml" in h["Content-Type"]
            xml=ET.fromstring(svg)
            p=row(pid); matrix=demo_qr_matrix(p);n=len(matrix)
            assert xml.get("viewBox")==f"0 0 {n+8} {n+8}"
            actual=[[False]*n for _ in range(n)]
            commands=xml.find("{http://www.w3.org/2000/svg}path").get("d")
            for x,y,w,w2 in re.findall(r"M(\d+),(\d+)h(\d+)v1h-(\d+)z",commands):
                x,y,w,w2=map(int,(x,y,w,w2))
                assert w==w2 and x>=4 and y>=4 and x+w<=n+4 and y<n+4
                for i in range(w):actual[y-4][x-4+i]=True
            assert actual==matrix
            assert p["TxnRef"] in body and "AMOUNT: 180000 VND" in demo_payload(p)
            assert p["Status"]=="PENDING" and p["OrderStatus"]=="WAITING_PAYMENT"
            return pid,route,qr,svg,body,p
        def cashier_result(pid, val, session):
            c,t,_ = session
            loc = f"/payments/{pid}"
            page = req(loc, cookie=c)[2]
            assert f'action="{loc}/confirm"' in page
            assert "Xác nhận thành công" in page and "Xác nhận thất bại" in page
            assert row(pid)["TxnRef"] in page
            assert loc in req("/cashier", cookie=c)[2]
            code,h,_=req(loc+"/confirm", {"csrf":t,"result":val}, c)
            assert code == 303 and h["Location"] == loc
            assert loc not in req("/cashier",cookie=c)[2]
            assert req(loc+"/confirm", {"csrf":t,"result":val}, c)[0] == 409
            return req(loc,cookie=c)[2]
        try:
            an=login("an"); ca=login("thungan"); bi=login("binh"); cu=login("cuong")
            assert all(x in an[2] for x in ["Honda Vision","Yamaha Grande","150.000","200.000",'title="PAID"','title="WAITING_PAYMENT"'])
            assert "Yamaha Janus" not in an[2]
            assert "TXN-000003" in req("/history",cookie=an[0])[2]
            assert req("/login",{"username":"an","password":"wrong"})[0]==401
            record("UAT01","Đăng nhập, xem đơn và lịch sử","An chỉ thấy #001 150.000 và #003 200.000; không thấy đơn Bình; mật khẩu sai HTTP 401.")
            # Hai yêu cầu đồng thời với hai session, cùng chủ đơn.
            an2=login("an"); gate=Barrier(2)
            def submit(session):
                gate.wait(timeout=5);return pay(3,1,session)
            with ThreadPoolExecutor(2) as ex:
                rr=list(ex.map(submit,[an,an2]))
            code,h,_=next(r for r in rr if r[0]==303)
            pid=int(h["Location"].split("/")[-1]); p=row(pid)
            assert p["Status"]=="PENDING" and p["OrderStatus"]=="WAITING_PAYMENT" and p["Amount"]==200000 and p["ProcessedAt"] is None
            assert 'title="PENDING"' in req(h["Location"],cookie=an[0])[2]
            record("UAT02","Tạo tiền mặt","Payment #"+str(pid)+": 200.000 VND, PENDING, đơn #003 WAITING_PAYMENT; bỏ qua amount=1 từ form.")
            assert sorted(r[0] for r in rr)==[303,409]
            with db.connect() as cx:
                assert cx.one('SELECT COUNT(*) AS n FROM "Payment" WHERE "RentalOrderID"=3 AND "Status" IN (\'PENDING\',\'SUCCESS\')')["n"]==1
            record("UAT03","Hai yêu cầu đồng thời","HTTP 303 và 409; SQLite chỉ có 1 giao dịch hoạt động cho đơn #003.")
            path=f"/payments/{pid}/confirm"
            assert req(path,{"csrf":an[1],"result":"SUCCESS"},an[0])[0]==403
            assert req(path,{"csrf":"wrong","result":"SUCCESS"},ca[0])[0]==403
            assert req(path,{"csrf":ca[1],"result":"SUCCESS"},ca[0])[0]==303
            p=row(pid)
            assert p["Status"]=="SUCCESS" and p["OrderStatus"]=="PAID" and p["ProcessedAt"]
            assert 'title="PAID"' in req(f"/payments/{pid}",cookie=an[0])[2]
            assert req(path,{"csrf":ca[1],"result":"SUCCESS"},ca[0])[0]==409
            record("UAT04","Thu ngân xác nhận","SUCCESS + PAID, ProcessedAt có giá trị. Khách/CSRF sai 403; xác nhận lại 409.")
            failed,route,qr,svg,body,p1=create_qr(bi)
            assert req(qr,cookie=an[0])[0]==404 and req(qr,cookie=ca[0])[0]==403
            assert 'name="decision"' not in body and 'name="result"' not in body
            assert 'Làm mới trạng thái' in body and 'chờ thu ngân' in body
            for decision in ("SUCCESS","FAILED","CANCEL"):
                assert req(route,{"csrf":bi[1],"decision":decision},bi[0])[0]==403
            path=f"/payments/{failed}/confirm"
            for val in ("SUCCESS","FAILED"):
                assert req(path,{"csrf":bi[1],"result":val,"role":"cashier"},bi[0])[0]==403
            assert req(path,{"csrf":"wrong","result":"SUCCESS"},ca[0])[0]==403
            assert row(failed)["Status"]=="PENDING" and row(failed)["ProcessedAt"] is None
            assert json.loads(req("/vnpay/ipn")[2])["RspCode"]=="99"
            assert pay(5,2,bi)[0]==409
            record("B01","Khách không thể tự xác nhận","POST biểu mẫu QR cũ và đường dẫn xác nhận trả 403. Đơn #005 vẫn chờ, giao dịch PENDING. Yêu cầu trùng bị chặn.")
            assert "Thất bại" in cashier_result(failed,"FAILED",ca)
            p=row(failed)
            assert p["Status"]=="FAILED" and p["OrderStatus"]=="WAITING_PAYMENT" and p["ProcessedAt"]
            assert 'title="FAILED"' in req(f"/payments/{failed}",cookie=bi[0])[2]
            record("UAT05","QR mô phỏng thất bại","Thu ngân xác nhận FAILED, đơn #005 vẫn WAITING_PAYMENT. Khách được thử lại.")
            success,route,qr,svg,body,p3=create_qr(bi)
            assert success!=failed and p1["TxnRef"]!=p3["TxnRef"]
            (out/"qr_success.svg").write_text(svg,encoding="utf-8")
            (out/"qr_payload.txt").write_text(demo_payload(p3)+"\n",encoding="utf-8")
            assert "Thành công" in cashier_result(success,"SUCCESS",ca)
            p=row(success)
            assert p["Status"]=="SUCCESS" and p["OrderStatus"]=="PAID" and p["ProcessedAt"]
            assert p["ResponseCode"] is None and p["TransactionStatus"] is None
            assert req(qr,cookie=bi[0])[0]==409
            code,h,_=req(route,cookie=bi[0])
            assert code==303 and h["Location"]==f"/payments/{success}"
            assert pay(5,2,bi)[0]==409
            record("UAT06","Thử lại và thành công","Thu ngân xác nhận SUCCESS, đơn #005 PAID. Mã tham chiếu mới, giữ lần FAILED, không ghi IPN giả.")
            assert req("/orders/5",cookie=an[0])[0]==404
            assert req("/orders/4",cookie=cu[0])[0]==200 and "Đơn đã hủy" in req("/orders/4",cookie=cu[0])[2]
            assert pay(4,1,cu)[0]==409 and pay(1,1,an)[0]==409
            assert req("/cashier",cookie=an[0])[0]==403
            record("UAT07","Phân quyền và đơn không hợp lệ","Sai chủ 404; đơn CANCELLED hoặc PAID không được trả tiền (409); khách vào thu ngân 403.")
            all_hist=req("/history?order_id=5",cookie=bi[0])[2]
            failed_hist=req("/history?order_id=5&status=FAILED",cookie=bi[0])[2]
            ok_hist=req("/history?order_id=5&status=SUCCESS",cookie=bi[0])[2]
            assert all_hist.count("<tr>")==3 and failed_hist.count("<tr>")==2 and ok_hist.count("<tr>")==2
            assert f"/payments/{success}" in ok_hist and f"/payments/{success}" not in failed_hist
            assert "Không có giao dịch phù hợp" in req("/history?order_id=5",cookie=an[0])[2]
            assert 'title="PAID"' in req(f"/payments/{success}",cookie=bi[0])[2]
            assert req("/style.css")[0]==200 and 'name="viewport"' in all_hist
            record("UAT08a","Lọc lịch sử, tải lại","Đơn #005 có 2 giao dịch: 1 FAILED, 1 SUCCESS; bộ lọc đúng; reload vẫn PAID, khác chủ không thấy dữ liệu.")
            record("UAT08b","Màn hình hẹp","Kiểm tra giao diện 390×844 cần chạy riêng với trình duyệt.", "CHƯA CHẠY")
            record("UAT09","PostgreSQL TC01–TC13","Bộ HTTP/SQLite không chạy các ca SQL PostgreSQL.","CHƯA CHẠY")
            record("UAT10","QR mô phỏng, đối chiếu dữ liệu","SVG HTTP hợp lệ, vùng trắng 4 module, matrix khớp; payload đúng 180.000 VND, đơn #005, ref riêng; SUCCESS/PAID. Chưa quét lại bằng điện thoại trong phiên này.")
            with db.connect() as cx:
                rows=cx.all('SELECT p."PaymentID",p."RentalOrderID",p."PaymentMethodID",p."Amount",p."Status",p."ProcessedAt",r."OrderStatus",g."TxnRef",g."ResponseCode",g."TransactionStatus" FROM "Payment" p JOIN "RentalOrder" r ON p."RentalOrderID"=r."RentalOrderID" LEFT JOIN "PaymentGateway" g ON p."PaymentID"=g."PaymentID" ORDER BY p."PaymentID"')
                assert len(rows)==6 and all(r["OrderStatus"]=="PAID" for r in rows if r["RentalOrderID"] in (3,5))
            output={"tested_at_vietnam":datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds"),"python":platform.python_version(),"environment":"HTTP localhost + SQLite mới (không truy cập ngân hàng thật)", "cases":results,"database_rows":rows}
            (out/"results.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print("KẾT QUẢ:", sum(x["result"]=="PASS" for x in results),"PASS,",sum(x["result"]!="PASS" for x in results),"CHƯA CHẠY",flush=True)
        finally:
            server.shutdown();server.server_close();thread.join()
if __name__=="__main__": main()
