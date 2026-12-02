"""Tạo dữ liệu để test: đề thi PDF (mỗi mã đề 1 file) + ảnh "chụp" bài làm đã tô/viết + vài ảnh lỗi.

Chạy (trong thư mục teacher-tools/basic):
    ../../qr-exam-basic/.venv/bin/python make_test_data.py
Cần trong datasets/basic: thi_sinh.csv (có cột qr_code) và de_thi.json.
"""
import csv
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "qr-exam-basic"))  # để dùng lại code của app

from core.answer_sheet import H, M, MCQ_R, TOP, W, essay_page, mcq_bubble, page_one  # noqa: E402
from core.qr_tools import _font, make_qr  # noqa: E402

INK = "#1f2a6b"  # mực xanh đen


# ---------- Ảnh chụp giả ----------

def to_photo(page, tilt=0.0, scale=1.0):
    """Đặt trang lên nền xám, méo phối cảnh + xoay nhẹ, làm mờ — giống ảnh chụp điện thoại."""
    img = cv2.cvtColor(np.array(page), cv2.COLOR_RGB2BGR)
    src = np.float32([[0, 0], [W, 0], [0, H], [W, H]])
    s = abs(tilt) * 15
    dst = np.float32([[300 + s, 270], [300 + W - s * 2, 300 + s], [270, 320 + H], [330 + W, 290 + H - s]])
    size = (W + 600, H + 600)
    out = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, dst), size,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(190, 190, 190))
    if tilt:
        m = cv2.getRotationMatrix2D((size[0] / 2, size[1] / 2), tilt, 1)
        out = cv2.warpAffine(out, m, size, borderValue=(190, 190, 190))
    out = cv2.GaussianBlur(out, (3, 3), 0)
    return cv2.resize(out, None, fx=scale, fy=scale) if scale != 1 else out


def filled_page_one(sheet, student, version, answers):
    """Trang 1 đã dán QR thí sinh (student=None: quên dán), viết mã đề, tô đáp án ("AB" = tô 2 ô)."""
    page = page_one(sheet)
    if student:
        page.paste(make_qr(student).resize((280, 280)), (140, 290))
    d = ImageDraw.Draw(page)
    dot = lambda cx, cy, r: d.ellipse([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], "#333333")
    for c, ch in enumerate(version):  # viết mã đề vào 3 ô
        d.text((M + 400 + c * 70 + 15, TOP + 58), ch, INK, _font(48))
    for q, a in enumerate(answers, 1):
        for L in a:
            dot(*mcq_bubble(q, "ABCD".index(L)), MCQ_R)
    return page


def written_essay_page(sheet, page_no, lines):
    """Trang tự luận có chữ "viết tay" trên các dòng kẻ."""
    page = essay_page(sheet, page_no)
    d = ImageDraw.Draw(page)
    font = _font(30)
    for i, line in enumerate(lines):
        d.text((M + 160, 370 + 22 + i * 70), line, INK, font)
    return page


# ---------- Đề thi PDF ----------

def exam_pdf(exam, version, out):
    """In đề thi của 1 mã đề ra PDF A4 (tự xuống trang)."""
    F_T, F_B, F = _font(40, True), _font(28, True), _font(28)
    pages, y = [], 0

    def new_page():
        nonlocal y
        pages.append(Image.new("RGB", (W, H), "white"))
        y = 120

    def write(text, font=F, indent=0, gap=12):
        nonlocal y
        d = ImageDraw.Draw(pages[-1])
        words, line = text.split(), ""
        for w in words + [None]:
            if w and d.textlength(f"{line} {w}".strip(), font=font) < W - 2 * M - indent:
                line = f"{line} {w}".strip()
                continue
            if y > H - 160:
                new_page()
                d = ImageDraw.Draw(pages[-1])
            d.text((M + indent, y), line, "black", font)
            y += font.size + gap
            line = w or ""

    new_page()
    write(exam["exam_name"].upper(), F_T)
    write(f"Môn: {exam['subject']} {exam['grade']}  ·  Thời gian: {exam['duration_minutes']} phút  ·  "
          f"MÃ ĐỀ: {version['code']}", F_B, gap=40)
    write("Thí sinh ghi mã đề và tô đáp án trắc nghiệm ở trang 1 của giấy thi; làm tự luận ở trang 2–4.", gap=40)
    mcq = version["multiple_choice"]
    write(f"PHẦN I. TRẮC NGHIỆM ({sum(q['score'] for q in mcq):g} điểm)", F_B, gap=24)
    col_w = (W - 2 * M - 40) // 4
    for q in mcq:
        write(f"Câu {q['no']}. {q['content']}", gap=8)  # font thường: font đậm thiếu ký hiệu ∠ ⊥
        d = ImageDraw.Draw(pages[-1])
        opts = [f"{k}. {v}" for k, v in q["options"].items()]
        if all(d.textlength(o, font=F) < col_w - 20 for o in opts):  # 4 cột thẳng hàng
            for k, o in enumerate(opts):
                d.text((M + 40 + k * col_w, y), o, "black", F)
            y += F.size + 24
        else:
            write("     ".join(opts), indent=40, gap=24)
    y += 20
    write(f"PHẦN II. TỰ LUẬN ({sum(e['max_score'] for e in version['essay']):g} điểm)", F_B, gap=24)
    for e in version["essay"]:
        write(f"Câu {e['no']} ({e['max_score']:g} điểm). {e['content']}", gap=24)
    write("— HẾT —", F_B)
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=200)


