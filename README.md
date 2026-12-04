# Ứng dụng Cảnh báo Đột quỵ ở Người trẻ (PyQt6 + XGBoost + MySQL)

Đồ án Cơ sở 1 - Hoàng Đức Qúy - 25DS023 - Ngành Khoa học Dữ liệu (VKU).

# Chức năng chính
- Đăng nhập, đăng ký và khôi phục mật khẩu.
- Nhập 24 chỉ số lối sống & bệnh nền, dự đoán điểm nguy cơ đột quỵ bằng mô hình XGBoost và lưu MySQL.
- Mô phỏng cải thiện lối sống (What-If Simulator).
- Thống kê, biểu đồ biến động nguy cơ theo thời gian (Matplotlib) và quản lý lịch sử.
- Điểm danh hằng tuần nhằm khích lệ theo dõi sức khỏe.

# Hướng dẫn cài đặt & chạy
1. Cài thư viện: `pip install -r requirements.txt`
2. Chạy file `db/schema.sql` trên MySQL Workbench để tạo CSDL `stroke_warning_db`.
3. Cập nhật mật khẩu MySQL tại `DB_CONFIG` trong `db/database.py`.
4. Chạy ứng dụng: `python app/main.py`
