"""Thêm bốn đơn minh họa trên SQLite riêng. Giữ nguyên năm đơn giữa kỳ."""
from datetime import datetime
from .vnpay import GatewayConfig, VN_TZ

EXTRA = [
    (6, 1, "Honda Wave Alpha", 120000, "2026-10-06 09:00:00", "WAITING_PAYMENT"),
    (7, 2, "Yamaha Latte", 210000, "2026-10-07 09:00:00", "PAID"),
    (8, 3, "Yamaha Exciter", 220000, "2026-10-08 09:00:00", "WAITING_PAYMENT"),
    (9, 3, "Honda Future", 160000, "2026-10-09 09:00:00", "WAITING_PAYMENT"),
]

def add_demo_orders(db):
    if db.pg:
        return False
    with db.connect(write=True) as cx:
        base = cx.all('SELECT "RentalOrderID", "CustomerID" FROM "RentalOrder" ORDER BY "RentalOrderID"')
        if [(r["RentalOrderID"],r["CustomerID"]) for r in base] != [(1,1),(2,2),(3,1),(4,3),(5,2)]:
            return False
        for row in EXTRA:
            cx.execute('INSERT INTO "RentalOrder" ("RentalOrderID","CustomerID","VehicleInfo","TotalAmount","OrderDate","OrderStatus") VALUES (?,?,?,?,?,?)',row)
        insert = 'INSERT INTO "Payment" ("RentalOrderID","PaymentMethodID","Amount","PaymentDate","ProcessedAt","Status","TransactionCode") VALUES (?,?,?,?,?,?,?)'
        pid = cx.execute(insert,(7,2,210000,"2026-10-07 09:05:00","2026-10-07 09:12:00","SUCCESS","DEMO-QR-007")).lastrowid
        g = GatewayConfig().new_attempt("127.0.0.1",datetime(2026,10,7,9,5,tzinfo=VN_TZ))
        cx.execute('INSERT INTO "PaymentGateway" ("PaymentID","Mode","TmnCode","TxnRef","CreateDate","ExpireDate","IpAddress") VALUES (?,?,?,?,?,?,?)',
                   (pid,g["Mode"],g["TmnCode"],g["TxnRef"],g["CreateDate"],g["ExpireDate"],g["IpAddress"]))
        cx.execute(insert,(8,1,220000,"2026-10-08 09:05:00",None,"PENDING","DEMO-CASH-008"))
    return True
