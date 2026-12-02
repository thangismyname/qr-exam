"""Nộp toàn bộ ảnh mẫu trong datasets/basic như trang Thu bài, kiểm tra kết quả."""
import os, tempfile
os.environ["QR_DATA_DIR"] = tempfile.mkdtemp()

import csv
from pathlib import Path

from core import db
from core.submit import process_image

DS = Path(__file__).resolve().parents[3] / "datasets" / "basic"
with open(DS / "thi_sinh.csv", encoding="utf-8-sig") as f:
    db.add_students([(r["name"], r["class"], r["qr_code"]) for r in csv.DictReader(f)])

for img in sorted((DS / "bai_lam").glob("*.jpg")):
    code, page = process_image(img.read_bytes())
    print(f"  ✅ {img.name}: {code} trang {page}")

for img in sorted((DS / "bai_lam_loi").glob("*.jpg")):
    try:
        process_image(img.read_bytes())
        raise AssertionError(f"{img.name} phải bị từ chối")
    except ValueError as e:
        print(f"  ❌ {img.name}: {e.args[0]}  (đúng là phải lỗi)")

papers = db.papers_for_grading()
assert len(papers) == 6, len(papers)
assert sorted(len(db.paper_pages(p["anon_code"])) for p in papers) == [3, 4, 4, 4, 4, 4]
assert not db.unmatched_papers()
print("OK")
