# Công cụ giáo viên — bản Basic

Không cần cho học sinh. Dùng lại code và thư viện của `../../qr-exam-basic` (chạy bằng Python trong `.venv` của app).

```bash
cd teacher-tools/basic
PY=../../qr-exam-basic/.venv/bin/python

$PY make_test_data.py    # tạo đề thi PDF + 23 ảnh bài làm + 3 ảnh lỗi vào ../../datasets/basic
$PY run_tests.py         # chạy mọi bài kiểm tra (✅ / ❌)
```

| File | Làm gì |
| --- | --- |
| `make_test_data.py` | Đề thi PDF mỗi mã đề, ảnh "chụp" bài làm đã tô/viết (chụp nghiêng), ảnh lỗi để thử |
| `run_tests.py` | Chạy từng file trong `tests/` |
| `tests/test_qr.py` | Tạo, đọc, che QR; tách mã thí sinh / giấy thi |
| `tests/test_app.py` | Cả luồng: thu bài 4 trang → chấm (giấu tên) → công bố → xoá dữ liệu |
| `tests/test_dataset.py` | Nộp toàn bộ ảnh mẫu trong `datasets/basic`, ảnh lỗi phải bị từ chối |
