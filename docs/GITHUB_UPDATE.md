# Đưa thay đổi lên nhánh main

Mở thư mục kho đã có .git. Dùng `git status --short` và `git fetch origin` để kiểm tra thay đổi. Nếu nhánh main có cập nhật mới, đồng bộ trước khi ghép. Giữ riêng phần đang làm dở, dữ liệu và cấu hình cục bộ.

Sao chép nội dung các thư mục app, static, tests, scripts, docs cùng README.md và RELEASE_NOTES.md từ gói mới vào đúng thư mục tương ứng. Giữ nguyên .git, data, .env và .venv của kho. Tách các bản nghiệm thu cũ khỏi tài liệu hiện hành. Kiểm tra tên và email tác giả trước khi commit.

```powershell
python -m unittest discover -v
python scripts/acceptance_http.py --output data/uat-check
git status --short
git add -- app static tests scripts docs README.md RELEASE_NOTES.md
git diff --cached --stat
git diff --cached --check
```

Kiểm tra phần đã chọn, loại tệp ngoài phạm vi và dữ liệu riêng. Sau khi kiểm tra đạt, dùng `git commit -m "Chuyen xac nhan thanh toan mo phong cho thu ngan"` rồi `git push origin main`. Kiểm tra GitHub hiển thị commit mới. Không đẩy cưỡng bức khi có cập nhật của thành viên khác.
