import os
import streamlit as st
from modules.knowledge import KB, answer
from modules.generators import sop_draft, capa_draft
from modules.interview import QUESTIONS
from modules.pdf_analyzer import extract_text, summarize
st.set_page_config(page_title="PharmaQA AI",layout="wide")
st.title("💊 PharmaQA AI – Intelligent Pharmaceutical Assistant")
st.caption("Educational draft assistant. Not an approved GMP system; qualified human review required.")
page=st.sidebar.radio("Module",["Dashboard","AI Pharma Chatbot","QA & GMP","QC","SOP Generator","Deviation & CAPA","PDF Analyzer","Interview Prep","References"])
if page=="Dashboard":
    c=st.columns(4); c[0].metric("Knowledge topics",len(KB)); c[1].metric("Interview Qs",len(QUESTIONS)); c[2].metric("Modules",8); c[3].metric("Mode","Local / offline")
    st.write("Modules: chatbot, QA&GMP, QC, SOP draft, Deviation/CAPA, PDF analyzer, interview prep, references.")
    st.info("Optional AI API: set OPENAI_API_KEY in environment (integration hook only; local knowledge works without it).")
elif page in ("AI Pharma Chatbot","QA & GMP","QC"):
    topics=list(KB) if page!="QC" else ["hplc","dissolution","assay"]
    q=st.text_input("Ask (try: GMP, CAPA, HPLC, validation)")
    st.write("Topics:",", ".join(topics))
    if q:
        a=answer(q)
        if a:
            for k,v in a.items(): st.markdown(f"**{k.title()}:** {v}")
        else: st.warning("No verified local entry. Add to modules/knowledge.py with reference; do not fabricate.")
elif page=="SOP Generator":
    t=st.text_input("Title","Balance Calibration"); d=st.text_input("Department","QC"); p=st.text_area("Purpose")
    steps=st.text_area("Steps (one per line)").splitlines()
    if st.button("Generate draft"): st.code(sop_draft(t,d,p,[s for s in steps if s.strip()]),language="markdown")
elif page=="Deviation & CAPA":
    e=st.text_area("Event"); i=st.text_area("Impact"); r=st.text_area("Root cause")
    if st.button("Generate draft"): st.code(capa_draft(e,i,r),language="markdown")
elif page=="PDF Analyzer":
    f=st.file_uploader("Upload PDF",type="pdf")
    if f:
        text,err=extract_text(f)
        if err: st.error(err)
        else: st.json(summarize(text)); st.text_area("Extracted text (with page markers)",text,height=400)
elif page=="Interview Prep":
    if "qi" not in st.session_state: st.session_state.qi=0
    q,a=QUESTIONS[st.session_state.qi%len(QUESTIONS)]
    st.subheader(q); st.text_area("Your answer")
    if st.button("Show model answer"): st.success(a)
    if st.button("Next question"): st.session_state.qi+=1; st.rerun()
else:
    st.write("Verify against current: WHO GMP, Schedule M, ICH Q8/Q9/Q10, IP/USP monographs, site SOPs.")
    for k,v in KB.items(): st.markdown(f"- **{k.upper()}** — {v[4]}")
    st.warning("Never fabricate citations. Drafts need QA approval; never authorize batch release.")
