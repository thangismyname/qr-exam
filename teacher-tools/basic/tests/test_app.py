"""Chạy thử cả luồng 4 trang trên dữ liệu tạm: thu bài → chấm → công bố → xoá."""
import os, tempfile
os.environ["QR_DATA_DIR"] = tempfile.mkdtemp()
os.environ["QR_RESULTS_DIR"] = tempfile.mkdtemp()

from pathlib import Path

import cv2
from streamlit.testing.v1 import AppTest

from core import db
from core.answer_sheet import essay_page
from core.submit import process_image
from make_test_data import filled_page_one, to_photo

APP = Path(__file__).resolve().parents[3] / "qr-exam-basic"
T = dict(timeout=30)


def page(name):
    return AppTest.from_file(str(APP / name)).run(**T)


def upload(img):
    """Giống trang Thu bài."""
    return process_image(cv2.imencode(".jpg", img)[1].tobytes())[0]


db.add_students([("Nguyễn Văn An", "7A", None), ("Trần Thị Bình", "7A", "HS-CODINH01")])
for bad in [[("Lê C", "7A", "HS-CODINH01")], [("Lê D", "7A", "XX-123")]]:  # trùng mã / sai mẫu
    try:
        db.add_students(bad); raise AssertionError(bad)
    except ValueError:
        pass
assert len(db.list_students()) == 2
an = db.list_students()[0]["qr_code"]

# Bài của An: trang 3 nộp trước, rồi trang 1, trang 2; thiếu trang 4
c3 = upload(to_photo(essay_page("GT-AN0001", 3), 3))
c1 = upload(to_photo(filled_page_one("GT-AN0001", an, "101", ["A"] * 12), -3))
c2 = upload(to_photo(essay_page("GT-AN0001", 2)))
assert c1 == c2 == c3, "3 trang phải cùng mã phách"
assert sorted(db.paper_pages(c1)) == [1, 2, 3]

for bad in [lambda: upload(to_photo(essay_page("GT-AN0001", 2))),                                  # trùng trang
            lambda: upload(to_photo(filled_page_one("GT-OTHER1", an, "101", []))),                # An nộp 2 bài
            lambda: upload(to_photo(filled_page_one("GT-OTHER2", "HS-KHONGCO", "101", [])))]:     # QR lạ
    try:
        bad(); raise AssertionError("phải báo lỗi")
    except ValueError:
        pass

for name in ["app.py", "pages/1_Chuan_bi.py", "pages/2_Thu_bai.py", "pages/3_Cham_bai.py", "pages/4_Cong_bo.py"]:
    at = page(name)
    assert not at.exception, (name, at.exception)

at = page("pages/3_Cham_bai.py")
assert "Nguyễn" not in str(at) and an not in str(at), "Trang chấm không được lộ tên / mã QR"
assert any("Thiếu trang: 4" in w.value for w in at.warning)
at.number_input[0].set_value(6.0).run(**T)
at.number_input[1].set_value(5.0).run(**T)
at.button[0].click().run(**T)
assert at.error and db.papers_for_grading()[0]["essay_score"] is None, "tổng > 10 phải bị chặn"
at.number_input[0].set_value(2.0).run(**T)
at.number_input[1].set_value(5.5).run(**T)
at.button[0].click().run(**T)
assert db.papers_for_grading()[0]["essay_score"] == 5.5

at = page("pages/4_Cong_bo.py")
assert not at.dataframe
at.text_input[0].input("admin123").run(**T)
assert at.dataframe and at.metric[1].value == "7.50" and not at.error
upload(to_photo(essay_page("GT-MOCOI01", 2)))  # bài chỉ có trang 2 → báo chưa ghép được
at = page("pages/4_Cong_bo.py")
at.text_input[0].input("admin123").run(**T)
assert at.error and len(db.unmatched_papers()) == 1

db.save_result("bang_diem.csv", b"x")
assert (db.RESULTS / "bang_diem.csv").read_bytes() == b"x"
db.reset()
assert not db.list_students() and not db.papers_for_grading() and not list(db.IMAGES.glob("*.jpg"))
print("OK")
