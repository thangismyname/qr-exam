"""Trang chủ: giới thiệu dự án, chạy bằng: streamlit run app.py"""
import streamlit as st

from core import db

st.set_page_config(page_title="QR Exam", page_icon="📝")
st.title("📝 QR Exam — Chấm thi giấu tên bằng mã QR")

st.markdown("""
Dùng **2 mã QR** thay cho rọc phách bằng tay:

1. **Chuẩn bị** — nhập danh sách học sinh, in QR thí sinh (sticker) và giấy thi.
2. **Thu bài** — chụp ảnh từng trang (4 trang/bài), tải lên. Máy đọc QR, gom trang, tạo **mã phách**
   và **che QR**.
3. **Chấm bài** — giáo viên chỉ thấy mã phách và ảnh đã che, nhập điểm trắc nghiệm và tự luận.
4. **Công bố** — nhập mật khẩu, máy ghép mã phách với tên học sinh và xuất bảng điểm.

👈 Chọn trang ở menu bên trái.
""")

papers = db.papers_for_grading()
c1, c2, c3 = st.columns(3)
c1.metric("Học sinh", len(db.list_students()))
c2.metric("Bài đã thu", len(papers))
c3.metric("Bài đã chấm", sum(p["essay_score"] is not None for p in papers))
