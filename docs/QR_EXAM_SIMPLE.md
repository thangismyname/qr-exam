# QR Exam — Dự án STEM lớp 7 (bản đơn giản)

> Ý tưởng: dùng **2 mã QR** để chấm thi **giấu tên** (thay cho rọc phách bằng tay).
> - **QR thí sinh**: dán (sticker) lên giấy thi, cho biết bài của ai.
> - **QR giấy thi**: in sẵn trên mỗi tờ giấy thi, mỗi tờ một mã riêng.
>
> Sau khi thu bài, chụp/scan bài → máy tính đọc 2 QR → tạo **mã phách ngẫu nhiên** → **che 2 QR** trên ảnh.
> Giáo viên chỉ thấy ảnh đã che + mã phách khi chấm. Chấm xong máy mới ghép điểm về đúng tên.

---

## 1. Công nghệ dùng (chỉ 1 ngôn ngữ: Python)

| Công cụ | Dùng để làm gì |
| --- | --- |
| Python 3.12 | Ngôn ngữ lập trình duy nhất của dự án |
| Streamlit | Làm giao diện web bằng Python, không cần học HTML/JS |
| SQLite (có sẵn trong Python) | Lưu dữ liệu trong **1 file** `data/exam.db`, không cần cài server |
| `qrcode` | Tạo ảnh mã QR |
| OpenCV (`opencv-python`) | Đọc QR trong ảnh bài thi và che QR lại |

Ảnh bài thi lưu thẳng vào thư mục `data/images/` trên máy.

**Đã bỏ so với bản đầy đủ** (không cần cho lớp 7): Next.js/TypeScript, Prisma, PostgreSQL, Docker, MinIO,
đăng nhập nhiều vai trò, đa ngôn ngữ, hàng đợi worker, đọc ô tô mã đề (OMR), nắn ảnh, cắt từng câu,
kích hoạt giấy thi theo dải, nhật ký audit, phúc khảo, vẽ lời phê lên bài.

---

## 2. Luồng làm việc

```
1. Chuẩn bị : nhập danh sách học sinh → máy tạo QR thí sinh → in ra sticker
              máy tạo N mã QR giấy thi → in lên giấy thi
2. Thi      : học sinh dán sticker QR của mình lên giấy thi rồi làm bài
3. Thu bài  : chụp ảnh (hoặc scan) từng tờ → tải ảnh lên app
              → app đọc 2 QR → tạo mã phách → che 2 QR → lưu ảnh đã che
4. Chấm     : giáo viên chỉ thấy mã phách + ảnh đã che → nhập điểm
5. Công bố  : app ghép mã phách ↔ tên học sinh → bảng điểm
```

| Ai | Biết gì | Không biết gì |
| --- | --- | --- |
| Giáo viên chấm | Mã phách + ảnh bài đã che QR | Bài đó của ai |
| Người quản lý (giáo viên phụ trách) | Toàn bộ, dùng mật khẩu để mở trang Công bố | — |

---

## 3. Cài đặt

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Cấu trúc thư mục:

```
qr-exam-basic/
├── app.py                # trang chủ
├── pages/                # Streamlit tự biến mỗi file thành 1 trang
│   ├── 1_Chuan_bi.py
│   ├── 2_Thu_bai.py
│   ├── 3_Cham_bai.py
│   └── 4_Cong_bo.py
├── core/
│   ├── db.py             # tạo bảng, đọc/ghi SQLite
│   └── qr_tools.py       # tạo QR, đọc QR, che QR
├── data/                 # dữ liệu sinh ra khi chạy
│   ├── exam.db
│   └── images/           # ảnh bài thi đã che
├── requirements.txt
└── README.md
```

Chạy app:

```bash
streamlit run app.py      # mở http://localhost:8501
```

---

## 4. Dữ liệu (2 bảng)

```python
# core/db.py
import sqlite3
con = sqlite3.connect("data/exam.db", check_same_thread=False)
con.executescript("""
CREATE TABLE IF NOT EXISTS students (
  id       INTEGER PRIMARY KEY,
  name     TEXT,
  class    TEXT,
  qr_code  TEXT UNIQUE          -- nội dung QR thí sinh, vd "HS-K7Q2M9XD"
);
CREATE TABLE IF NOT EXISTS papers (
  sheet_code  TEXT PRIMARY KEY, -- nội dung QR giấy thi, vd "GT-7KQ2MX"
  student_id  INTEGER,
  anon_code   TEXT UNIQUE,      -- mã phách ngẫu nhiên, vd "K7Q2-M9XD"
  image_path  TEXT,             -- ảnh đã che QR
  score       REAL              -- NULL = chưa chấm
);
""")
```

---

## 5. Phần xử lý QR (phần chính của dự án)

