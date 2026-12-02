"""Kết nối SQLite (data/exam.db): bảng students, papers (1 bài), pages (ảnh từng trang)."""
import os
import sqlite3
from pathlib import Path

from core.answer_sheet import PAGES
from core.qr_tools import STUDENT_PREFIX, anon_code, random_code

DATA = Path(os.environ.get("QR_DATA_DIR") or Path(__file__).resolve().parent.parent / "data")  # đổi được khi test
IMAGES = DATA / "images"
IMAGES.mkdir(parents=True, exist_ok=True)
# File tải về được lưu thêm 1 bản ở đây
RESULTS = Path(os.environ.get("QR_RESULTS_DIR") or Path(__file__).resolve().parents[2] / "results" / "basic")

con = sqlite3.connect(DATA / "exam.db", check_same_thread=False)
con.row_factory = sqlite3.Row
con.executescript("""
CREATE TABLE IF NOT EXISTS students (
  id       INTEGER PRIMARY KEY,
  name     TEXT NOT NULL,
  class    TEXT,
  qr_code  TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS papers (          -- 1 bộ giấy thi = 1 bài
  sheet_code   TEXT PRIMARY KEY,
  student_id   INTEGER UNIQUE REFERENCES students(id),  -- có khi nhận trang 1
  anon_code    TEXT UNIQUE NOT NULL,
  mcq_score    REAL,                          -- điểm trắc nghiệm (giáo viên nhập)
  essay_score  REAL                           -- điểm tự luận (giáo viên nhập)
);
CREATE TABLE IF NOT EXISTS pages (
  sheet_code  TEXT NOT NULL REFERENCES papers(sheet_code),
  page_no     INTEGER NOT NULL,
  image_path  TEXT NOT NULL,                  -- ảnh đã che QR
  PRIMARY KEY (sheet_code, page_no)
);
""")


def reset():
    """Xoá toàn bộ dữ liệu: học sinh, bài thi, ảnh. Dùng khi làm kỳ thi mới."""
    with con:
        con.executescript("DELETE FROM pages; DELETE FROM papers; DELETE FROM students;")
    for f in IMAGES.glob("*.jpg"):
        f.unlink()


def save_result(filename, data):
    """Lưu 1 bản file tải về vào results/basic/ (dùng làm on_click của st.download_button)."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / filename).write_bytes(data)


# ---------- Học sinh ----------

def add_students(rows):
    """rows: [(name, class, qr_code hoặc None)]. Không có mã thì cấp mã QR ngẫu nhiên.
    Mã sai mẫu hoặc trùng (vd nhập 1 file 2 lần) → ValueError, không thêm ai."""
    rows = [(n, c, q or STUDENT_PREFIX + random_code()) for n, c, q in rows]
    if bad := [q for _, _, q in rows if not q.startswith(STUDENT_PREFIX)]:
        raise ValueError(f"Mã QR thí sinh phải bắt đầu bằng {STUDENT_PREFIX}: {bad[0]}")
    try:
        with con:
            con.executemany("INSERT INTO students(name, class, qr_code) VALUES (?, ?, ?)", rows)
    except sqlite3.IntegrityError:
        raise ValueError("Có mã QR thí sinh bị trùng (file đã nhập rồi?). Không thêm ai.")


def list_students():
    return con.execute("SELECT * FROM students ORDER BY class, name").fetchall()


# ---------- Bài thi ----------

def add_page(sheet_code, page_no, image_bytes, student_qr=None):
    """Nhận 1 trang. Trang 1 phải có QR thí sinh. Trả về mã phách của bài. Lỗi → ValueError."""
    if not 1 <= page_no <= PAGES:
        raise ValueError(f"Số trang {page_no} không hợp lệ")
    if con.execute("SELECT 1 FROM pages WHERE sheet_code = ? AND page_no = ?", (sheet_code, page_no)).fetchone():
        raise ValueError(f"Trang {page_no} của tờ này đã nộp rồi (trùng)")
    student = None
    if page_no == 1:
        student = con.execute("SELECT id FROM students WHERE qr_code = ?", (student_qr,)).fetchone()
        if student is None:
            raise ValueError(f"QR thí sinh {student_qr} không có trong danh sách (đã nhập đúng file danh sách chưa?)")
        if con.execute("SELECT 1 FROM papers WHERE student_id = ?", (student["id"],)).fetchone():
            raise ValueError("Thí sinh này đã có bài rồi (trùng)")

    with con:
        paper = con.execute("SELECT anon_code FROM papers WHERE sheet_code = ?", (sheet_code,)).fetchone()
        code = paper["anon_code"] if paper else anon_code()
        if not paper:  # trang nào tới trước cũng tạo bài; mã phách tạo 1 lần cho cả bài
            con.execute("INSERT INTO papers(sheet_code, anon_code) VALUES (?, ?)", (sheet_code, code))
        if student:
            con.execute("UPDATE papers SET student_id = ? WHERE sheet_code = ?", (student["id"], sheet_code))
        path = IMAGES / f"{code}_p{page_no}.jpg"
        path.write_bytes(image_bytes)
        con.execute("INSERT INTO pages VALUES (?, ?, ?)", (sheet_code, page_no, str(path)))
    return code


def papers_for_grading():
    """CHỈ trả thông tin ẩn danh — không có tên, không có mã QR. Bài chưa chấm lên trước."""
    return [dict(r) for r in con.execute(
        "SELECT anon_code, mcq_score, essay_score FROM papers "
        "ORDER BY essay_score IS NOT NULL, anon_code")]


def paper_pages(code):
    """{số trang: đường dẫn ảnh đã che} của bài có mã phách code."""
    return {r["page_no"]: r["image_path"] for r in con.execute(
        "SELECT page_no, image_path FROM pages JOIN papers USING (sheet_code) WHERE anon_code = ? ORDER BY page_no",
        (code,))}


def set_scores(code, mcq_score, essay_score):
    with con:
        con.execute("UPDATE papers SET mcq_score = ?, essay_score = ? WHERE anon_code = ?",
                    (mcq_score, essay_score, code))


def unmatched_papers():
    """Bài chưa biết của ai (chưa nhận được trang 1 hợp lệ)."""
    return [dict(r) for r in con.execute(
        "SELECT anon_code AS \"Mã phách\", essay_score AS \"Tự luận\", "
        "(SELECT COUNT(*) FROM pages g WHERE g.sheet_code = p.sheet_code) AS \"Số trang\" "
        "FROM papers p WHERE student_id IS NULL ORDER BY anon_code")]


def results():
    """Ghép mã phách ↔ tên (chỉ dùng ở trang Công bố)."""
    return con.execute("""
        SELECT s.name AS "Họ tên", s.class AS "Lớp", p.anon_code AS "Mã phách",
               p.mcq_score AS "Trắc nghiệm", p.essay_score AS "Tự luận", p.mcq_score + p.essay_score AS "Tổng",
               (SELECT COUNT(*) FROM pages g WHERE g.sheet_code = p.sheet_code) AS "Số trang"
        FROM students s LEFT JOIN papers p ON p.student_id = s.id
        ORDER BY s.class, s.name""").fetchall()
