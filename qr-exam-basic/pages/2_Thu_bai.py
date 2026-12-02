"""Trang 2 — Thu bài: tải ảnh từng trang, đọc QR, gom trang theo giấy thi, che QR."""
import streamlit as st

from core.answer_sheet import PAGES
from core.submit import process_image

st.title("2. Thu bài")
st.caption(f"Mỗi ảnh = 1 trang, chụp rõ thấy trọn tờ. Mỗi bài {PAGES} trang, "
           "tải lên theo thứ tự nào cũng được.")

files = st.file_uploader("Chọn ảnh bài thi", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
if files and st.button(f"Xử lý {len(files)} ảnh"):
    ok = 0
    for f in files:
        try:
            code, page = process_image(f.getvalue())
        except ValueError as e:
            reason, masked = e.args
            st.error(f"❌ {f.name}: {reason}")
            if masked is not None:
                st.image(masked, channels="BGR", width=300)  # để xem vì sao lỗi
        else:
            ok += 1
            st.success(f"✅ {f.name} → mã phách **{code}**, trang {page}")  # không hiện tên
    st.info(f"Xong: {ok}/{len(files)} ảnh thành công. Ảnh lỗi cần chụp lại.")