```python
# core/qr_tools.py
import secrets, cv2, qrcode

ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # bỏ 0/O/1/I cho dễ đọc

def random_code(n=8):
    return "".join(secrets.choice(ALPHA) for _ in range(n))

def anon_code():
    s = random_code()
    return f"{s[:4]}-{s[4:]}"                  # vd K7Q2-M9XD — ngẫu nhiên, không đoán ra tên

def make_qr(text, path):
    qrcode.make(text, error_correction=qrcode.constants.ERROR_CORRECT_H).save(path)

def read_and_mask(image_path, out_path):
    """Đọc mọi QR trong ảnh, tô đen chỗ có QR, lưu ảnh mới. Trả về danh sách nội dung QR."""
    img = cv2.imread(image_path)
    ok, texts, points, _ = cv2.QRCodeDetector().detectAndDecodeMulti(img)
    if not ok:
        return []
    for p in points:
        cv2.fillPoly(img, [p.astype(int)], (0, 0, 0))   # che QR
    cv2.imwrite(out_path, img)
    return list(texts)
```

Phân loại QR theo chữ đầu: `HS-...` là QR thí sinh, `GT-...` là QR giấy thi.

---

## 6. Bốn trang trong `pages/`

Streamlit tự hiện menu bên trái theo tên file trong `pages/`.

1. **Chuẩn bị**
   - Tải file CSV (cột `name,class`) → lưu vào `students`, mỗi em một `qr_code = "HS-" + random_code()`.
   - Nút "Tạo QR thí sinh" và "Tạo N QR giấy thi" (mã ngẫu nhiên `GT-XXXXXX`) → tải PDF để in.
2. **Thu bài**
   - `st.file_uploader` (cho chọn nhiều ảnh).
   - Với mỗi ảnh: `read_and_mask` → phải có đúng 1 mã `HS-` và 1 mã `GT-`.
   - Thiếu mã hoặc giấy thi đã dùng → báo lỗi đỏ để xử lý bằng tay.
   - Đủ → thêm 1 dòng vào `papers` với `anon_code()` mới.
3. **Chấm bài**
   - Lấy bài chưa có điểm, chỉ hiện **mã phách + ảnh đã che**, ô nhập điểm, nút "Lưu".
4. **Công bố** (cần nhập mật khẩu)
   - Ghép `papers` với `students` → bảng tên, lớp, điểm → `st.dataframe` + nút tải CSV.

---

## 7. Kế hoạch làm (khoảng 4 tuần)

- **Tuần 1**: cài Python, Streamlit; tạo và đọc thử mã QR bằng ảnh chụp điện thoại.
- **Tuần 2**: trang Chuẩn bị (nhập danh sách, in QR); thiết kế mẫu giấy thi có chỗ dán sticker.
- **Tuần 3**: trang Thu bài (đọc 2 QR, tạo mã phách, che QR).
- **Tuần 4**: trang Chấm bài + Công bố; thử "thi thật" với 1 nhóm bạn và quay video demo.

---

## 8. Thử nghiệm cần làm

- [ ] Chụp ảnh nghiêng, thiếu sáng, sticker bị nhăn → app vẫn đọc được 2 QR không? (ghi lại tỉ lệ đọc đúng)
- [ ] Ảnh thiếu 1 QR → app báo lỗi, không ghép sai.
- [ ] Tải cùng một tờ 2 lần → app báo trùng.
- [ ] Trang Chấm bài **không** hiện tên học sinh ở bất kỳ đâu.
- [ ] Hai bài khác nhau luôn có mã phách khác nhau.

---

## 9. Cập nhật: giấy thi 4 trang

- **Giấy thi** (`core/answer_sheet.py`): trang 1 có ô dán QR thí sinh, QR giấy thi, ô viết mã đề, ô điểm,
  ô nhận xét và bảng tô 40 câu; trang 2–4 là tự luận. QR giấy thi mỗi trang có dạng `GT-XXXXXX/<số trang>`.
- **Gom trang**: mỗi ảnh là 1 trang; các trang cùng mã `GT-XXXXXX` thuộc cùng 1 bài, cùng 1 mã phách.
  Trang 1 bắt buộc có QR thí sinh. Tải lên theo thứ tự nào cũng được.
- **Chấm bài**: giáo viên xem ảnh đã che, nhập điểm trắc nghiệm và tự luận (tổng ≤ 10); app báo bài thiếu trang.
- **Dữ liệu**: bảng `papers` có `mcq_score`, `essay_score`; bảng `pages` lưu ảnh từng trang.
- **Không tự chấm trắc nghiệm** (đã bỏ cho đơn giản). Mở rộng sau: đọc ô tô bằng OpenCV.
- **Công cụ giáo viên** tách riêng ở `teacher-tools/basic/` (tạo dữ liệu thử, kiểm tra tự động).
