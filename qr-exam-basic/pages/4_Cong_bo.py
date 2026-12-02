"""Trang 4 — Công bố: nhập mật khẩu, ghép mã phách với tên, xuất bảng điểm."""
import csv
import io
import os

import streamlit as st

from core import db

st.title("4. Công bố")

# Đổi mật khẩu: đặt biến môi trường QR_ADMIN_PASSWORD trước khi chạy app
if st.text_input("Mật khẩu", type="password") != os.environ.get("QR_ADMIN_PASSWORD", "admin123"):
    st.info("Nhập mật khẩu để xem bảng điểm.")
    st.stop()

rows = [dict(r) for r in db.results()]
scores = [r["Tổng"] for r in rows if r["Tổng"] is not None]

c1, c2, c3 = st.columns(3)
c1.metric("Đã chấm", f"{len(scores)}/{len(rows)}")
c2.metric("Điểm trung bình", f"{sum(scores) / len(scores):.2f}" if scores else "—")
c3.metric("Chưa có bài", sum(r["Mã phách"] is None for r in rows))

st.dataframe(rows, width="stretch")

if orphans := db.unmatched_papers():
    st.error(f"{len(orphans)} bài chưa ghép được với học sinh vì thiếu trang 1 (trang có QR thí sinh). "
             "Tải lại ảnh trang 1 của các bài này ở trang Thu bài.")
    st.dataframe(orphans, width="stretch")

if rows:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
    data = buf.getvalue().encode("utf-8-sig")
    st.download_button("Tải bảng điểm (CSV, mở bằng Excel)", data, "bang_diem.csv", "text/csv",
                       on_click=db.save_result, args=("bang_diem.csv", data))
    st.caption(f"Khi tải, một bản cũng được lưu vào `{db.RESULTS}`")
