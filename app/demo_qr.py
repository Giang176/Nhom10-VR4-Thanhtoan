"""QR chứa thông tin giao dịch MÔ PHỎNG, tuyệt đối không phải QR ngân hàng."""
from decimal import Decimal
from .vendor.qrencoder import QRCode, QRErrorCorrectLevel

def transfer_reference(payment):
    return f"VR4 {payment['RentalOrderID']:03d} {payment['TxnRef'][-12:]}"

def demo_payload(payment):
    if payment.get("Mode") != "mock":
        raise ValueError("QR này chỉ dùng cho giao dịch mô phỏng cục bộ.")
    amount=Decimal(str(payment["Amount"]))
    amount_str=format(amount.normalize(), "f")
    return "\n".join((
        "VEHICLE RENTAL - N10 | DEMO ONLY | NO REAL PAYMENT",
        "RECEIVER: VEHICLE RENTAL (DEMO)",
        f"ORDER: {payment['RentalOrderID']:03d}",
        f"AMOUNT: {amount_str} VND",
        f"CONTENT: {transfer_reference(payment)}",
        f"REF: {payment['TxnRef']}",
    ))

def demo_qr_matrix(payment):
    qr=QRCode(None,QRErrorCorrectLevel.M)
    qr.addData(demo_payload(payment))
    qr.make()
    return [[bool(cell) for cell in row] for row in qr.modules]

def demo_qr_svg(payment):
    matrix=demo_qr_matrix(payment)
    size=len(matrix)+8  # Quiet zone: 4 modules around QR.
    # Build path as contiguous row runs. No scripts, external resources or text from client.
    cells=[]
    for y,row in enumerate(matrix,4):
        start=None
        for i,value in enumerate(row+[False],4):
            if value and start is None:
                start=i
            elif not value and start is not None:
                w=i-start
                cells.append(f"M{start},{y}h{w}v1h-{w}z")
                start=None
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
            f'width="320" height="320" shape-rendering="crispEdges">'
            f'<rect width="{size}" height="{size}" fill="#ffffff"/>'
            f'<path d="{"".join(cells)}" fill="#101820"/></svg>')
