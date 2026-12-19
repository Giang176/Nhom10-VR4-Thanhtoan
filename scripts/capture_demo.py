"""Tái lập minh chứng mô phỏng trên Chromium; không mở cổng công khai.
Cài tùy chọn: pip install playwright; python -m playwright install chromium.
Dùng --chromium ĐƯỜNG_DẪN nếu đã có trình duyệt Chromium tương thích.
"""
import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.db import Database
from app.server import make_server
from app.vnpay import GatewayConfig
from playwright.sync_api import sync_playwright, expect
from unittest.mock import patch

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--chromium")
    parser.add_argument("--output",default=str(ROOT/"docs"/"evidence"/"browser"))
    args=parser.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    captures=[]
    def shot(page,name,description):
        page.screenshot(path=str(out/(name+".png")),full_page=True)
        captures.append(f"{name}.png: {description}")
        print("PASS", description, flush=True)
    with TemporaryDirectory() as tmp,patch.dict("os.environ",{"VR4_DEMO_PASSWORD":"demo123"}):
        db=Database(Path(tmp)/"browser.sqlite3")
        srv=make_server(db,port=0,gateway=GatewayConfig())
        thread=Thread(target=srv.serve_forever,daemon=True);thread.start()
        base=f"http://127.0.0.1:{srv.server_port}"
        try:
            with sync_playwright() as pw:
                kwargs={"headless":True}
                if args.chromium: kwargs["executable_path"]=args.chromium
                browser=pw.chromium.launch(**kwargs)
                def login(user,viewport=None):
                    context=browser.new_context(viewport=viewport or {"width":1366,"height":900})
                    page=context.new_page();page.goto(base+"/login")
                    if user=="an": shot(page,"01_login","Trang đăng nhập tài khoản mẫu")
                    page.locator('[name=username]').fill(user);page.locator('[name=password]').fill("demo123")
                    page.get_by_role("button",name="Đăng nhập").click();page.wait_for_load_state("networkidle")
                    return page
                an=login("an")
                expect(an.get_by_text("Yamaha Grande",exact=True)).to_be_visible()
                expect(an.get_by_text("Yamaha Janus",exact=True)).to_have_count(0)
                shot(an,"02_orders","Danh sách đơn thuộc An: #001, #003")
                an.goto(base+"/orders/3")
                expect(an.get_by_text("Phương thức thanh toán",exact=True)).to_be_visible()
                an.locator('input[value="1"][name="method_id"]').check()
                shot(an,"03_cash_method","Chọn tiền mặt, tổng tiền 200.000 đồng")
                an.get_by_role("button",name="Tạo yêu cầu thanh toán").click()
                cash_url=an.url
                expect(an.locator('.receipt .badge.pending')).to_be_visible()
                shot(an,"04_cash_pending","Tạo giao dịch tiền mặt PENDING, chưa thay đổi đơn")
                ca=login("thungan")
                expect(ca.get_by_text("Tiền mặt chờ thu ngân",exact=True)).to_be_visible()
                shot(ca,"05_cashier_queue","Thu ngân: phân nhóm giao dịch chờ")
                ca.goto(cash_url)
                ca.get_by_role("button",name="Xác nhận thành công").click()
                expect(ca.locator('.receipt .badge.success')).to_be_visible()
                expect(ca.locator('.receipt .badge.paid')).to_be_visible()
                shot(ca,"06_cash_success","Thu ngân xác nhận thành công: SUCCESS và PAID")
                an.get_by_role("link",name="Làm mới trạng thái").click()
                expect(an.locator('.receipt .badge.success')).to_be_visible()
                expect(an.locator('.receipt .badge.paid')).to_be_visible()
                shot(an,"07_customer_result","Khách tải lại: trạng thái SUCCESS và PAID")
                bi=login("binh");bi.goto(base+"/orders/5")
                def pay_transfer():
                    bi.locator('input[value="2"][name="method_id"]').check()
                    bi.get_by_role("button",name="Tạo yêu cầu thanh toán").click()
                    expect(bi.locator('.receipt .badge.pending')).to_be_visible()
                    bi.get_by_role("link",name="Hiển thị mã QR").click()
                pay_transfer()
                expect(bi.locator(".qr-visual img")).to_be_visible()
                assert bi.locator(".qr-visual img").evaluate("img => img.complete && img.naturalWidth > 0")
                shot(bi,"08_transfer_mock","Trang QR mô phỏng chuyển khoản")
                def decide(result):
                    expect(bi.locator('button[name="decision"], button[name="result"]')).to_have_count(0)
                    loc="/payments/"+bi.url.split("/")[-1]
                    ca.goto(base+"/cashier")
                    ca.locator('a[href="'+loc+'"]').last.click()
                    expect(ca.get_by_text("Chuyển khoản QR mô phỏng",exact=True)).to_be_visible()
                    shot(ca,"cashier_"+result,"Thu ngân đối chiếu giao dịch QR")
                    ca.locator('button[value="'+result+'"]').click()
                    expect(ca.locator('.receipt .badge.'+result.lower())).to_be_visible()
                    bi.get_by_role("link",name="Làm mới trạng thái").click()
                    expect(bi.locator('.receipt .badge.'+result.lower())).to_be_visible()
                decide("FAILED")
                shot(bi,"09_transfer_failed","Thu ngân xác nhận thất bại")
                bi.goto(base+"/orders/5")
                pay_transfer()
                decide("SUCCESS")
                expect(bi.locator('.receipt .badge.paid')).to_be_visible()
                shot(bi,"10_transfer_success","Thu ngân xác nhận thành công sau khi khách thử lại")
                bi.goto(base+"/history?order_id=5")
                expect(bi.locator('tbody .badge.failed')).to_have_count(1)
                expect(bi.locator('tbody .badge.success')).to_have_count(1)
                expect(bi.locator('tbody tr')).to_have_count(2)
                shot(bi,"11_history","Bộ lọc đơn #005, lưu cả FAILED và SUCCESS")
                an.goto(base+"/payments/2")
                expect(an.get_by_text("Không thể thực hiện (404)",exact=True)).to_be_visible()
                shot(an,"12_denied","An truy cập giao dịch của Bình: 404")
                mobile=login("binh",{"width":390,"height":844})
                expect(mobile.get_by_text("Yamaha Janus",exact=True)).to_be_visible()
                assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                shot(mobile,"13_mobile","Màn hình đơn thuê ở viewport 390×844, không tràn ngang")
                browser.close()
            with db.connect() as cx:
                for order in (3,5):
                    assert cx.one('SELECT "OrderStatus" FROM "RentalOrder" WHERE "RentalOrderID"=?',(order,))["OrderStatus"]=="PAID"
                assert len(cx.all('SELECT * FROM "Payment" WHERE "RentalOrderID"=5'))==2
            (out/"README.md").write_text("# Minh chứng chạy Chromium headless – localhost, dữ liệu mẫu\n\n"+"\n".join("- "+x for x in captures)+"\n\nĐã đối chiếu dữ liệu cuối: đơn 3 và 5 PAID, đơn 5 có hai lần giao dịch. Không phát sinh tiền thật; không thử chuyển tiền thật, PostgreSQL hay VNPAY Sandbox thật.\n",encoding="utf-8")
        finally:
            srv.shutdown();srv.server_close();thread.join()
if __name__=="__main__":
    main()
