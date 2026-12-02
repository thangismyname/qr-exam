"""Tạo giấy thi 4 trang: trang 1 trắc nghiệm, trang 2–4 tự luận. Mỗi bộ có một QR giấy thi riêng.
QR từng trang có dạng GT-XXXXXX/<số trang> để app gom các trang về cùng một bài."""
from PIL import Image, ImageDraw

from core.qr_tools import SHEET_PREFIX, _font, make_qr, random_code

W, H = 1654, 2339   # A4 ở 200 dpi (1 cm ≈ 79 px)
M = 110             # lề
PAGES = 4
MCQ_COUNT, MCQ_COLS, MCQ_ROWS = 40, 4, 10
MCQ_TOP, MCQ_ROW_H, MCQ_R = 1060, 82, 20
MCQ_COL_W = (W - 2 * M) // MCQ_COLS
TOP = 260           # hàng ô QR

F_TITLE, F_H, F, F_S = _font(46, True), _font(30, True), _font(26), _font(21)


def mcq_bubble(q, k):
    """Tâm ô tô của câu q (1..40), đáp án k (0..3 = A..D)."""
    c, r = divmod(q - 1, MCQ_ROWS)
    return M + c * MCQ_COL_W + 90 + k * 62, MCQ_TOP + 95 + r * MCQ_ROW_H


def dashed_rect(d, box, dash=16, width=3):
    x0, y0, x1, y1 = box
    for x in range(x0, x1, dash * 2):
        d.line([(x, y0), (min(x + dash, x1), y0)], "black", width)
        d.line([(x, y1), (min(x + dash, x1), y1)], "black", width)
    for y in range(y0, y1, dash * 2):
        d.line([(x0, y), (x0, min(y + dash, y1))], "black", width)
        d.line([(x1, y), (x1, min(y + dash, y1))], "black", width)


def center_text(d, x0, x1, y, text, font):
    d.text((x0 + (x1 - x0 - d.textlength(text, font=font)) / 2, y), text, "black", font)


def new_page(page):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    center_text(d, 0, W, H - 85, f"Trang {page}/{PAGES}  ·  Không ghi họ tên, không viết vào ô QR", F_S)
    return img, d


def page_one(code):
    img, d = new_page(1)
    center_text(d, 0, W, 120, "GIẤY LÀM BÀI THI", F_TITLE)
    center_text(d, 0, W, 185, "Kỳ thi: ................................   Môn: ....................   "
                              "Ngày thi: ....../....../..........", F)

    # QR thí sinh (dán sticker) — bên trái
    dashed_rect(d, (M, TOP, M + 340, TOP + 340))
    center_text(d, M, M + 340, TOP + 130, "DÁN QR", F_H)
    center_text(d, M, M + 340, TOP + 175, "THÍ SINH", F_H)

    # QR giấy thi (in sẵn) — bên phải
    img.paste(make_qr(f"{code}/1").resize((300, 300)), (W - M - 320, TOP))
    center_text(d, W - M - 340, W - M, TOP + 305, code, F)

    # Mã đề: học sinh viết 3 chữ số
    x0 = M + 400
    d.text((x0, TOP), "MÃ ĐỀ", "black", F_H)
    for c in range(3):
        d.rectangle([x0 + c * 70, TOP + 50, x0 + c * 70 + 60, TOP + 120], outline="black", width=2)

    # Chữ ký giám thị
    gx0, gx1 = x0 + 230, W - M - 360
    for i, y in enumerate([TOP, TOP + 175]):
        d.rectangle([gx0, y, gx1, y + 160], outline="black", width=2)
        center_text(d, gx0, gx1, y + 8, f"Giám thị {i + 1} (ký)", F_S)

    # Điểm + nhận xét
    top = 650
    d.rectangle([M, top, M + 420, top + 300], outline="black", width=3)
    center_text(d, M, M + 420, top + 12, "ĐIỂM", F_H)
    for i, label in enumerate(["Trắc nghiệm: ............", "Tự luận: .................",
                               "Tổng (số): ...............", "Bằng chữ: ................"]):
        d.text((M + 20, top + 75 + i * 50), label, "black", F)
    d.rectangle([M + 450, top, W - M, top + 300], outline="black", width=3)
    d.text((M + 470, top + 12), "NHẬN XÉT CỦA GIÁO VIÊN", "black", F_H)
    d.text((W - M - 290, top + 16), "GV chấm (ký): ", "black", F_S)
    for y in range(top + 95, top + 290, 50):
        d.line([(M + 470, y), (W - M - 20, y)], "#999999", 1)

    # Phần trắc nghiệm
    d.text((M, MCQ_TOP - 60), "PHẦN I. TRẮC NGHIỆM", "black", F_H)
    d.text((M + 360, MCQ_TOP - 55), "Tô kín một ô cho mỗi câu. Muốn sửa: gạch chéo ô cũ, tô ô mới.", "black", F_S)
    bottom = MCQ_TOP + 60 + MCQ_ROWS * MCQ_ROW_H
    d.rectangle([M, MCQ_TOP, W - M, bottom], outline="black", width=2)
    for c in range(MCQ_COLS):
        x = M + c * MCQ_COL_W
        if c:
            d.line([(x, MCQ_TOP), (x, bottom)], "black", 2)
        for k, L in enumerate("ABCD"):
            cx, _ = mcq_bubble(c * MCQ_ROWS + 1, k)
            center_text(d, cx - 15, cx + 15, MCQ_TOP + 15, L, F_H)
    for q in range(1, MCQ_COUNT + 1):
        cx, cy = mcq_bubble(q, 0)
        d.text((cx - 75, cy - 15), f"{q}.", "black", F)
        for k in range(4):
            x, y = mcq_bubble(q, k)
            d.ellipse([x - MCQ_R, y - MCQ_R, x + MCQ_R, y + MCQ_R], outline="black", width=2)
    return img


def essay_page(code, page):
    img, d = new_page(page)
    img.paste(make_qr(f"{code}/{page}").resize((240, 240)), (W - M - 240, 90))  # ≈ 3 cm, để gom trang
    center_text(d, W - M - 240, W - M, 330, code, F_S)
    d.text((M, 140), "PHẦN II. TỰ LUẬN" + (" (tiếp)" if page > 2 else ""), "black", F_H)
    d.text((M, 195), "Ghi rõ số câu trước khi làm. Cột “Điểm” dành cho giáo viên chấm.", "black", F_S)
    top, bottom, score_w = 370, H - 130, 140
    d.rectangle([M, top, W - M, bottom], outline="black", width=2)
    d.line([(M + score_w, top), (M + score_w, bottom)], "black", 2)
    center_text(d, M, M + score_w, top + 12, "Điểm", F_S)
    for y in range(top + 70, bottom, 70):
        d.line([(M + score_w, y), (W - M, y)], "#999999", 1)
    return img


def make(n, out):
    """Tạo n bộ giấy thi, lưu PDF vào out (đường dẫn hoặc BytesIO)."""
    pages = []
    for _ in range(n):
        code = SHEET_PREFIX + random_code(6)
        pages += [page_one(code)] + [essay_page(code, p) for p in range(2, PAGES + 1)]
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=200)
