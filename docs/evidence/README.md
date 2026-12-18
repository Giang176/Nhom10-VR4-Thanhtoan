# Minh chứng v0.2.2
- docs/test-results.txt: 73/73 test tự động.
- qr_sample.png: raster hóa QR SVG thực tế nhận từ HTTP route cho dữ liệu mẫu An, đơn #003, 200.000đ.
- qr-decode.txt: giải mã độc lập bằng libzbar và đối chiếu payload PASS.
- Hai tệp qr_sample.png và qr-decode.txt là minh chứng giải mã kỹ thuật, không phải ảnh chụp UI/điện thoại.
- Minh chứng thực tế trên máy nhóm ngày 18/12/2026 đã được lưu trong báo cáo cuối kỳ: màn hình QR, trang Return, chi tiết giao dịch, lịch sử, Terminal 73/73 PASS (8,462 giây), Terminal push v0.2.2 từ 6a32d30 lên c1954b2.
- Kết quả QR đơn #003: 200.000đ, giao dịch #004 SUCCESS, đơn PAID, mã IPN mô phỏng 00, lịch sử bảo toàn giao dịch FAILED cũ. Mã tham chiếu khớp từ QR sang chi tiết. Người thao tác xác nhận quét được QR bằng điện thoại; chưa có ảnh kết quả quét trên điện thoại.
- Không phát sinh tiền thật. Chưa chạy PostgreSQL TC01–TC13 cuối kỳ hoặc VNPAY Sandbox chính thức.
