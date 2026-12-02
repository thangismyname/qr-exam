"""Kiểm tra phần QR: tạo, đọc, che, tách mã."""
import cv2, numpy as np
from PIL import Image
from core.qr_tools import make_qr, read_and_mask, split_codes, qr_sheet_pdf, anon_code


def fake_photo(student, sheet, angle=0):
    page = Image.new("RGB", (1240, 1754), "white")  # tờ A4 giả
    page.paste(make_qr(student).resize((220, 220)), (200, 200))
    page.paste(make_qr(sheet).resize((220, 220)), (820, 200))
    img = cv2.cvtColor(np.array(page), cv2.COLOR_RGB2BGR)
    m = cv2.getRotationMatrix2D((620, 877), angle, 1)
    return cv2.warpAffine(img, m, (1240, 1754), borderValue=(255, 255, 255))


for angle in [0, 8, -10]:
    texts, masked = read_and_mask(fake_photo("HS-ABCDEFGH", "GT-XYZ234", angle))
    assert split_codes(texts) == ("HS-ABCDEFGH", "GT-XYZ234", 1), texts
    assert read_and_mask(masked)[0] == [], "QR phải bị che hết"

assert split_codes(["GT-XYZ234/3"]) == (None, "GT-XYZ234", 3)
for bad in [["HS-A"], ["GT-XYZ234/1"], ["GT-XYZ234/x"], ["GT-A", "GT-B", "HS-A"]]:
    try:
        split_codes(bad)
        raise AssertionError(bad)
    except ValueError:
        pass

assert len({anon_code() for _ in range(1000)}) == 1000
assert qr_sheet_pdf([("HS-A", "Nguyễn Văn Ấn", "7A")] * 30).startswith(b"%PDF")
print("OK")
