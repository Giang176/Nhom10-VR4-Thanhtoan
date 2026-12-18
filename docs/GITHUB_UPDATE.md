# Cập nhật v0.2.2 lên GitHub – nhánh main

Kho nhóm: https://github.com/Giang176/Nhom10-VR4-Thanhtoan

Bản v0.2.2 đã được push lên main ngày 18/12/2026 tại c1954b2 (trước đó 6a32d30). Bổ sung QR mô phỏng, không dùng tài khoản ngân hàng thật/ảo. Hướng dẫn dưới đây áp dụng cho các lần cập nhật tiếp theo; không tạo repo hoặc git init lại.

1. Chạy thử v0.2.2 trong thư mục giải nén riêng theo QUICK_DEMO.md.
2. Mở terminal trong thư mục Git hiện tại; kiểm tra trạng thái và đồng bộ khi thư mục sạch.

```powershell
git status
git pull --ff-only origin main
git log -5 --oneline
```

3. Sao lưu và ghép các tệp cập nhật từ v0.2.2 vào repo hiện tại. Nếu có commit mới từ lần đồng bộ gần nhất, đối chiếu trước khi chép, không ghi đè thay đổi đồng đội. Giữ nguyên .git và dữ liệu cần lưu.
4. Chạy lại kiểm thử, xem danh sách thay đổi và commit bằng thông tin tác giả thực tế.

```powershell
python -m unittest discover -v
git status
git add app static tests docs scripts README.md RELEASE_NOTES.md
git diff --cached --stat
git commit -m "Tich hop QR mo phong va cap nhat tai lieu v0.2.2"
git push origin main
```

Không commit .env, dữ liệu cá nhân, thư mục data/, .venv/, mật khẩu hay khóa merchant. Nếu push bị từ chối do main có thay đổi, không force push; đồng bộ và giải quyết xung đột trước. Chốt đóng góp theo việc thực tế, kiểm tra repo công khai trước khi gửi link cho cô.
