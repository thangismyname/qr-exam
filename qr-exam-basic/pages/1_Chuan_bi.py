"""Trang 1 — Chuẩn bị: nhập danh sách học sinh, in QR thí sinh và giấy thi."""
import csv
import io

import streamlit as st

from core import db
from core.answer_sheet import PAGES, make as make_answer_sheets
from core.qr_tools import qr_sheet_pdf

st.title("1. Chuẩn bị")

# ---- Nhập danh sách học sinh ----
st.subheader("Danh sách học sinh")
st.caption("File CSV có cột `name,class` (họ tên, lớp), có thể thêm cột `qr_code` (mã HS-... cố định). "
           "Cột khác được bỏ qua.")
st.download_button("Tải file CSV mẫu", "name,class\nNguyễn Văn An,7A\nTrần Thị Bình,7A\n".encode("utf-8-sig"),
                   "mau_hoc_sinh.csv", "text/csv")

file = st.file_uploader("Chọn file CSV", type="csv")
if file and st.button("Nhập danh sách"):
    try:
        reader = csv.DictReader(io.StringIO(file.getvalue().decode("utf-8-sig")))
        rows = [(r["name"].strip(), (r.get("class") or "").strip(), (r.get("qr_code") or "").strip())
                for r in reader if (r.get("name") or "").strip()]
        db.add_students(rows)
    except (KeyError, UnicodeDecodeError):
        st.error("File không đúng mẫu: cần cột `name` và lưu dạng UTF-8.")
    except ValueError as e:
        st.error(str(e))
    else:
        st.success(f"Đã thêm {len(rows)} học sinh.")

students = db.list_students()
st.dataframe([{"Họ tên": s["name"], "Lớp": s["class"], "Mã QR": s["qr_code"]} for s in students],
             width="stretch")

# ---- In ----
st.subheader("In")
c1, c2 = st.columns(2)
with c1:
    st.markdown("**QR thí sinh** (in ra, cắt thành sticker)")
    if students:
        pdf = qr_sheet_pdf([(s["qr_code"], s["name"], s["class"] or "") for s in students])
        st.download_button("Tải PDF QR thí sinh", pdf, "qr_thi_sinh.pdf", "application/pdf",
                           on_click=db.save_result, args=("qr_thi_sinh.pdf", pdf))
    else:
        st.info("Chưa có học sinh.")
with c2:
    st.markdown(f"**Giấy thi {PAGES} trang** (mỗi bộ một QR giấy thi riêng)")
    n = st.number_input("Số bộ", 1, 200, max(len(students), 1))
    if st.button("Tạo giấy thi"):
        buf = io.BytesIO()
        with st.spinner("Đang tạo PDF..."):
            make_answer_sheets(n, buf)
        st.session_state.sheet_pdf = buf.getvalue()
    if "sheet_pdf" in st.session_state:
        st.download_button("Tải PDF giấy thi", st.session_state.sheet_pdf, "giay_thi.pdf", "application/pdf",
                           on_click=db.save_result, args=("giay_thi.pdf", st.session_state.sheet_pdf))

# ---- Làm lại từ đầu ----
st.divider()
with st.expander("🗑️ Xoá toàn bộ dữ liệu (làm kỳ thi mới)"):
    st.warning("Xoá hết học sinh, bài thi, ảnh và điểm. Không khôi phục được.")
    if st.checkbox("Tôi hiểu, xoá hết") and st.button("Xoá toàn bộ", type="primary"):
        db.reset()
        st.session_state.clear()
        st.rerun()