# ---------- Bài làm ----------

ESSAY_GOOD = [
    ["Câu 1. a) 3/4 - 1/2·(-1/3) = 3/4 + 1/6 = 9/12 + 2/12 = 11/12", "b) (-0,5)² + √16 = 0,25 + 4 = 4,25", "",
     "Câu 2. a) x = 5/6 - 2/3 = 5/6 - 4/6 = 1/6", "b) |x - 1| = 3", "  x - 1 = 3 ⇒ x = 4", "  x - 1 = -3 ⇒ x = -2"],
    ["Câu 3.  GT: ΔABC, AB = AC, MB = MC.  KL: a) ΔABM = ΔACM  b) AM ⊥ BC", "a) Xét ΔABM và ΔACM có:",
     "  AB = AC (gt), MB = MC (gt), AM là cạnh chung", "  ⇒ ΔABM = ΔACM (c.c.c)",
     "b) Từ a) ⇒ ∠AMB = ∠AMC, mà ∠AMB + ∠AMC = 180°", "  ⇒ ∠AMB = 90° ⇒ AM ⊥ BC"],
    ["Câu 4. Gọi số cây ba tổ là x, y, z.", "  x/3 = y/4 = z/5 = (x+y+z)/(3+4+5) = 48/12 = 4",
     "  ⇒ x = 12, y = 16, z = 20", "Vậy ba tổ trồng 12; 16; 20 cây."],
]
ESSAY_WEAK = [
    ["Câu 1. a) 3/4 - 1/2·(-1/3) = 3/4 - 1/6 = 7/12", "b) (-0,5)² + √16 = -0,25 + 4 = 3,75", "",
     "Câu 2. a) x = 5/6 - 2/3 = 1/6", "b) x - 1 = 3 ⇒ x = 4"],
    ["Câu 3. a) AB = AC, MB = MC, AM chung ⇒ ΔABM = ΔACM", "b) (bỏ trống)"],
    ["Câu 4. 48 : 3 = 16 cây"],
]


def make_submissions(students, exam, out_dir, rng):
    """Mỗi học sinh 4 ảnh; học sinh cuối thiếu trang 4. Trả về số ảnh đã tạo."""
    out_dir.mkdir(parents=True, exist_ok=True)
    versions = exam["versions"]
    count = 0
    for i, s in enumerate(students):
        v = versions[i % len(versions)]
        key = [q["answer"] for q in v["multiple_choice"]]
        wrong = rng.sample(range(len(key)), k=i % 5)  # mỗi em sai 0–4 câu
        answers = [rng.choice([c for c in "ABCD" if c != a]) if j in wrong else a for j, a in enumerate(key)]
        if i == 2:
            answers[0], answers[1] = "AC", ""  # 1 câu tô 2 ô, 1 câu bỏ trống
        sheet = f"GT-T{i + 1:05d}"
        text = ESSAY_GOOD if i % 2 == 0 else ESSAY_WEAK
        pages = [filled_page_one(sheet, s["qr_code"], v["code"], answers)] + \
                [written_essay_page(sheet, n, text[n - 2]) for n in range(2, 5)]
        if i == len(students) - 1:
            pages = pages[:3]  # quên nộp trang 4
        for n, page in enumerate(pages, 1):
            cv2.imwrite(str(out_dir / f"{s['student_no']}_trang{n}.jpg"),
                        to_photo(page, rng.uniform(-5, 5), 0.8), [cv2.IMWRITE_JPEG_QUALITY, 85])
            count += 1
    return count


def make_error_cases(students, exam, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    v = exam["versions"][0]
    key = [q["answer"] for q in v["multiple_choice"]]
    cases = {
        "loi_quen_dan_QR_thi_sinh.jpg": filled_page_one("GT-L0001", None, v["code"], key),
        "loi_QR_thi_sinh_khong_co_trong_danh_sach.jpg": filled_page_one("GT-L0002", "HS-KHONGCO1", v["code"], key),
        "loi_thi_sinh_nop_2_bai.jpg": filled_page_one("GT-L0003", students[0]["qr_code"], v["code"], key),
    }
    for name, page in cases.items():
        cv2.imwrite(str(out_dir / name), to_photo(page, 2, 0.8), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return len(cases)


def main(dataset):
    dataset = Path(dataset)
    with open(dataset / "thi_sinh.csv", encoding="utf-8-sig") as f:
        students = list(csv.DictReader(f))
    assert all(s.get("qr_code") for s in students), "thi_sinh.csv cần cột qr_code"
    exam = json.loads((dataset / "de_thi.json").read_text("utf-8"))
    rng = random.Random(2026)

    for v in exam["versions"]:
        exam_pdf(exam, v, dataset / f"de_thi_{v['code']}.pdf")
    n = make_submissions(students[:6], exam, dataset / "bai_lam", rng)
    e = make_error_cases(students, exam, dataset / "bai_lam_loi")
    print(f"Đề thi: {len(exam['versions'])} PDF · Bài làm: {n} ảnh · Ảnh lỗi: {e} → {dataset}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "datasets" / "basic")
