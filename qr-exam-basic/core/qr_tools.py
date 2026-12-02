"""Tạo QR, tạo mã phách ngẫu nhiên, đọc và che QR trên ảnh."""
import io
import secrets

import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont

ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # bỏ 0/O/1/I cho dễ đọc
STUDENT_PREFIX = "HS-"
SHEET_PREFIX = "GT-"


def random_code(n=8):
    return "".join(secrets.choice(ALPHA) for _ in range(n))


def anon_code():
    """Mã phách: ngẫu nhiên hoàn toàn, không suy ra được từ tên hay mã QR."""
    s = random_code()
    return f"{s[:4]}-{s[4:]}"


def make_qr(text):
    """Ảnh QR (PIL) mức sửa lỗi H: che/mờ 30% vẫn đọc được."""
    return qrcode.make(text, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=2).get_image()


def _font(size, bold=False):
    # Font có dấu tiếng Việt; không có thì dùng font mặc định của Pillow
    bold_paths = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    for path in (bold_paths if bold else []) + ["/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
                 "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "C:/Windows/Fonts/arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def qr_sheet_pdf(items):
    """items: [(nội dung QR, dòng chữ 1, dòng chữ 2)] → PDF khổ A4, 4×6 mã mỗi trang, để in và cắt dán."""
    W, H, COLS, ROWS = 1240, 1754, 4, 6  # A4 ở 150 dpi
    cw, ch = W // COLS, H // ROWS
    qr_size = 210  # ≈ 3,5 cm khi in
    font = _font(20)
    pages = []
    for start in range(0, len(items), COLS * ROWS):
        page = Image.new("RGB", (W, H), "white")
        draw = ImageDraw.Draw(page)
        for i, (text, line1, line2) in enumerate(items[start:start + COLS * ROWS]):
            x, y = (i % COLS) * cw, (i // COLS) * ch
            draw.rectangle([x + 4, y + 4, x + cw - 4, y + ch - 4], outline="#bbbbbb")  # đường cắt
            page.paste(make_qr(text).resize((qr_size, qr_size)), (x + (cw - qr_size) // 2, y + 12))
            for j, line in enumerate([line1, line2]):
                tw = draw.textlength(line, font=font)
                draw.text((x + (cw - tw) / 2, y + qr_size + 18 + j * 26), line, fill="black", font=font)
        pages.append(page)
    buf = io.BytesIO()
    pages[0].save(buf, "PDF", save_all=True, append_images=pages[1:], resolution=150)
    return buf.getvalue()


def load_image(data):
    """Bytes ảnh (jpg/png) → ảnh OpenCV. Trả về None nếu không phải ảnh."""
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


def read_and_mask(img):
    """Đọc mọi QR trong ảnh và tô đen chỗ có QR.
    Trả về (danh sách nội dung QR, ảnh đã che)."""
    found = {}
    # Thử bộ đọc Aruco (tốt hơn với ảnh chụp) trước, rồi bộ đọc thường
    for detector in [cv2.QRCodeDetectorAruco(), cv2.QRCodeDetector()]:
        ok, texts, points, _ = detector.detectAndDecodeMulti(img)
        if ok and points is not None:
            for text, p in zip(texts, points):
                if text:
                    found.setdefault(text, p)
        if len(found) >= 2:
            break
    masked = img.copy()
    for p in found.values():
        center = p.mean(axis=0)
        bigger = (p - center) * 1.25 + center  # che rộng ra một chút cho chắc
        cv2.fillPoly(masked, [bigger.astype(np.int32)], (0, 0, 0))
    return list(found), masked


def split_codes(texts):
    """Tách QR trong 1 ảnh → (mã thí sinh hoặc None, mã giấy thi, số trang).
    QR giấy thi dạng "GT-XXXXXX/2" (không có "/n" thì là trang 1). Lỗi → ValueError với lý do."""
    sheets = [t for t in texts if t.startswith(SHEET_PREFIX)]
    if len(sheets) != 1:
        raise ValueError(f"Cần đúng 1 QR giấy thi, đọc được {len(sheets)}")
    code, _, page = sheets[0].partition("/")
    if page and not page.isdigit():
        raise ValueError(f"QR giấy thi không hợp lệ: {sheets[0]}")
    page = int(page or 1)
    if page > 1:
        return None, code, page  # trang tự luận: không có QR thí sinh
    students = [t for t in texts if t.startswith(STUDENT_PREFIX)]
    if len(students) != 1:
        raise ValueError(f"Trang 1 cần đúng 1 QR thí sinh, đọc được {len(students)}")
    return students[0], code, 1
