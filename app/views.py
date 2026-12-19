"""HTML render phía server, escape toàn bộ dữ liệu động."""
from html import escape
from .demo_qr import transfer_reference

def e(value):
    return escape(str(value if value is not None else "—"), quote=True)

def vnd(value):
    from decimal import Decimal
    amount = Decimal(str(value))
    formatted = f"{amount:,.0f}" if amount == amount.to_integral_value() else f"{amount:,.2f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".") + " ₫"

LABELS = {"PENDING":"Đang chờ", "SUCCESS":"Thành công", "FAILED":"Thất bại",
          "PAID":"Đã thanh toán", "WAITING_PAYMENT":"Chờ thanh toán", "CANCELLED":"Đã hủy"}
def badge(status):
    if not status:
        return '<span class="muted">Chưa có giao dịch</span>'
    return f'<span class="badge {e(status.lower())}" title="{e(status)}">{e(LABELS.get(status,status))}</span>'

def csrf(actor):
    return f'<input type="hidden" name="csrf" value="{e(actor["csrf"])}">'

def layout(title, content, actor=None, active=""):
    if actor:
        home = "/orders" if actor["role"] == "customer" else "/cashier"
        home_label = "Đơn thuê của tôi" if actor["role"] == "customer" else "Xác nhận thanh toán"
        link = lambda href, label, key: f'<a class="{"selected" if key==active else ""}" href="{href}">{label}</a>'
        nav = f'''<nav><div class="brand"><span class="logo">VR</span><div>Vehicle Rental<small>Module thanh toán</small></div></div>
        <div class="navlinks">{link(home,home_label,"home")}{link("/history","Lịch sử giao dịch","history")}</div>
        <div class="identity"><span>{e(actor["name"])}</span><small>{'Khách hàng' if actor['role']=='customer' else 'Thu ngân'}</small></div>
        <form method="post" action="/logout">{csrf(actor)}<button class="outline" type="submit">Đăng xuất</button></form></nav>'''
    else:
        nav = '<nav><div class="brand"><span class="logo">VR</span><div>Vehicle Rental<small>Module thanh toán</small></div></div></nav>'
    return f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{e(title)} | Vehicle Rental</title><link rel="stylesheet" href="/style.css"></head><body>{nav}
    <main>{content}</main><footer>Nhóm 10 · Công nghệ phần mềm · Thanh toán mô phỏng, không phát sinh tiền thật.</footer></body></html>'''

def login(error="",sandbox=False):
    msg = f'<div class="alert">{e(error)}</div>' if error else ""
    password_note="Mật khẩu demo do nhóm cấu hình" if sandbox else "demo123"
    return layout("Đăng nhập", f'''<div class="login-grid"><section class="login-intro">
    <div class="eyebrow">PROJECT 2 · MODULE 4</div><h1>Quản lý thanh toán thuê xe</h1>
    <p>Tra cứu đơn thuê, lựa chọn phương thức thanh toán và theo dõi kết quả xác nhận.</p>
    <div class="steps"><div><b>01</b> Chọn đơn thuê phù hợp</div><div><b>02</b> Tạo yêu cầu thanh toán</div><div><b>03</b> {"Thu ngân xác nhận tiền mặt, cổng xác nhận chuyển khoản" if sandbox else "Thu ngân xác nhận kết quả thanh toán"}</div></div></section>
    <section class="panel login-panel"><h2>Đăng nhập</h2><p class="muted">Sử dụng tài khoản mô phỏng để trải nghiệm.</p>{msg}
    <form method="post" action="/login"><label>Tên đăng nhập<input name="username" required autocomplete="username" placeholder="an"></label>
    <label>Mật khẩu<input type="password" name="password" required autocomplete="current-password" placeholder="••••••••"></label>
    <button type="submit" class="primary full">Đăng nhập</button></form>
    <div class="demo"><strong>Tài khoản thử nghiệm</strong><dl><dt>an</dt><dd>Nguyễn Văn An</dd><dt>binh</dt><dd>Trần Thị Bình</dd><dt>cuong</dt><dd>Lê Văn Cường</dd><dt>Thu ngân</dt><dd>thungan</dd><dt>Mật khẩu</dt><dd>{e(password_note)}</dd></dl></div>
    </section></div>''')

def header(title, description):
    return f'<div class="heading"><h1>{e(title)}</h1><p class="muted">{e(description)}</p></div>'

def orders(actor, rows, selected="all", sandbox=False):
    labels = {"all":"Tất cả", "open":"Cần thanh toán", "retry":"Cần thử lại", "pending":"Chờ xác nhận",
              "paid":"Đã thanh toán", "cancelled":"Đã hủy"}
    def group(r):
        if r["OrderStatus"] == "CANCELLED":
            return "cancelled"
        if r["OrderStatus"] == "PAID":
            return "paid"
        if r["PaymentStatus"] == "FAILED":
            return "retry"
        return "pending" if r["PaymentStatus"] == "PENDING" else "open"

    def card(r):
        key = group(r)
        if key == "pending":
            hint = "Đang chờ kết quả thanh toán." if sandbox else "Đang chờ thu ngân xác nhận."
            action = "Xem trạng thái"
        elif key == "paid":
            hint, action = "Đã thanh toán đủ.", "Xem giao dịch"
        elif key == "cancelled":
            hint, action = "Đơn đã hủy, không cần thanh toán.", "Xem chi tiết"
        elif r["PaymentStatus"] == "FAILED":
            hint, action = "Lần trước thất bại. Bạn có thể thử lại.", "Thanh toán lại"
        else:
            hint, action = "Chưa tạo yêu cầu thanh toán.", "Thanh toán"
        method = r.get("LastMethod")
        if method:
            hint = method + " · " + hint
        oid = r["RentalOrderID"]
        return f'''<article class="panel order-card"><div class="row"><span class="eyebrow">ĐƠN #{oid:03}</span>
        <span class="badge {key}" title="{e(r['OrderStatus'])}">{labels[key]}</span></div>
        <h2>{e(r["VehicleInfo"])}</h2><div class="amount">{vnd(r["TotalAmount"])}</div>
        <p class="muted">Ngày đặt: {e(r["OrderDate"])}</p><div class="line"></div>
        <p>{hint}</p><a class="primary" href="/orders/{oid}">{action}</a></article>'''

    if selected not in labels:
        selected = "all"
    groups = {k:[] for k in labels}
    for r in rows:
        groups[group(r)].append(r)
    groups["all"] = groups["open"] + groups["retry"] + groups["pending"] + groups["paid"] + groups["cancelled"]
    filters = "".join(f'<a class="order-filter" href="/orders?show={key}" aria-current="{"page" if selected==key else "false"}"><span>{label}</span><strong>{len(groups[key])}</strong></a>'
                      for key,label in labels.items())
    title = f'Đơn thuê của {actor["name"]}'
    unpaid = groups["open"] + groups["retry"]
    desc = (f'{len(unpaid)} đơn có thể thanh toán hoặc thử lại · {vnd(sum(r["TotalAmount"] for r in unpaid))}'
            if unpaid else 'Không có đơn cần thanh toán ngay.')
    if groups["pending"]:
        desc += f' · {len(groups["pending"])} đơn đang chờ xác nhận'
    cards = "".join(card(r) for r in groups[selected]) or '<p>Không có đơn trong nhóm này.</p>'
    return layout(title, header(title,desc) +
                  f'<div class="order-filters" role="group" aria-label="Lọc theo trạng thái">{filters}</div>'
                  f'<div class="grid">{cards}</div>',actor,"home")

def order_detail(actor, order, latest, methods, gateway_mode="mock"):
    details = f'''<div class="panel"><div class="row"><h2>{e(order["VehicleInfo"])}</h2>{badge(order["OrderStatus"])}</div>
    <dl><dt>Mã đơn</dt><dd>#{order["RentalOrderID"]:03}</dd><dt>Ngày đặt</dt><dd>{e(order["OrderDate"])}</dd><dt>Tổng tiền phải trả</dt><dd class="amount">{vnd(order["TotalAmount"])}</dd></dl>
    <div class="line"></div><h3>Giao dịch mới nhất</h3>'''
    if latest:
        details += f'<p>{badge(latest["Status"])}</p><p class="code">{e(latest["TransactionCode"])}</p><a href="/payments/{latest["PaymentID"]}">Xem kết quả giao dịch →</a>'
    else:
        details += '<p class="muted">Chưa có giao dịch.</p>'
    details += '</div>'
    if order["CanPay"] and methods:
        radios = ''.join(f'<label class="method"><input type="radio" name="method_id" value="{m["PaymentMethodID"]}" required><span><strong>{e(m["MethodName"])}</strong><small>{"Thu ngân ghi nhận tiền mặt" if m["MethodName"]=="Tiền mặt" else "Thanh toán qua VNPAY Sandbox" if gateway_mode=="sandbox" else "Xem mã QR mô phỏng và chờ thu ngân xác nhận"}</small></span></label>' for m in methods)
        payment = f'''<div class="panel"><h2>Phương thức thanh toán</h2><p class="muted">Chọn một phương thức khả dụng.</p>
        <form action="/orders/{order["RentalOrderID"]}/pay" method="post">{csrf(actor)}{radios}
        <div class="total row"><span>Tổng thanh toán</span><strong>{vnd(order["TotalAmount"])}</strong></div>
        <button class="primary full" type="submit">Tạo yêu cầu thanh toán</button></form>
        <p class="note">{"Thu ngân xác nhận tiền mặt. VNPAY Sandbox xác nhận chuyển khoản qua IPN." if gateway_mode=="sandbox" else "Cả hai phương thức đều cần thu ngân xác nhận. Không chuyển tiền thật."}</p></div>'''
    else:
        if order["OrderStatus"] == "PAID":
            reason = "Đơn đã thanh toán. Không thể tạo thêm giao dịch."
        elif order["OrderStatus"] == "CANCELLED":
            reason = "Đơn đã hủy, không thể thanh toán."
        elif latest and latest["Status"] == "PENDING":
            reason = "Đơn đang có giao dịch chờ xử lý. Xem giao dịch hiện tại để theo dõi kết quả."
        elif not methods:
            reason = "Hiện không có phương thức thanh toán khả dụng."
        else:
            reason = "Đơn không đủ điều kiện thanh toán."
        payment = f'<div class="panel"><h2>Thanh toán</h2><p class="note">{e(reason)}</p></div>' 
    return layout("Chi tiết đơn",'<a class="back" href="/orders">← Quay lại đơn thuê</a>'+header("Chi tiết thanh toán",f'Đơn thuê #{order["RentalOrderID"]:03}')+f'<div class="grid">{details}{payment}</div>',actor,"home")

def payment_detail(actor, p, gateway_url=None, gateway_mode='mock'):
    result = f'''<div class="panel receipt"><div class="row"><span class="eyebrow">GIAO DỊCH #{p["PaymentID"]:03}</span>{badge(p["Status"])}</div>
    <div class="amount">{vnd(p["Amount"])}</div><p class="code">{e(p["TransactionCode"])}</p><div class="line"></div>
    <dl><dt>Đơn thuê</dt><dd>#{p["RentalOrderID"]:03} · {e(p["VehicleInfo"])}</dd>
    <dt>Khách hàng</dt><dd>{e(p["FullName"])}</dd><dt>Phương thức</dt><dd>{e(p["MethodName"])}</dd>
    <dt>Thời gian tạo</dt><dd>{e(p["PaymentDate"])}</dd><dt>Thời gian xác nhận</dt><dd>{e(p["ProcessedAt"])}</dd>
    <dt>Trạng thái đơn</dt><dd>{badge(p["OrderStatus"])}</dd></dl>'''
    if p["Mode"] == "mock":
        result += f'''<div class="line"></div><h3>Chuyển khoản QR mô phỏng</h3>
        <dl><dt>Nội dung giao dịch</dt><dd class="code">{e(transfer_reference(p))}</dd>
        <dt>Mã tham chiếu</dt><dd class="code">{e(p["TxnRef"])}</dd></dl>'''
    elif p["Mode"] == "sandbox":
        mode_name="VNPAY Sandbox"
        result+=f'''<div class="line"></div><h3>Kết nối thanh toán trực tuyến</h3>
        <dl><dt>Cổng thanh toán</dt><dd>{e(mode_name)}</dd><dt>Mã tham chiếu</dt><dd class="code">{e(p["TxnRef"])}</dd>
        <dt>Mã giao dịch tại cổng</dt><dd>{e(p["GatewayTransactionNo"])}</dd><dt>Mã phản hồi IPN</dt><dd>{e(p["ResponseCode"])}</dd>
        <dt>Trạng thái từ cổng</dt><dd>{e(p["TransactionStatus"])}</dd></dl>'''
    elif p["MethodName"]=="Chuyển khoản":
        result+='<p class="note">Chuyển khoản mẫu không có mã QR. Đối chiếu theo mã giao dịch và số tiền.</p>'
    
    if p["Status"] == "PENDING":
        pid = p["PaymentID"]
        sandbox = p["Mode"] == "sandbox"
        manual = (p["MethodName"] == "Tiền mặt" or gateway_mode == "mock") and not sandbox
        if actor["role"] == "cashier" and manual:
            check = ("Kiểm tra số tiền mặt đã nhận." if p["MethodName"] == "Tiền mặt"
                     else "Đối chiếu mã đơn, số tiền và nội dung chuyển khoản mô phỏng.")
            result += f'''<div class="line"></div><h3>Thu ngân xác nhận thanh toán</h3>
            <p>{check} Chỉ xác nhận thành công khi đã nhận đủ tiền trong mô phỏng.</p>
            <form class="actions" action="/payments/{pid}/confirm" method="post">{csrf(actor)}
              <button type="submit" class="primary" name="result" value="SUCCESS">Xác nhận thành công</button>
              <button type="submit" class="danger" name="result" value="FAILED">Xác nhận thất bại</button>
            </form>'''
        else:
            if sandbox:
                note = "Đang chờ phản hồi IPN hợp lệ từ VNPAY Sandbox. Không thể xác nhận thủ công."
            elif manual:
                note = "Đang chờ thu ngân xác nhận. Tạo yêu cầu hoặc quét mã QR chưa làm thay đổi trạng thái đơn." if p["Mode"] else "Đang chờ thu ngân xác nhận thanh toán."
            else:
                note = "Giao dịch này chỉ xử lý trong chế độ mô phỏng cục bộ."
            result += f'<p class="note">{e(note)}</p>'
            if gateway_url:
                label = "Mở VNPAY Sandbox" if sandbox else "Hiển thị mã QR"
                result += f'<p><a class="primary" href="{e(gateway_url)}">{label} →</a></p>'
            elif sandbox and actor["role"] == "customer":
                result += '<p class="muted">Liên kết đã hết hạn hoặc cấu hình không khớp.</p>'
            result += f'<a class="outline" href="/payments/{pid}">Làm mới trạng thái</a>'
    elif p["Status"]=="FAILED" and actor["role"]=="customer":
        result += f'<a class="primary" href="/orders/{p["RentalOrderID"]}">Kiểm tra và thanh toán lại</a>'
    cashier_view = actor["role"] == "cashier"
    back = ('<a class="back" href="/cashier">← Danh sách chờ xác nhận</a>' if cashier_view
            else '<a class="back" href="/history">← Lịch sử giao dịch</a>')
    return layout("Chi tiết giao dịch", back + header("Chi tiết giao dịch",
                  "Theo dõi trạng thái và thông tin thanh toán.") + result + '</div>',
                  actor, "home" if cashier_view else "history")

def table(rows, actor):
    if not rows:
        return '<div class="empty">Không có giao dịch phù hợp.</div>'
    items = ''.join(f'''<tr><td><a href="/payments/{r["PaymentID"]}" class="code">{e(r["TransactionCode"])}</a><small>Đơn #{r["RentalOrderID"]:03} · {e(r["VehicleInfo"])}</small></td>
    {f'<td>{e(r["FullName"])}</td>' if actor["role"]=="cashier" else ""}
    <td>{e(r["MethodName"])}{f'<small>{"VNPAY Sandbox" if r["Mode"]=="sandbox" else "QR mô phỏng"}</small>' if r["Mode"] else ""}</td><td class="money">{vnd(r["Amount"])}</td><td>{badge(r["Status"])}</td>
    <td>{e(r["PaymentDate"])}</td><td><a href="/payments/{r["PaymentID"]}">Chi tiết →</a></td></tr>''' for r in rows)
    return f'''<div class="table-wrap"><table><thead><tr><th>Giao dịch</th>{'<th>Khách hàng</th>' if actor["role"]=="cashier" else ""}
    <th>Phương thức</th><th>Số tiền</th><th>Trạng thái</th><th>Thời gian tạo</th><th></th></tr></thead><tbody>{items}</tbody></table></div>'''

def history(actor, rows, order_id=None, status=None):
    options = ''.join(f'<option value="{k}" {"selected" if status==k else ""}>{v}</option>' for k,v in LABELS.items() if k in ("PENDING","SUCCESS","FAILED"))
    filters = f'''<form class="filters" method="get" action="/history"><label>Mã đơn<input type="number" min="1" name="order_id" value="{e(order_id or "")}" placeholder="Tất cả"></label>
    <label>Trạng thái<select name="status"><option value="">Tất cả</option>{options}</select></label><button class="primary">Lọc</button><a href="/history">Đặt lại</a></form>'''
    return layout("Lịch sử giao dịch",header("Lịch sử giao dịch","Xem tất cả các lần thanh toán, kể cả giao dịch thất bại.")+f'<div class="panel">{filters}<div class="line"></div><p class="muted">{len(rows)} giao dịch</p>{table(rows,actor)}</div>',actor,"history")

def cashier(actor, rows, gateway_mode="mock"):
    cash = [r for r in rows if r["MethodName"] == "Tiền mặt"]
    transfers = [r for r in rows if r["MethodName"] == "Chuyển khoản" and r["Mode"] != "sandbox"]
    sandbox = [r for r in rows if r["Mode"] == "sandbox"]
    groups = [("Tiền mặt chờ thu ngân", "Chọn Chi tiết để xác nhận khoản tiền mặt đã thu.", cash)]
    if gateway_mode == "mock":
        groups.append(("Chuyển khoản chờ thu ngân",
                       "Mở Chi tiết, đối chiếu thông tin chuyển khoản rồi xác nhận kết quả.", transfers))
    elif transfers:
        groups.append(("Chuyển khoản mô phỏng", "Chỉ xử lý trong chế độ mô phỏng cục bộ.", transfers))
    if sandbox or gateway_mode == "sandbox":
        groups.append(("VNPAY Sandbox", "Chỉ theo dõi. Giao dịch cần IPN đã xác minh.", sandbox))
    sections = []
    for title, description, group in groups:
        sections.append(f'<section class="panel queue-section"><div class="row"><h2>{e(title)}</h2><span class="badge pending">{len(group)} giao dịch</span></div><p class="muted">{e(description)}</p>{table(group,actor)}</section>')
    refresh = '<a class="outline refresh" href="/cashier">Làm mới danh sách</a>'
    return layout("Thu ngân", header("Xác nhận thanh toán", "Kiểm tra mã đơn, khách hàng và số tiền trước khi xác nhận.") +
                  refresh + "".join(sections), actor, "home")

def error_page(status, message, actor):
    return layout("Thông báo",header(f"Không thể thực hiện ({status})",message)+
        '<a class="primary" href="/">Về trang chính</a>',actor)


def mock_gateway(actor, p):
    return layout("Thanh toán QR mô phỏng",f'''<a class="back" href="/payments/{p["PaymentID"]}">← Về giao dịch</a>
    {header("Thanh toán bằng QR","Quét mã để kiểm tra thông tin giao dịch thuê xe trong môi trường mô phỏng.")}
    <div class="qr-checkout panel">
      <section class="qr-visual">
        <span class="qr-tag">QR DEMO · KHÔNG CHUYỂN TIỀN THẬT</span>
        <img src="/vnpay/mock/{p["PaymentID"]}/qr.svg" width="320" height="320" alt="Mã QR thông tin chuyển khoản mô phỏng">
        <p class="muted">Dùng camera hoặc ứng dụng quét QR để đọc thông tin đơn và số tiền.</p>
      </section>
      <section class="qr-details">
        <span class="eyebrow">VEHICLE RENTAL · NHÓM 10</span>
        <h2>Thông tin thanh toán</h2><div class="amount">{vnd(p["Amount"])}</div>
        <dl><dt>Đơn thuê</dt><dd>#{p["RentalOrderID"]:03} · {e(p["VehicleInfo"])}</dd>
        <dt>Đơn vị nhận</dt><dd>Vehicle Rental (mô phỏng)</dd>
        <dt>Nội dung giao dịch</dt><dd class="code">{e(transfer_reference(p))}</dd>
        <dt>Mã tham chiếu</dt><dd class="code">{e(p["TxnRef"])}</dd>
        <dt>Trạng thái</dt><dd>{badge(p["Status"])}</dd></dl>
        <p class="note"><strong>Đang chờ thu ngân xác nhận.</strong> Quét mã chỉ để kiểm tra thông tin. Không chuyển tiền thật.</p>
        <a class="primary full" href="/payments/{p["PaymentID"]}">Làm mới trạng thái</a>
      </section>
    </div>''',actor,"history")

def gateway_return(actor,p,mode):
    label="VNPAY Sandbox"
    if not p:
        body='<p>Đã nhận phản hồi có chữ ký hợp lệ. Đăng nhập để kiểm tra trạng thái giao dịch của bạn.</p><a class="primary" href="/login">Đăng nhập</a>'
    else:
        body=f'''<div class="row"><span>Trạng thái đã ghi trong CSDL</span>{badge(p["Status"])}</div>
        <div class="amount">{vnd(p["Amount"])}</div><p class="code">{e(p["TransactionCode"])}</p>
        <p>Trang quay lại không tự cập nhật kết quả. Nếu giao dịch còn PENDING, hãy làm mới chi tiết để chờ IPN.</p>
        <a class="primary" href="/payments/{p["PaymentID"]}">Xem giao dịch và cập nhật trạng thái →</a>'''
    return layout("Kết quả từ cổng",header("Trở về từ "+label,"Đối chiếu kết quả đã ghi nhận tại hệ thống.")+f'<section class="panel receipt">{body}</section>',actor,"history")
