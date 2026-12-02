"""Trang 3 — Chấm bài: chỉ hiện mã phách + ảnh đã che. Giáo viên nhập điểm trắc nghiệm và tự luận."""
import streamlit as st

from core import db
from core.answer_sheet import PAGES

st.title("3. Chấm bài")

papers = db.papers_for_grading()
if not papers:
    st.info("Chưa có bài nào. Hãy thu bài ở trang 2.")
    st.stop()

done = sum(p["essay_score"] is not None for p in papers)
st.progress(done / len(papers), f"Đã chấm {done}/{len(papers)} bài")


def label(p):
    if p["essay_score"] is None:
        return f"{p['anon_code']}  — chưa chấm"
    return f"{p['anon_code']}  ✅ {(p['mcq_score'] or 0) + p['essay_score']:g}"


paper = st.selectbox("Chọn bài (theo mã phách)", papers, format_func=label)
pages = db.paper_pages(paper["anon_code"])

st.subheader(f"Mã phách: {paper['anon_code']}")
missing = [n for n in range(1, PAGES + 1) if n not in pages]
if missing:
    st.warning(f"Thiếu trang: {', '.join(map(str, missing))}")
if 1 in missing:
    st.error("Chưa có trang 1: bài này chưa biết của ai và sẽ không lên bảng điểm. Hãy tải ảnh trang 1 ở trang Thu bài.")

tabs = st.tabs([f"Trang {n}" for n in pages])
for tab, path in zip(tabs, pages.values()):
    tab.image(path, width="stretch")

c1, c2 = st.columns(2)
mcq = c1.number_input("Điểm trắc nghiệm (trang 1)", 0.0, 10.0, paper["mcq_score"] or 0.0, 0.25,
                      key="mcq" + paper["anon_code"])
essay = c2.number_input("Điểm tự luận (trang 2–4)", 0.0, 10.0, paper["essay_score"] or 0.0, 0.25,
                        key="essay" + paper["anon_code"])
st.metric("Tổng", f"{mcq + essay:g}")
if st.button("Lưu điểm", type="primary"):
    if mcq + essay > 10:
        st.error("Tổng điểm không được quá 10.")
    else:
        db.set_scores(paper["anon_code"], mcq, essay)
        st.rerun()
