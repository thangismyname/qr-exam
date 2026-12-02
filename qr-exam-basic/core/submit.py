"""Xử lý 1 ảnh bài thi: đọc QR → che QR → lưu vào đúng bài."""
import cv2

from core import db
from core.qr_tools import load_image, read_and_mask, split_codes


def process_image(data):
    """data: bytes ảnh. Trả về (mã phách, số trang). Lỗi → ValueError(lý do, ảnh đã che hoặc None)."""
    img = load_image(data)
    if img is None:
        raise ValueError("Không mở được ảnh", None)
    texts, masked = read_and_mask(img)
    try:
        student_qr, sheet_code, page = split_codes(texts)
        code = db.add_page(sheet_code, page, cv2.imencode(".jpg", masked)[1].tobytes(), student_qr)
    except ValueError as e:
        raise ValueError(str(e), masked)
    return code, page
