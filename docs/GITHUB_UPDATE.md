# Đưa mã nguồn lên GitHub – làm trực tiếp trên main

Kho nhóm: https://github.com/Giang176/Nhom10-VR4-Thanhtoan

## Nếu kho còn trống

Mở VS Code ở thư mục đã giải nén v0.2.1, chứa README.md và app/. Mở Terminal PowerShell, kiểm tra Python và chạy test trước. Sau đó:

```powershell
git init
git add .
git status
git commit -m "Hoan thien module thanh toan truoc VietQR"
git branch -M main
git remote add origin https://github.com/Giang176/Nhom10-VR4-Thanhtoan.git
git push -u origin main
```

Nếu Git yêu cầu định danh, cấu hình tên/email của tài khoản của chính mình. Không đưa mật khẩu, token, tài khoản ngân hàng, .env hay data/ lên repo công khai. Kiểm tra danh sách file trong git status trước commit.

## Nếu kho đã có code

Dùng thư mục repo đã clone, kiểm tra git status và đồng bộ git pull origin main khi thư mục sạch. Chỉ ghép phần sửa đổi cần thiết từ bản v0.2.1. Nếu Sana đã sửa code QR, giữ thay đổi QR và phối hợp ghép các file có chỉnh sửa chung, đặc biệt app/views.py; không chép đè toàn bộ repo.

```powershell
git status
python -m unittest discover -v
git add .
git commit -m "Cap nhat tai lieu va module thanh toan"
git push origin main
```

Khi push bị từ chối do main có commit mới, không force push; đồng bộ và giải quyết xung đột trước. Các bạn đều dùng main, báo nhau trước khi sửa cùng file. Sau khi tích hợp QR, chạy lại test, cập nhật tài liệu và ghi đúng đóng góp thực tế ở RELEASE_NOTES.md; kiểm tra repo ở chế độ đăng xuất trước khi gửi link cho cô.
