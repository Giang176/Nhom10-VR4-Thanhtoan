# Ghi chú phát hành – Thanh toán thuê xe

Trong môi trường trình diễn, cả hai phương thức đều do thu ngân xác nhận. Quy trình này áp dụng US04, AC02 và AC04 của báo cáo giữa kỳ.

## 1. Thành viên và phân công

| Họ tên | MSSV | Nhiệm vụ theo phân công | % đóng góp thực tế |
|---|---|---|---|
| Ngô Hương Giang | 3120224040 | Nhóm trưởng; kiến trúc, CSDL, tích hợp, GitHub | 22% |
| Nguyễn Sơn Chu | 3120224020 | Nghiệp vụ thanh toán và xác nhận của thu ngân | 20% |
| Lê Văn Mạnh | 3120224094 | Giao diện và tra cứu lịch sử | 19% |
| Nguyễn Thanh Trúc | 3120224160 | Tài liệu thiết kế và kiểm thử | 19% |
| Xayyatiew Phoutsana | 3120224184 | Khảo sát QR, hỗ trợ tích hợp và cập nhật kho | 20% |
| **Tổng cộng** | | | **100%** |

Tỷ lệ đóng góp do nhóm chốt; không suy ra chỉ từ số commit.


## 2. Thay đổi

- Khách tạo yêu cầu, xem QR và làm mới trạng thái. Máy chủ chặn cả biểu mẫu chọn kết quả từ bản cũ.
- Thu ngân xem hàng chờ theo phương thức, kiểm tra số tiền và nội dung rồi ghi nhận thành công hoặc thất bại. Áp dụng cả cho giao dịch mẫu #002 chưa có QR.
- Khi một yêu cầu đã được xử lý, xác nhận tiếp theo trả 409. Nếu tiền giao dịch khác tổng đơn, không cho ghi nhận thành công.
- Tách VNPAY Sandbox khỏi dữ liệu mô phỏng. Chuyển khoản Sandbox vẫn cần IPN hợp lệ. Giữ lược đồ hiện có, không cần xóa dữ liệu để nâng cấp.

## 3. Chạy và kiểm tra

Giải nén vào thư mục riêng và chạy RUN_DEMO.bat. Xem [cách chạy hai vai](docs/QUICK_DEMO.md). Có 77 ca Python đạt và 10 kịch bản HTTP/SQLite đạt. [Nhật ký nghiệm thu](docs/evidence/UAT.md) xác nhận thêm UAT08b và UAT09 đã đạt trên máy thành viên; tổng 12/12 kịch bản, trong đó PostgreSQL đạt 13/13 ca SQL. Chưa thực hiện giao dịch qua VNPAY Sandbox.

## 4. Mã nguồn

[Kho của nhóm](https://github.com/Giang176/Nhom10-VR4-Thanhtoan) sử dụng nhánh main. Mã nguồn, tài liệu và minh chứng nghiệm thu cuối kỳ đã được đồng bộ trên nhánh main. Mốc hoàn tất nghiệm thu: commit `0b828b5`.

## Dữ liệu trình diễn mở rộng

SQLite mặc định dùng data/demo9.sqlite3 riêng. Giữ nguyên năm đơn và ba giao dịch giữa kỳ, thêm #006 của An, #007 của Bình, #008 và #009 của Cường. Từng khách có ba đơn. Đơn #003 có giao dịch thất bại nên được xếp riêng ở mục Cần thử lại. Các đơn #005, #006, #009 chưa tạo giao dịch. Bộ lọc không thay đổi trạng thái nghiệp vụ trong CSDL.

Chạy `python -m app.server --midterm` để đối chiếu năm đơn giữa kỳ. Chạy `python scripts/check_demo_orders.py` để kiểm tra ba phiên khách, bộ lọc và xác nhận tiền mặt của thu ngân. Xem [dữ liệu mẫu](README.md).
