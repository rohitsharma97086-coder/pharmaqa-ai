"""PharmaQA AI - Intelligent Pharmaceutical Industry Assistant.
Streamlit app. Local knowledge works without any API key.
Safety: assistant only, NOT a validated QMS/MES. All generated documents are
DRAFTS for human review. Never approves batches or GMP documents."""
import io
import pandas as pd
import streamlit as st
from modules import db as ops
from modules.knowledge import KB, REGULATORY, DEPARTMENTS, answer, topics_for, search
from modules.generators import (sop_draft, deviation_draft, classify_deviation,
    change_control_draft, risk_assessment_draft, template_draft, TEMPLATES,
    to_docx_bytes, DRAFT)
from modules.interview import BANKS, QUESTIONS, score_answer
from modules.pdf_analyzer import extract_text, summarize, extract_sections, compare, search_pdf
from modules.qc import assay_percent, rsd_percent, dilution, percent_dissolved, LIMITATIONS
from modules.ai_engine import ask_ai, get_config

st.set_page_config(page_title="PharmaQA AI", page_icon="💊", layout="wide")
st.markdown("""<style>
.stApp{background:linear-gradient(180deg,#f4f9fc 0%,#ffffff 220px)}
h1,h2,h3{color:#0b4f7c}
[data-testid="stSidebar"]{background:#0b3556}
[data-testid="stSidebar"] *{color:#eaf4fb !important}
[data-testid="stMetric"]{background:#ffffff;border:1px solid #cfe6f2;border-left:5px solid #0e9a8b;border-radius:10px;padding:10px}
.hero{background:linear-gradient(90deg,#0b4f7c,#0e9a8b);color:#fff;padding:18px 22px;border-radius:14px;margin-bottom:14px}
.hero h1{color:#fff;margin:0;font-size:30px}.hero p{margin:4px 0 0;opacity:.92}
.draft{background:#fff4e0;border:1px solid #f0c36d;border-radius:8px;padding:8px 12px;font-weight:600}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>💊 PHARMAQA AI</h1>'
            '<p>Intelligent Pharmaceutical Quality &amp; Manufacturing Assistant</p></div>',
            unsafe_allow_html=True)
st.markdown(f'<div class="draft">⚠ {DRAFT}. Assistant only - not a validated QMS. '
            'Qualified human review required. Never use to release a batch.</div>',
            unsafe_allow_html=True)

# ---- Login (demo users, hashed passwords; change before real use) ----
conn = ops.init_db()
if "user" not in st.session_state:
    st.subheader("🔐 Login")
    st.caption("Demo users: admin/admin123 · qa/qa123 · qc/qc123 · production/prod123 "
               "(change before any real use)")
    u = st.text_input("Username"); pw = st.text_input("Password", type="password")
    if st.button("Login"):
        user = ops.authenticate(conn, u, pw)
        if user:
            st.session_state["user"] = user; st.rerun()
        else:
            st.error("Invalid username or password")
    st.stop()
USER = st.session_state["user"]
st.sidebar.success(f"{USER['display_name']} · role: {USER['role']}")
if st.sidebar.button("Logout"):
    ops.audit(conn, USER["username"], "LOGOUT", "users", "", "")
    del st.session_state["user"]; st.rerun()

PAGES = ["📊 Operations Dashboard","📑 Document / SOP Register","⚠ Deviation & CAPA Register",
         "🏭 Batch Register (BMR/BPR)","🧪 QC Sample Register","🔧 Equipment Register",
         "📦 Warehouse Materials","🕵 Audit Trail",
         "🏠 Dashboard","🤖 AI Pharma Chatbot","✅ Quality Assurance (QA)",
         "🧪 Quality Control (QC)","🏭 Production","📄 Documentation Templates",
         "✔ Validation & Qualification","🔬 Pharma Research AI (PDF)",
         "🎓 Interview & Training","📚 Regulatory & References"]
page = st.sidebar.radio("Department / Module", PAGES)
key, _, model = get_config(st.secrets if hasattr(st, "secrets") else None)
st.sidebar.caption("AI API: configured (" + model + ")" if key
                   else "AI API: not configured (optional) - local knowledge active")
st.sidebar.caption("Hindi/English: type your question in either; local topics are in English.")

def show_answer(a):
    if not a:
        st.warning("No verified local entry. Do not fabricate - check the current "
                   "guideline/monograph or add a referenced entry to modules/knowledge.py.")
        return
    st.subheader(f"{a['topic']}  ·  {a['department']}")
    for label in ["definition","explanation","example","application","reference","verification"]:
        st.markdown(f"**{label.title()}:** {a[label]}")

def topic_browser(dept):
    q = st.text_input("Ask / search (e.g. CAPA, HPLC, line clearance)", key="q_"+dept)
    topics = topics_for(dept)
    st.caption("Topics: " + ", ".join(topics))
    if q:
        hits = search(q)
        a = answer(q)
        show_answer(a)
        if hits and not a:
            st.write("Related topics:", ", ".join(hits))

def downloads(text, base):
    c1, c2 = st.columns(2)
    c1.download_button("⬇ Download Markdown", text, base + ".md", "text/markdown")
    try:
        c2.download_button("⬇ Download DOCX", to_docx_bytes(text, base),
                           base + ".docx",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    except Exception as e:
        c2.caption(f"DOCX unavailable: {e}")

def register_page(table, title, fields, status_col="status"):
    st.subheader(title)
    can = ops.can_write(USER["role"], table)
    rows = ops.list_records(conn, table)
    c1, c2 = st.columns(2)
    search = c1.text_input("Search", key="search_"+table)
    statuses = sorted({str(r.get(status_col,"")) for r in rows if r.get(status_col)})
    sel = c2.selectbox("Filter by status", ["All"]+statuses, key="f_"+table)
    rows = ops.list_records(conn, table, search,
                            status_col if sel != "All" else None,
                            sel if sel != "All" else "")
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True)
    if not df.empty:
        c1, c2 = st.columns(2)
        c1.download_button("⬇ Export CSV", df.to_csv(index=False),
                           table+".csv", "text/csv", key="csv_"+table)
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as xl:
            df.to_excel(xl, index=False)
        c2.download_button("⬇ Export Excel", buf.getvalue(), table+".xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="xl_"+table)
    if can:
        with st.expander("➕ Add record"):
            data = {}
            for name, label, kind, options in fields:
                if kind == "select":
                    data[name] = st.selectbox(label, options, key=f"add_{table}_{name}")
                elif kind == "number":
                    data[name] = st.number_input(label, value=0.0, key=f"add_{table}_{name}")
                elif kind == "date":
                    data[name] = str(st.date_input(label, key=f"add_{table}_{name}"))
                elif kind == "area":
                    data[name] = st.text_area(label, key=f"add_{table}_{name}")
                else:
                    data[name] = st.text_input(label, key=f"add_{table}_{name}")
            if st.button("Save record", key="save_"+table):
                try:
                    rid = ops.add_record(conn, table, data, USER["username"], USER["role"])
                    st.success(f"Saved record #{rid}"); st.rerun()
                except Exception as e:
                    st.error(str(e))
        with st.expander("✏ Update status / close record"):
            rid = st.number_input("Record ID", min_value=1, step=1, key="uid_"+table)
            new_status = st.text_input("New status", key="ust_"+table)
            if st.button("Update", key="upd_"+table):
                try:
                    upd = {status_col: new_status}
                    if table == "deviations" and new_status == "Closed":
                        from datetime import date as _d
                        upd["closed_at"] = str(_d.today())
                    ops.update_record(conn, table, int(rid), upd,
                                      USER["username"], USER["role"])
                    st.success("Updated"); st.rerun()
                except Exception as e:
                    st.error(str(e))
    else:
        st.info(f"Role '{USER['role']}' has read-only access to this register.")

if page == PAGES[0]:
    st.subheader("Management Dashboard (live database counts)")
    counts = ops.dashboard_counts(conn)
    labels = [("documents_total","Documents"),("documents_effective","Effective SOPs"),
      ("documents_review_due","Review due ≤30d / overdue"),
      ("deviations_open","Open deviations"),("deviations_overdue","Overdue deviations"),
      ("batches_in_process","Batches in process"),("qc_oos","QC OOS"),
      ("qc_oot","QC OOT"),("equipment_calibration_overdue","Calibration overdue"),
      ("materials_quarantine","Materials in quarantine"),
      ("materials_expiring_30d","Materials expiring ≤30d"),
      ("materials_expired","Materials expired"),("audit_entries","Audit entries")]
    cols = st.columns(4)
    for i,(k,label) in enumerate(labels):
        cols[i % 4].metric(label, counts[k])
    st.bar_chart(pd.DataFrame({"Count":[counts[k] for k,_ in labels]},
                              index=[l for _,l in labels]))
    st.caption("All numbers are queried live from SQLite - no hardcoded metrics. "
               "Demo seed data is included on first run.")
elif page == PAGES[1]:
    register_page("documents","Document / SOP Register",[
      ("doc_no","Document No.","text",None),("title","Title","text",None),
      ("doc_type","Type","select",["SOP","Specification","Protocol","Form","Policy"]),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("version","Version","text",None),
      ("status","Status","select",["Draft","Under Review","Effective","Obsolete"]),
      ("effective_date","Effective date","date",None),
      ("review_date","Review date","date",None),
      ("prepared_by","Prepared by","text",None),("approved_by","Approved by","text",None)])
elif page == PAGES[2]:
    register_page("deviations","Deviation & CAPA Register",[
      ("dev_no","Deviation No.","text",None),("title","Title","text",None),
      ("department","Department","select",["QA","QC","Production","Warehouse"]),
      ("batch_no","Batch No.","text",None),
      ("classification","Classification","select",["Minor","Major","Critical"]),
      ("description","Description","area",None),("root_cause","Root cause (RCA)","area",None),
      ("capa","CAPA","area",None),("owner","Owner","text",None),
      ("due_date","CAPA due date","date",None),
      ("status","Status","select",["Open","Investigation","CAPA Pending","Closed"])])
elif page == PAGES[3]:
    register_page("batches","Batch Register (BMR/BPR)",[
      ("batch_no","Batch No.","text",None),("product","Product","text",None),
      ("record_type","Record type","select",["BMR","BPR"]),
      ("stage","Stage","text",None),
      ("line_clearance","Line clearance","select",["Pending","Done"]),
      ("cleared_by","Cleared by","text",None),
      ("status","Status","select",["Planned","In Process","Completed","On Hold"]),
      ("mfg_date","Mfg date","date",None),("exp_date","Exp date","date",None)])
elif page == PAGES[4]:
    register_page("qc_samples","QC Sample Register",[
      ("sample_no","Sample No.","text",None),("product","Product","text",None),
      ("batch_no","Batch No.","text",None),("test_name","Test","text",None),
      ("specification","Specification","text",None),("result","Result","text",None),
      ("result_status","Result status","select",["Pass","Fail","OOS","OOT","Pending"]),
      ("analyst","Analyst","text",None),
      ("stability_point","Stability point","select",["Release","3M Stability","6M Stability","12M Stability","24M Stability","NA"])],
      status_col="result_status")
elif page == PAGES[5]:
    register_page("equipment","Equipment Register",[
      ("equipment_id","Equipment ID","text",None),("name","Name","text",None),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("qualification_status","Qualification","select",["Qualified","Under Qualification","Not Qualified"]),
      ("calibration_due","Calibration due","date",None),
      ("maintenance_due","Maintenance due","date",None),
      ("status","Status","select",["In Use","Under Maintenance","Calibration Overdue","Retired"])])
elif page == PAGES[6]:
    register_page("materials","Warehouse Material Register",[
      ("material_code","Material code","text",None),("name","Name","text",None),
      ("lot_no","Lot No.","text",None),("quantity","Quantity","number",None),
      ("unit","Unit","select",["kg","g","L","nos"]),
      ("expiry_date","Expiry date","date",None),
      ("status","Status","select",["Quarantine","Approved","Rejected"]),
      ("location","Location","text",None)])
elif page == PAGES[7]:
    st.subheader("Audit Trail")
    search = st.text_input("Search audit trail")
    rows = ops.list_records(conn, "audit_trail", search)
    df = pd.DataFrame(rows); st.dataframe(df, use_container_width=True)
    if not df.empty:
        st.download_button("⬇ Export CSV", df.to_csv(index=False),
                           "audit_trail.csv", "text/csv")
elif page == PAGES[8]:
    c = st.columns(4)
    c[0].metric("Knowledge topics", len(KB))
    c[1].metric("Interview questions", len(QUESTIONS))
    c[2].metric("Departments", len(DEPARTMENTS))
    c[3].metric("Mode", "AI + Local" if key else "Local / offline")
    st.subheader("Department-wise knowledge coverage")
    df = pd.DataFrame({"Department": DEPARTMENTS,
                       "Topics": [len(topics_for(d)) for d in DEPARTMENTS]})
    st.bar_chart(df.set_index("Department"))
    st.dataframe(df, use_container_width=True)
    st.subheader("Search all topics")
    term = st.text_input("Filter topics")
    rows = [{"Topic": k.upper(), "Department": v[0], "Definition": v[1], "Reference": v[5]}
            for k, v in KB.items() if not term or k in search(term)]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
    st.info("Workflows: QA page (deviation/CAPA/change control), Documentation page "
            "(SOP + templates with DOCX download), QC page (calculations), "
            "Research page (PDF analysis with page citations).")

elif page == PAGES[9]:
    st.subheader("AI Pharma Chatbot")
    q = st.text_input("Your question (English / Hindi)")
    if st.button("Ask") and q:
        a = answer(q)
        if a:
            show_answer(a)
        else:
            reply, err = ask_ai(q, secrets=st.secrets)
            if reply:
                st.markdown(reply)
                st.caption("AI-generated suggestion - verify references before use.")
            else:
                st.warning(err)
                show_answer(None)
    st.caption("Local answers are source-labelled; AI answers (if configured) are suggestions, not verified facts.")

elif page == PAGES[10]:
    st.subheader("Quality Assurance")
    topic_browser("QA")
    st.divider(); st.subheader("Deviation workflow")
    event = st.text_area("1. Deviation details (what, when, where, batch)")
    impact = st.text_area("2. Impact assessment")
    c1, c2, c3 = st.columns(3)
    sev = c1.selectbox("Impact on quality", ["Low","Medium","High"])
    batch = c2.checkbox("Batch affected")
    repeat = c3.checkbox("Repeat occurrence")
    root = st.text_area("3. Root cause (evidence-based, 5-Why/Ishikawa)")
    correction = st.text_input("Immediate correction/containment")
    corrective = st.text_input("Corrective action (owner, due date)")
    preventive = st.text_input("Preventive action")
    effectiveness = st.text_input("Effectiveness check (how/when)")
    if st.button("Generate deviation draft"):
        cls = classify_deviation(sev, batch, repeat)
        st.info(f"Suggested classification: {cls} - QA makes the final decision.")
        text = deviation_draft(event, impact, root, cls, correction, corrective,
                               preventive, effectiveness)
        st.code(text, language="markdown"); downloads(text, "deviation-draft")
    st.divider(); st.subheader("Change control")
    t = st.text_input("Change title"); cur = st.text_area("Current state")
    prop = st.text_area("Proposed change"); just = st.text_area("Justification")
    if st.button("Generate change control draft"):
        text = change_control_draft(t, cur, prop, just)
        st.code(text, language="markdown"); downloads(text, "change-control-draft")
    st.divider(); st.subheader("Risk assessment (ICH Q9, FMEA style)")
    proc = st.text_input("Process"); fm = st.text_input("Failure mode")
    eff = st.text_input("Potential effect")
    s1, s2, s3 = st.columns(3)
    S = s1.slider("Severity", 1, 10, 5); O = s2.slider("Occurrence", 1, 10, 3)
    D = s3.slider("Detection", 1, 10, 3)
    if st.button("Generate risk assessment draft"):
        text = risk_assessment_draft(proc, fm, eff, S, O, D)
        st.code(text, language="markdown"); downloads(text, "risk-assessment-draft")

elif page == PAGES[11]:
    st.subheader("Quality Control")
    topic_browser("QC")
    st.divider(); st.subheader("Calculation support")
    calc = st.selectbox("Calculator", ["Assay % (single-point)","%RSD","Dilution C1V1=C2V2","% Dissolved"])
    try:
        if calc.startswith("Assay"):
            a = st.number_input("Sample response", value=1000.0)
            b = st.number_input("Standard response", value=1000.0)
            cs = st.number_input("Standard conc.", value=1.0)
            cx = st.number_input("Sample nominal conc.", value=1.0)
            pur = st.number_input("Standard purity %", value=100.0)
            if st.button("Calculate"):
                st.success(f"Assay = {assay_percent(a,b,cs,cx,pur):.2f} % of nominal")
        elif calc == "%RSD":
            vals = st.text_input("Values (comma separated)", "99.8, 100.2, 100.0, 99.9")
            if st.button("Calculate"):
                st.success(f"%RSD = {rsd_percent([float(x) for x in vals.split(',') if x.strip()]):.3f} %")
        elif calc.startswith("Dilution"):
            c1 = st.number_input("C1", value=10.0); v1 = st.number_input("V1", value=1.0)
            v2 = st.number_input("V2 (final volume)", value=100.0)
            if st.button("Calculate"):
                st.success(f"C2 = {dilution(c1, v1=v1, v2=v2):.4f}")
        else:
            found = st.number_input("Amount dissolved", value=48.0)
            label = st.number_input("Label claim", value=50.0)
            if st.button("Calculate"):
                st.success(f"% dissolved = {percent_dissolved(found,label):.2f} %")
    except Exception as e:
        st.error(str(e))
    st.caption(LIMITATIONS)
    st.divider(); st.subheader("OOS / OOT guidance")
    show_answer(answer("oos")); show_answer(answer("oot"))

elif page == PAGES[12]:
    st.subheader("Production")
    topic_browser("Production")
    st.divider()
    for name in ["Line Clearance Checklist",
                 "Batch Manufacturing Record (BMR) outline",
                 "Batch Packaging Record (BPR) outline"]:
        with st.expander(name):
            text = template_draft(name)
            st.code(text, language="markdown"); downloads(text, name.split()[0].lower()+"-draft")

elif page == PAGES[13]:
    st.subheader("Documentation - SOP workflow")
    c1, c2 = st.columns(2)
    dept = c1.selectbox("Department", DEPARTMENTS)
    title = c2.text_input("SOP title / process", "Balance Calibration")
    doc_no = c1.text_input("Document No.", "SOP-QC-001")
    version = c2.text_input("Version", "0.1")
    purpose = st.text_area("Purpose")
    scope = st.text_area("Scope")
    steps = st.text_area("Procedure steps (one per line)").splitlines()
    if st.button("Generate SOP draft"):
        text = sop_draft(title, dept, purpose, [s for s in steps if s.strip()],
                         scope, doc_no, version)
        st.session_state["sop"] = text
    if st.session_state.get("sop"):
        st.code(st.session_state["sop"], language="markdown")
        downloads(st.session_state["sop"], "sop-draft")
    st.divider(); st.subheader("Draft templates")
    name = st.selectbox("Template", list(TEMPLATES))
    text = template_draft(name)
    st.code(text, language="markdown"); downloads(text, "template-draft")

elif page == PAGES[14]:
    st.subheader("Validation & Qualification")
    topic_browser("Validation")
    st.divider()
    for name in ["Validation Protocol outline","Validation Report outline"]:
        with st.expander(name):
            text = template_draft(name)
            st.code(text, language="markdown"); downloads(text, "validation-draft")
    st.info("DQ/IQ/OQ/PQ, process validation, cleaning validation, analytical "
            "method validation (ICH Q2) and CSV topics are in the browser above.")

elif page == PAGES[15]:
    st.subheader("Pharma Research AI - PDF Analyzer")
    files = st.file_uploader("Upload scientific PDF(s)", type="pdf",
                             accept_multiple_files=True)
    texts = []
    if files:
        for f in files:
            text, err = extract_text(f)
            if err:
                st.error(f"{f.name}: {err}")
            else:
                texts.append(text)
                st.markdown(f"**{f.name}**")
                st.json(summarize(text))
                for sec, hits in extract_sections(text).items():
                    st.markdown(f"**{sec}:**")
                    for h in hits:
                        st.write("- " + h)
                with st.expander("Extracted text with page markers"):
                    st.text_area("Text", text, height=300, key="txt_"+f.name)
        if len(texts) > 1:
            st.subheader("Compare studies")
            st.dataframe(pd.DataFrame(compare(texts)), use_container_width=True)
        if texts:
            st.divider(); st.subheader("Ask the PDF (source-grounded)")
            q = st.text_input("Keyword / question")
            if st.button("Search PDF") and q:
                hits = search_pdf(texts[0], q.split()[0])
                if hits:
                    for h in hits:
                        st.write("- " + h)
                    reply, err = ask_ai(q, context="\n".join(hits), secrets=st.secrets)
                    if reply:
                        st.markdown(reply)
                        st.caption("AI answer grounded in the excerpts above - verify page citations.")
                else:
                    st.warning("No matching text found. Missing evidence - do not assume an answer.")
    st.caption("Sections quote the paper's own sentences with page numbers. "
               "Tables are extracted as text only; verify values in the original PDF.")

elif page == PAGES[16]:
    st.subheader("Interview & Training")
    dept = st.selectbox("Department", list(BANKS))
    bank = BANKS[dept]
    idx_key = "qi_" + dept
    st.session_state.setdefault(idx_key, 0)
    st.session_state.setdefault("answered", 0)
    q, a = bank[st.session_state[idx_key] % len(bank)]
    st.markdown(f"**Question {st.session_state[idx_key] % len(bank) + 1}/{len(bank)}:** {q}")
    user_ans = st.text_area("Your answer")
    if st.button("Evaluate (keyword feedback)"):
        score, missing = score_answer(user_ans, a)
        st.metric("Keyword coverage", f"{score} %")
        if missing:
            st.write("Missing key points:", ", ".join(missing))
        st.success("Model answer: " + a)
        st.session_state["answered"] += 1
    if st.button("Next question"):
        st.session_state[idx_key] += 1; st.rerun()
    st.caption(f"Questions attempted this session: {st.session_state['answered']}. "
               "Keyword score is practice feedback, not a formal assessment.")
    st.dataframe(pd.DataFrame([{"Department": d, "Questions": len(b)}
                               for d, b in BANKS.items()]), use_container_width=True)

else:
    st.subheader("Regulatory Knowledge & References")
    st.dataframe(pd.DataFrame(REGULATORY,
                 columns=["Guideline","Jurisdiction","Source","Covers"]),
                 use_container_width=True)
    st.warning("Summaries only. Never invent regulatory clauses or claim compliance "
               "without evidence - read the current official text (WHO, ICH, "
               "Indian Gazette for Schedule M, pharmacopoeia monographs).")
    st.subheader("Topic references")
    rows = [{"Topic": k.upper(), "Department": v[0], "Reference": v[5]}
            for k, v in KB.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
