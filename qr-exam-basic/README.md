# QR Exam — Basic

Bản đơn giản cho dự án STEM lớp 7. Tài liệu: [../docs/QR_EXAM_SIMPLE.md](../docs/QR_EXAM_SIMPLE.md)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

- Mật khẩu trang Công bố mặc định là `admin123`. Đổi bằng: `QR_ADMIN_PASSWORD=matkhaumoi streamlit run app.py`
- Dữ liệu nằm trong `data/` (xoá thư mục này để làm lại kỳ thi mới).
- File tải về từ app (QR, giấy thi, bảng điểm) được lưu thêm 1 bản vào `../results/basic/`
- Công cụ cho giáo viên (tạo dữ liệu thử, kiểm tra tự động): xem `../teacher-tools/basic/`
