"""PharmaQA AI - Pharmaceutical Manufacturing ERP + QMS prototype.
Streamlit app. Local knowledge works without any API key.
Safety: prototype/assistant only, NOT a validated GMP system, no GMP
compliance claimed. All generated documents are DRAFTS for human review.
Never approves/releases batches or GMP documents automatically."""
import io
from datetime import date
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
from modules import reports

NAVY, TEAL = "#0a2540", "#0e9a8b"
st.set_page_config(page_title="PharmaQA AI | ERP + QMS", page_icon="💊",
                   layout="wide", initial_sidebar_state="auto")
st.markdown("""<style>
.block-container{padding:0.8rem 1.2rem 2rem;max-width:1500px}
.stApp{background:#f4f7fa}
h1,h2,h3,h4{color:#0a2540}
h2{font-size:1.35rem;margin:.4rem 0} h3{font-size:1.1rem;margin:.5rem 0 .3rem}
[data-testid="stSidebar"]{background:#0a2540}
[data-testid="stSidebar"] *{color:#dbeafe !important}
[data-testid="stSidebar"] [data-baseweb="select"]>div{background:#123a5f;border-color:#1f4e79}
[data-testid="stSidebar"] hr{border-color:#1f4e79}
.topbar{background:#0a2540;color:#fff;border-radius:12px;padding:12px 18px;
 display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
.topbar .brand{font-size:1.3rem;font-weight:800;letter-spacing:.5px}
.topbar .brand span{color:#2dd4bf}
.topbar .sub{font-size:.8rem;opacity:.85}
.topbar .user{background:#123a5f;border:1px solid #1f4e79;border-radius:999px;
 padding:5px 14px;font-size:.82rem}
.draft{background:#fff7e6;border:1px solid #f0c36d;color:#7a5a00;border-radius:8px;
 padding:6px 12px;font-size:.8rem;font-weight:600;margin:8px 0 12px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(158px,1fr));gap:10px;margin:6px 0 14px}
.kpi{background:#fff;border:1px solid #dde7f0;border-top:4px solid #0e9a8b;
 border-radius:12px;padding:10px 14px;box-shadow:0 1px 3px rgba(10,37,64,.06)}
.kpi.warn{border-top-color:#e8a13a}.kpi.bad{border-top-color:#d64545}
.kpi.navy{border-top-color:#0a2540}
.kpi .label{font-size:.72rem;font-weight:700;letter-spacing:.6px;
 text-transform:uppercase;color:#5b7a94}
.kpi .value{font-size:1.7rem;font-weight:800;color:#0a2540;line-height:1.15}
.kpi .note{font-size:.76rem;color:#5b7a94}
.card{background:#fff;border:1px solid #dde7f0;border-radius:12px;
 padding:12px 16px;box-shadow:0 1px 3px rgba(10,37,64,.06);margin-bottom:12px}
div[data-testid="stDataFrame"]{font-size:.85rem}
.stButton>button{border-radius:8px;font-weight:600}
[data-testid="stMetric"]{background:#fff;border:1px solid #dde7f0;
 border-left:5px solid #0e9a8b;border-radius:10px;padding:10px}
@media (max-width:640px){.kpis{grid-template-columns:repeat(auto-fit,minmax(128px,1fr))}
 .topbar .brand{font-size:1.05rem}.block-container{padding:.6rem .6rem 2rem}}
</style>""", unsafe_allow_html=True)

conn = ops.init_db()

# ---------------- Login ----------------
if "user" not in st.session_state:
    st.markdown('<div class="topbar"><div><div class="brand">💊 PHARMAQA <span>AI</span></div>'
                '<div class="sub">Pharmaceutical Manufacturing ERP + Quality Management System</div></div></div>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="draft">⚠ {DRAFT}. Prototype only - not a validated GMP '
                'system. Never use to release a batch.</div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        with st.container(border=True):
            st.subheader("🔐 Sign in")
            u = st.text_input("Username")
            pw = st.text_input("Password", type="password")
            if st.button("Login", type="primary", use_container_width=True):
                user = ops.authenticate(conn, u, pw)
                if user:
                    st.session_state["user"] = user; st.rerun()
                else:
                    st.error("Invalid username or password")
            st.caption("Demo users (change before any real use): "
                       "admin/admin123 · qa/qa123 · qc/qc123 · "
                       "production/prod123 · warehouse/wh123 · viewer/view123")
    st.stop()
USER = st.session_state["user"]

# ---------------- Navigation ----------------
GROUPS = {
 "📊 Operations": ["Operations Dashboard", "Reports", "Audit Trail"],
 "✅ Quality Assurance": ["Document / SOP Register", "Document Revision History",
    "Deviation & CAPA Register", "Change Control Register",
    "Internal Audit Register", "Training Records",
    "SOP Master & Training Ack"],
 "🧪 Quality Control": ["QC Workflow", "QC Sample Register",
    "Stability Studies", "Instrument Usage Log"],
 "🏭 Production & Warehouse": ["Product Master", "Material Master",
    "Formula / BOM", "Batch Register (BMR/BPR)", "Batch Record (BMR/BPR)",
    "Equipment Cleaning Records", "Warehouse Materials", "Stock Movements"],
 "🔧 Engineering & Validation": ["Equipment Register",
    "Validation & Qualification"],
 "🤖 Knowledge & AI": ["Knowledge Dashboard", "AI Pharma Chatbot",
    "Quality Assurance (QA)", "Quality Control (QC)", "Production",
    "Documentation Templates", "Pharma Research AI (PDF)",
    "Interview & Training", "Regulatory & References"],
}
PAGE_GROUP = {p: g for g, pages in GROUPS.items() for p in pages}

def go_to(page_name):
    st.session_state["nav_group"] = PAGE_GROUP[page_name]
    st.session_state["nav_page"] = page_name

st.sidebar.markdown("## 💊 PHARMAQA AI")
st.sidebar.caption("ERP + QMS Prototype")
st.sidebar.markdown(f"**{USER['display_name']}**  \nRole: `{USER['role']}`")
if st.sidebar.button("Logout"):
    ops.audit(conn, USER["username"], "LOGOUT", "users", "", "")
    del st.session_state["user"]; st.rerun()
st.sidebar.divider()
group = st.sidebar.selectbox("Department", list(GROUPS), key="nav_group")
if st.session_state.get("nav_page") not in GROUPS[group]:
    st.session_state["nav_page"] = GROUPS[group][0]
page = st.sidebar.radio("Module", GROUPS[group], key="nav_page")
key, _, model = get_config(st.secrets if hasattr(st, "secrets") else None)
st.sidebar.divider()
st.sidebar.caption("AI API: configured (" + model + ")" if key
                   else "AI API: not configured (optional) - local knowledge active")
st.sidebar.caption("Hindi/English: type your question in either; local topics are in English.")

st.markdown(f'<div class="topbar"><div><div class="brand">💊 PHARMAQA <span>AI</span></div>'
            f'<div class="sub">Pharmaceutical Manufacturing ERP + QMS · {page}</div></div>'
            f'<div class="user">{USER["display_name"]} · {USER["role"]}</div></div>',
            unsafe_allow_html=True)
st.markdown(f'<div class="draft">⚠ {DRAFT}. Assistant/prototype only - not a validated '
            'GMP system, no compliance claimed. Qualified human review and approval '
            'required. Never use to release a batch.</div>', unsafe_allow_html=True)

# ---------------- Shared helpers ----------------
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
    c1.download_button("⬇ Download Markdown", text, base + ".md", "text/markdown", key="dlmd_"+base)
    try:
        c2.download_button("⬇ Download DOCX", to_docx_bytes(text, base),
                           base + ".docx",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           key="dldocx_"+base)
    except Exception as e:
        c2.caption(f"DOCX unavailable: {e}")

STATUS_COLORS = {}
for _s in ["Effective","Approved","Pass","Completed","Verified","Qualified",
           "Closed","Implemented","In Use","Done","Acknowledged",
           "Dispensed (Demo)","Dispensed","Reconciled (Demo)","Reconciled",
           "Reviewed (Demo)","Active"]:
    STATUS_COLORS[_s] = "background-color:#e2f4ea;color:#146c43;font-weight:600"
for _s in ["Overdue","OOS","Rejected","Fail","Expired","Critical",
           "Calibration Overdue"]:
    STATUS_COLORS[_s] = "background-color:#fde3e3;color:#b02a2a;font-weight:600"
for _s in ["Quarantine","Pending","Under Review","CAPA Pending","Scheduled",
           "Draft","OOT","Pending Verification","Investigation","On Hold",
           "Under Test","Returned for Correction",
           "Under Maintenance","Under Qualification"]:
    STATUS_COLORS[_s] = "background-color:#fdf0d5;color:#8a6100;font-weight:600"
for _s in ["Open","In Process","Active","Planned"]:
    STATUS_COLORS[_s] = "background-color:#e1eefb;color:#0b4f7c;font-weight:600"

def styled_df(df, status_col="status"):
    if status_col in df.columns and not df.empty:
        return df.style.map(lambda v: STATUS_COLORS.get(str(v), ""),
                            subset=[status_col])
    return df

def render_fields(table, fields, prefix, current=None):
    """Render add/edit form fields in two columns; return values dict."""
    current = current or {}
    required = ops.REQUIRED.get(table, [])
    data = {}
    cols = st.columns(2)
    for i, (name, label, kind, options) in enumerate(fields):
        label = label + (" *" if name in required else "")
        k = f"{prefix}_{table}_{name}"
        cur = current.get(name)
        with cols[i % 2]:
            if kind == "select":
                idx = options.index(cur) if cur in options else 0
                data[name] = st.selectbox(label, options, index=idx, key=k)
            elif kind == "number":
                try:
                    val = float(cur) if cur not in (None, "") else 0.0
                except (TypeError, ValueError):
                    val = 0.0
                data[name] = st.number_input(label, value=val, key=k)
            elif kind == "date":
                try:
                    val = date.fromisoformat(str(cur)[:10]) if cur else date.today()
                except ValueError:
                    val = date.today()
                data[name] = str(st.date_input(label, value=val, key=k))
            elif kind == "area":
                data[name] = st.text_area(label, value=str(cur or ""), key=k)
            else:
                data[name] = st.text_input(label, value=str(cur or ""), key=k)
    return data

def register_page(table, title, fields, status_col="status", subtitle=""):
    st.subheader(title)
    if subtitle:
        st.caption(subtitle)
    can = ops.can_write(USER["role"], table)
    all_rows = ops.list_records(conn, table)
    dist = ops.status_distribution(conn, table, status_col)
    chips = " · ".join(f"{s}: **{n}**" for s, n in sorted(dist.items()))
    st.caption(f"{len(all_rows)} record(s)" + (f" — {chips}" if chips else ""))
    c1, c2, c3 = st.columns([2, 1, 1])
    search = c1.text_input("Search", key="search_"+table,
                           placeholder="Search any field…")
    statuses = sorted({str(r.get(status_col, "")) for r in all_rows if r.get(status_col)})
    sel = c2.selectbox("Filter by status", ["All"] + statuses, key="f_"+table)
    sort_by = c3.selectbox("Sort", ["Newest first", "Oldest first", "By status"],
                           key="sort_"+table)
    rows = ops.list_records(conn, table, search,
                            status_col if sel != "All" else None,
                            sel if sel != "All" else "")
    df = pd.DataFrame(rows)
    if not df.empty:
        if sort_by == "Oldest first":
            df = df.sort_values("id")
        elif sort_by == "By status" and status_col in df.columns:
            df = df.sort_values([status_col, "id"], ascending=[True, False])
        st.dataframe(styled_df(df, status_col), use_container_width=True,
                     hide_index=True)
        c1, c2 = st.columns(2)
        c1.download_button("⬇ Export CSV", df.to_csv(index=False),
                           table + ".csv", "text/csv", key="csv_"+table)
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as xl:
            df.to_excel(xl, index=False)
        c2.download_button("⬇ Export Excel", buf.getvalue(), table + ".xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="xl_"+table)
    else:
        st.info("No records match. Add one below." if can else "No records match.")
    if can:
        with st.expander("➕ Add record"):
            data = render_fields(table, fields, "add")
            st.caption("* mandatory field. Draft/submitted/approved states are "
                       "tracked via Status; nothing is auto-approved.")
            if st.button("Save record", key="save_"+table, type="primary"):
                try:
                    rid = ops.add_record(conn, table, data,
                                         USER["username"], USER["role"])
                    st.success(f"Saved record #{rid}"); st.rerun()
                except Exception as e:
                    st.error(str(e))
        if all_rows:
            with st.expander("✏ Edit record"):
                label_field = fields[0][0]
                options = {r["id"]: f"#{r['id']} · {r.get(label_field, '')}"
                           for r in all_rows}
                rid = st.selectbox("Record", list(options),
                                   format_func=lambda i: options[i],
                                   key="edit_id_"+table)
                current = next(r for r in all_rows if r["id"] == rid)
                data = render_fields(table, fields, f"edit{rid}", current)
                if table == "deviations" and data.get("status") == "Closed" \
                        and not current.get("closed_at"):
                    data["closed_at"] = str(date.today())
                if st.button("Save changes", key="upd_"+table, type="primary"):
                    try:
                        ops.update_record(conn, table, int(rid), data,
                                          USER["username"], USER["role"])
                        st.success(f"Record #{rid} updated (audit trail logged)")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))
                st.caption("Records are never deleted here - close, obsolete or "
                           "reject via Status so history stays traceable.")
    else:
        st.info(f"Role '{USER['role']}' has read-only access to this register.")

# ---------------- Operations dashboard ----------------
if page == "Operations Dashboard":
    counts = ops.dashboard_counts(conn)
    def kpi(label, value, note="", cls=""):
        return (f'<div class="kpi {cls}"><div class="label">{label}</div>'
                f'<div class="value">{value}</div>'
                f'<div class="note">{note}</div></div>')
    cards = [
      kpi("Controlled Documents", counts["documents_effective"],
          f"{counts['documents_total']} total · {counts['documents_review_due']} review due ≤30d",
          "warn" if counts["documents_review_due"] else ""),
      kpi("Open Deviations", counts["deviations_open"],
          f"{counts['deviations_overdue']} overdue",
          "bad" if counts["deviations_overdue"] else ""),
      kpi("Pending CAPA", counts["capa_pending"], "awaiting CAPA completion",
          "warn" if counts["capa_pending"] else ""),
      kpi("Change Controls", counts["change_controls_open"], "open changes"),
      kpi("Pending Approvals", counts["pending_approvals"],
          "documents + changes under review",
          "warn" if counts["pending_approvals"] else ""),
      kpi("QC Samples", counts["qc_pending"],
          f"pending · {counts['qc_oos']} OOS · {counts['qc_oot']} OOT",
          "bad" if counts["qc_oos"] else ""),
      kpi("Stability Studies", counts["stability_active"], "active studies"),
      kpi("Production Batches", counts["batches_in_process"],
          f"in process · {counts['batches_total']} total", "navy"),
      kpi("Calibration Overdue", counts["equipment_calibration_overdue"],
          f"{counts['equipment_maintenance_due']} maintenance due ≤30d",
          "bad" if counts["equipment_calibration_overdue"] else ""),
      kpi("Training Due", counts["training_due"], "due ≤30d / overdue",
          "warn" if counts["training_due"] else ""),
      kpi("Warehouse Quarantine", counts["materials_quarantine"],
          f"{counts['materials_expiring_30d']} expiring ≤30d · "
          f"{counts['materials_expired']} expired",
          "bad" if counts["materials_expired"] else
          "warn" if counts["materials_quarantine"] else ""),
      kpi("Products / Demo Batches", counts["demo_batches"],
          f"simulated demo · {counts['products_total']} products in master · "
          f"{counts['batch_reviews_pending']} reviews pending", "navy"),
      kpi("Audit Findings Open", counts["audits_open_findings"],
          f"{counts['audit_entries']} audit-trail entries"),
    ]
    st.markdown('<div class="kpis">' + "".join(cards) + "</div>",
                unsafe_allow_html=True)
    st.markdown("**Quick actions**")
    qa = [("➕ New Deviation", "Deviation & CAPA Register"),
          ("🧪 Add QC Sample", "QC Sample Register"),
          ("🏭 Register Batch", "Batch Register (BMR/BPR)"),
          ("📦 Add Material", "Warehouse Materials"),
          ("📄 SOP Draft", "Documentation Templates"),
          ("🕵 Audit Trail", "Audit Trail")]
    cols = st.columns(len(qa))
    for col, (label, target) in zip(cols, qa):
        col.button(label, key="qa_"+target, use_container_width=True,
                   on_click=go_to, args=(target,))
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Deviations by status**")
        d = ops.status_distribution(conn, "deviations")
        st.bar_chart(pd.DataFrame({"Records": list(d.values())},
                                  index=list(d)), color=TEAL, height=220)
        st.markdown("**Materials by status**")
        d = ops.status_distribution(conn, "materials")
        st.bar_chart(pd.DataFrame({"Records": list(d.values())},
                                  index=list(d)), color=NAVY, height=220)
    with c2:
        st.markdown("**QC results**")
        d = ops.status_distribution(conn, "qc_samples", "result_status")
        st.bar_chart(pd.DataFrame({"Records": list(d.values())},
                                  index=list(d)), color=TEAL, height=220)
        st.markdown("**Batches by status**")
        d = ops.status_distribution(conn, "batches")
        st.bar_chart(pd.DataFrame({"Records": list(d.values())},
                                  index=list(d)), color=NAVY, height=220)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Upcoming due dates** (overdue first)")
        due = pd.DataFrame(ops.upcoming_due(conn, 10))
        if due.empty:
            st.info("Nothing due.")
        else:
            st.dataframe(styled_df(due, "state"), use_container_width=True,
                         hide_index=True)
        st.markdown("**Department summary**")
        st.dataframe(pd.DataFrame(ops.department_summary(conn)),
                     use_container_width=True, hide_index=True)
    with c2:
        st.markdown("**Recent activity** (audit trail)")
        act = pd.DataFrame(ops.recent_activity(conn, 10))
        if act.empty:
            st.info("No activity yet.")
        else:
            st.dataframe(act, use_container_width=True, hide_index=True)
    st.caption("Every figure above is queried live from the database - no "
               "hardcoded metrics. Demo seed records are created on first run; "
               "on Streamlit Cloud the SQLite file resets on restart.")

elif page == "Audit Trail":
    st.subheader("Audit Trail")
    st.caption("Logins, creates and updates with user and timestamp. "
               "This prototype trail is not tamper-proof and is not a "
               "21 CFR Part 11 record.")
    search = st.text_input("Search audit trail")
    rows = ops.list_records(conn, "audit_trail", search)
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
    if not df.empty:
        st.download_button("⬇ Export CSV", df.to_csv(index=False),
                           "audit_trail.csv", "text/csv")

# ---------------- QA registers ----------------
elif page == "Document / SOP Register":
    register_page("documents", "Document / SOP Register", [
      ("doc_no","Document No.","text",None),("title","Title","text",None),
      ("doc_type","Type","select",["SOP","Specification","Protocol","Form","Policy"]),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("version","Version","text",None),
      ("status","Status","select",["Draft","Under Review","Effective","Obsolete"]),
      ("effective_date","Effective date","date",None),
      ("review_date","Review date","date",None),
      ("prepared_by","Prepared by","text",None),
      ("approved_by","Approved by (human)","text",None)],
      subtitle="Controlled documents with revision, review and approval status. "
               "Approval is a human decision - never automatic.")
elif page == "Document Revision History":
    register_page("document_revisions", "Document Revision History", [
      ("doc_no","Document No.","text",None),("version","Version","text",None),
      ("change_summary","Change summary","area",None),
      ("reason","Reason for change","area",None),
      ("changed_by","Changed by","text",None),
      ("revision_date","Revision date","date",None),
      ("status","Status","select",["Draft","Under Review","Effective","Superseded"])])
elif page == "Deviation & CAPA Register":
    register_page("deviations", "Deviation & CAPA Register", [
      ("dev_no","Deviation No.","text",None),("title","Title","text",None),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("batch_no","Batch No.","text",None),
      ("classification","Classification","select",["Minor","Major","Critical"]),
      ("description","Description","area",None),
      ("root_cause","Root cause (RCA)","area",None),
      ("capa","CAPA","area",None),("owner","Owner","text",None),
      ("due_date","CAPA due date","date",None),
      ("status","Status","select",["Open","Investigation","CAPA Pending","Closed"])],
      subtitle="Investigation, RCA, CAPA assignment, due dates and closure. "
               "AI drafts (QA page) need qualified human review.")
elif page == "Change Control Register":
    register_page("change_controls", "Change Control Register", [
      ("change_no","Change No.","text",None),("title","Title","text",None),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("current_state","Current state","area",None),
      ("proposed_change","Proposed change","area",None),
      ("justification","Justification","area",None),
      ("impact_assessment","Impact / risk assessment","area",None),
      ("owner","Owner","text",None),("target_date","Target date","date",None),
      ("status","Status","select",["Draft","Under Review","Approved","Implemented","Closed","Rejected"]),
      ("approved_by","Approved by (human)","text",None)])
elif page == "Internal Audit Register":
    register_page("audits", "Internal Audit Register", [
      ("audit_no","Audit No.","text",None),
      ("audit_type","Type","select",["Internal","Supplier","Customer","Regulatory"]),
      ("department","Department / area","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("auditor","Auditor","text",None),
      ("scheduled_date","Scheduled date","date",None),
      ("findings","Findings summary","area",None),
      ("open_findings","Open findings (count)","number",None),
      ("status","Status","select",["Scheduled","In Progress","CAPA Pending","Closed"])])
elif page == "Training Records":
    register_page("training_records", "Training Records", [
      ("employee","Employee","text",None),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("topic","Topic / SOP","text",None),("trainer","Trainer","text",None),
      ("training_date","Training date","date",None),
      ("due_date","Due / refresher date","date",None),
      ("assessment","Assessment","select",["","Pass","Fail","NA"]),
      ("status","Status","select",["Scheduled","Completed","Overdue"])])

# ---------------- QC registers ----------------
elif page == "QC Sample Register":
    register_page("qc_samples", "QC Sample Register", [
      ("sample_no","Sample No.","text",None),("product","Product","text",None),
      ("batch_no","Batch / lot No.","text",None),("test_name","Test","text",None),
      ("sample_type","Sample type","select",["Raw Material","Finished Product","In-Process","Stability","Packaging Material"]),
      ("specification","Specification","text",None),("result","Result","text",None),
      ("result_status","Result status","select",["Pending","Under Test","Pass","Fail","OOS","OOT"]),
      ("analyst","Analyst","text",None),
      ("stability_point","Stability point","select",["Release","3M Stability","6M Stability","12M Stability","24M Stability","NA"])],
      status_col="result_status",
      subtitle="Raw material, finished product, in-process and stability "
               "samples with OOS/OOT tracking. Results are entered by the "
               "analyst - never fabricated by the system.")
elif page == "Stability Studies":
    register_page("stability_studies", "Stability Study Register", [
      ("study_no","Study No.","text",None),("product","Product","text",None),
      ("batch_no","Batch No.","text",None),
      ("condition","Condition","select",["25C/60%RH long term","30C/65%RH intermediate","40C/75%RH accelerated","2-8C refrigerated"]),
      ("start_date","Start date","date",None),
      ("next_pull_date","Next pull date","date",None),
      ("time_points","Time points","text",None),
      ("status","Status","select",["Active","Completed","Discontinued"])])
elif page == "Instrument Usage Log":
    register_page("instrument_usage", "Instrument Usage Log", [
      ("instrument_id","Instrument ID","text",None),
      ("instrument_name","Instrument name","text",None),
      ("analyst","Analyst","text",None),("sample_no","Sample No.","text",None),
      ("purpose","Purpose / test","text",None),
      ("usage_date","Usage date","date",None),
      ("status","Status","select",["In Use","Completed"])])

# ---------------- Production & warehouse registers ----------------
elif page == "Batch Register (BMR/BPR)":
    register_page("batches", "Batch Register (BMR/BPR)", [
      ("batch_no","Batch No.","text",None),("product","Product","text",None),
      ("record_type","Record type","select",["BMR","BPR"]),
      ("stage","Manufacturing stage","text",None),
      ("line_clearance","Line clearance","select",["Pending","Done"]),
      ("cleared_by","Cleared by","text",None),
      ("status","Status","select",["Planned","In Process","Completed","On Hold"]),
      ("mfg_date","Mfg date","date",None),("exp_date","Exp date","date",None),
      ("product_code","Product code","text",None),
      ("batch_size","Batch size","number",None),
      ("batch_unit","Batch unit","select",["L","kg","nos"]),
      ("review_status","Review status","select",["Pending","Reviewed (Demo)","Returned for Correction"])],
      subtitle="DEMO-* batches are simulated demonstration records. Batch tracking only - this prototype must never be used to "
               "release a manufacturing batch.")
elif page == "Equipment Cleaning Records":
    register_page("cleaning_records", "Equipment Cleaning Records", [
      ("equipment_id","Equipment ID","text",None),
      ("equipment_name","Equipment name","text",None),
      ("product","Product","text",None),
      ("cleaning_type","Cleaning type","select",["Type A (batch to batch)","Type B (product changeover)"]),
      ("cleaned_by","Cleaned by","text",None),
      ("verified_by","Verified by","text",None),
      ("cleaning_date","Cleaning date","date",None),
      ("status","Status","select",["Pending Verification","Verified"])])
elif page == "Warehouse Materials":
    register_page("materials", "Warehouse Material Register", [
      ("material_code","Material code","text",None),("name","Name","text",None),
      ("lot_no","Lot / batch No.","text",None),("quantity","Quantity","number",None),
      ("unit","Unit","select",["kg","g","L","nos"]),
      ("expiry_date","Expiry date","date",None),
      ("status","Status","select",["Quarantine","Approved","Rejected"]),
      ("location","Location","text",None)],
      subtitle="Lot tracking with expiry monitoring and "
               "Quarantine / Approved / Rejected status.")
elif page == "Stock Movements":
    register_page("stock_movements", "Stock Movement History", [
      ("material_code","Material code","text",None),("lot_no","Lot No.","text",None),
      ("movement_type","Movement type","select",["Receipt","Issue to Production","Transfer","Return","Sampling","Destruction"]),
      ("quantity","Quantity","number",None),
      ("unit","Unit","select",["kg","g","L","nos"]),
      ("from_location","From location","text",None),
      ("to_location","To location","text",None),
      ("reference","Reference (GRN/batch)","text",None),
      ("movement_date","Movement date","date",None),
      ("status","Status","select",["Completed","Pending"])])

# ---------------- Engineering ----------------
elif page == "Equipment Register":
    register_page("equipment", "Equipment Register", [
      ("equipment_id","Equipment ID","text",None),("name","Name","text",None),
      ("department","Department","select",["QA","QC","Production","Warehouse","Engineering"]),
      ("qualification_status","Qualification","select",["Qualified","Under Qualification","Not Qualified"]),
      ("calibration_due","Calibration due","date",None),
      ("maintenance_due","Preventive maintenance due","date",None),
      ("status","Status","select",["In Use","Under Maintenance","Calibration Overdue","Retired"])],
      subtitle="Calibration schedule, preventive maintenance and "
               "qualification (DQ/IQ/OQ/PQ) status.")

# ---------------- Production data module ----------------
elif page == "Product Master":
    register_page("products", "Product Master", [
      ("product_code","Product code","text",None),("name","Product name","text",None),
      ("dosage_form","Dosage form","select",["Oral Liquid","Tablet","Capsule","Cream","Injection","Other"]),
      ("strength","Strength","text",None),("pack_size","Pack size","text",None),
      ("shelf_life","Shelf life","text",None),("storage","Storage","text",None),
      ("status","Status","select",["Active","Discontinued"])],
      subtitle="Oral-liquid demo products are seeded and labelled (Demo).")
elif page == "Material Master":
    register_page("material_master", "Material Master", [
      ("material_code","Material code","text",None),("name","Name","text",None),
      ("category","Category","select",["API","Excipient","Packaging"]),
      ("specification","Specification","text",None),
      ("storage","Storage","text",None),
      ("status","Status","select",["Active","Discontinued"])],
      subtitle="Master data; lot-level stock is in Warehouse Materials.")
elif page == "Formula / BOM":
    register_page("formula_items", "Formula / Bill of Materials", [
      ("product_code","Product code","text",None),
      ("material_code","Material code","text",None),
      ("material_name","Material name","text",None),
      ("quantity_per_batch","Qty per batch","number",None),
      ("unit","Unit","select",["kg","g","L","nos"]),
      ("stage","Used at stage","select",["Dispensing","Compounding","Filtration","Filling","Sealing","Labelling","Packing"]),
      ("status","Status","select",["Active","Superseded"])],
      subtitle="Demo formulae for the oral-liquid products. Quantities are "
               "illustrative only - not manufacturing instructions.")
elif page == "Batch Record (BMR/BPR)":
    st.subheader("Structured Batch Record (BMR/BPR)")
    batches = ops.list_records(conn, "batches")
    if not batches:
        st.info("No batches yet. Add one in Batch Register.")
    else:
        batches.sort(key=lambda b: (not b.get("simulated"), b["batch_no"]))
        labels = {b["batch_no"]: f"{b['batch_no']} · {b.get('product','')}"
                  + (" · SIMULATED DEMO" if b.get("simulated") else "")
                  for b in batches}
        batch_no = st.selectbox("Batch", list(labels),
                                format_func=lambda x: labels[x])
        rec = ops.batch_record(conn, batch_no)
        b = rec["batch"]
        if b.get("simulated"):
            st.error("🧪 " + ops.SIMULATED_LABEL)
        c = st.columns(4)
        c[0].metric("Stage", b.get("stage") or "-")
        c[1].metric("Status", b.get("status") or "-")
        c[2].metric("Batch size", f"{b.get('batch_size') or '-'} {b.get('batch_unit') or ''}")
        c[3].metric("Review", b.get("review_status") or "Pending")
        st.caption("Review ≠ release. This system never releases a batch; "
                   "release is an authorised QA decision outside this prototype.")
        md = reports.batch_record_markdown(conn, batch_no)
        d = st.columns(4)
        d[0].download_button("⬇ Printable PDF", reports.text_to_pdf_bytes(
            f"Batch Record {batch_no}", md), f"{batch_no}-record.pdf",
            "application/pdf", key="br_pdf")
        d[1].download_button("⬇ Print HTML", reports.markdown_to_print_html(
            md, f"Batch Record {batch_no}"), f"{batch_no}-record.html",
            "text/html", key="br_html")
        d[2].download_button("⬇ Markdown", md, f"{batch_no}-record.md",
            "text/markdown", key="br_md")
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as xl:
            for sheet in ["dispensing","stages","ipc","reconciliation","reviews"]:
                pd.DataFrame(rec[sheet]).to_excel(xl, sheet_name=sheet[:31],
                                                  index=False)
        d[3].download_button("⬇ Excel (all sections)", buf.getvalue(),
            f"{batch_no}-record.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="br_xl")
        sections = [
          ("1 · Dispensing", "batch_dispensing", rec["dispensing"], [
            ("material_code","Material code","text",None),
            ("material_name","Material name","text",None),
            ("lot_no","Lot No.","text",None),
            ("required_qty","Required qty","number",None),
            ("dispensed_qty","Dispensed qty","number",None),
            ("unit","Unit","select",["kg","g","L","nos"]),
            ("dispensed_by","Dispensed by","text",None),
            ("checked_by","Checked by","text",None),
            ("status","Status","select",["Pending","Dispensed (Demo)","Dispensed"])]),
          ("2 · Manufacturing stages", "batch_stages", rec["stages"], [
            ("stage_no","Stage No.","number",None),
            ("stage_name","Stage name","text",None),
            ("instruction","Instruction","area",None),
            ("start_time","Start","text",None),("end_time","End","text",None),
            ("operator","Operator","text",None),
            ("status","Status","select",["Pending","In Progress","Completed"]),
            ("remarks","Remarks","area",None)]),
          ("3 · In-process checks (IPC)", "batch_ipc", rec["ipc"], [
            ("stage","Stage","text",None),("parameter","Parameter","text",None),
            ("specification","Specification","text",None),
            ("result","Result","text",None),
            ("status","Status","select",["Pending","Pass","Fail"]),
            ("checked_by","Checked by","text",None)]),
          ("4 · Yield & reconciliation", "batch_reconciliation",
           rec["reconciliation"], [
            ("item","Item","text",None),
            ("theoretical_qty","Theoretical qty","number",None),
            ("actual_qty","Actual qty","number",None),
            ("unit","Unit","select",["L","kg","nos"]),
            ("status","Status","select",["Pending","Reconciled (Demo)","Reconciled"])]),
          ("5 · Batch record review (not release)", "batch_reviews",
           rec["reviews"], [
            ("review_type","Review type","select",["Production Review","QA Review"]),
            ("reviewer","Reviewer","text",None),
            ("review_date","Review date","date",None),
            ("comments","Comments","area",None),
            ("status","Status","select",["Pending","Reviewed (Demo)","Returned for Correction"])])]
        for title, table, rows, fields in sections:
            st.markdown(f"**{title}**")
            df = pd.DataFrame(rows)
            if df.empty:
                st.caption("No records.")
            else:
                st.dataframe(styled_df(df), use_container_width=True,
                             hide_index=True)
            if ops.can_write(USER["role"], table):
                with st.expander(f"➕ Add to {title}"):
                    data = render_fields(table, fields, "br")
                    if st.button("Save", key="br_save_"+table):
                        try:
                            data["batch_no"] = batch_no
                            ops.add_record(conn, table, data,
                                           USER["username"], USER["role"])
                            st.success("Saved"); st.rerun()
                        except Exception as e:
                            st.error(str(e))
elif page == "SOP Master & Training Ack":
    st.subheader("SOP Master (sample SOPs are demo data)")
    sops = [r for r in ops.list_records(conn, "documents")
            if r.get("doc_type") == "SOP"]
    st.caption(f"{len(sops)} SOP(s) in master list")
    st.dataframe(styled_df(pd.DataFrame(sops)), use_container_width=True,
                 hide_index=True)
    st.divider()
    register_page("training_acknowledgements",
                  "Training Acknowledgement Register", [
      ("employee","Employee","text",None),("sop_no","SOP No.","text",None),
      ("version","Version","text",None),("ack_date","Ack date","date",None),
      ("status","Status","select",["Pending","Acknowledged"])],
      subtitle="Read-and-understood acknowledgement tracking (demo).")
elif page == "QC Workflow":
    st.subheader("QC Workflow Board")
    st.caption("Sample lifecycle: Receipt → Sampling → Under Test → "
               "Pass / Fail / OOS / OOT → QA review. OOS/OOT follow "
               "SOP-QC-003 (demo); results are analyst-entered, never fabricated.")
    dist = ops.status_distribution(conn, "qc_samples", "result_status")
    cols = st.columns(max(len(dist), 1))
    for col, (s, n) in zip(cols, sorted(dist.items())):
        col.metric(s, n)
    samples = ops.list_records(conn, "qc_samples")
    st.markdown("**Pending / under test**")
    pend = [r for r in samples if r.get("result_status") in ("Pending","Under Test")]
    st.dataframe(pd.DataFrame(pend), use_container_width=True, hide_index=True)
    st.markdown("**OOS / OOT requiring investigation**")
    oos = [r for r in samples if r.get("result_status") in ("OOS","OOT","Fail")]
    if oos:
        st.dataframe(styled_df(pd.DataFrame(oos), "result_status"),
                     use_container_width=True, hide_index=True)
    else:
        st.success("No OOS/OOT/Fail samples.")
    st.markdown("**Stability pulls coming due**")
    due = [d for d in ops.upcoming_due(conn, 50) if d["type"] == "Stability pull"]
    st.dataframe(pd.DataFrame(due), use_container_width=True, hide_index=True)
    c1, c2, c3 = st.columns(3)
    c1.button("🧪 QC Sample Register", key="qcw1", use_container_width=True,
              on_click=go_to, args=("QC Sample Register",))
    c2.button("📅 Stability Studies", key="qcw2", use_container_width=True,
              on_click=go_to, args=("Stability Studies",))
    c3.button("🔬 Instrument Usage", key="qcw3", use_container_width=True,
              on_click=go_to, args=("Instrument Usage Log",))
elif page == "Reports":
    st.subheader("Reports")
    st.caption("All reports are stamped: " + ops.SIMULATED_LABEL)
    kind = st.selectbox("Report", reports.REPORT_KINDS)
    title, rows = reports.summary_report(conn, kind)
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
    md = reports.rows_markdown(title, rows)
    d = st.columns(4)
    if not df.empty:
        d[0].download_button("⬇ CSV", df.to_csv(index=False),
                             kind.lower().replace(" ", "-") + ".csv",
                             "text/csv", key="rep_csv")
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as xl:
            df.to_excel(xl, index=False)
        d[1].download_button("⬇ Excel", buf.getvalue(),
            kind.lower().replace(" ", "-") + ".xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="rep_xl")
    d[2].download_button("⬇ PDF", reports.text_to_pdf_bytes(title, md),
                         kind.lower().replace(" ", "-") + ".pdf",
                         "application/pdf", key="rep_pdf")
    d[3].download_button("⬇ Print HTML",
                         reports.markdown_to_print_html(md, title),
                         kind.lower().replace(" ", "-") + ".html",
                         "text/html", key="rep_html")

# ---------------- Knowledge & AI (preserved features) ----------------
elif page == "Knowledge Dashboard":
    c = st.columns(4)
    c[0].metric("Knowledge topics", len(KB))
    c[1].metric("Interview questions", len(QUESTIONS))
    c[2].metric("Departments", len(DEPARTMENTS))
    c[3].metric("Mode", "AI + Local" if key else "Local / offline")
    st.subheader("Department-wise knowledge coverage")
    df = pd.DataFrame({"Department": DEPARTMENTS,
                       "Topics": [len(topics_for(d)) for d in DEPARTMENTS]})
    st.bar_chart(df.set_index("Department"), color=TEAL)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.subheader("Search all topics")
    term = st.text_input("Filter topics")
    rows = [{"Topic": k.upper(), "Department": v[0], "Definition": v[1], "Reference": v[5]}
            for k, v in KB.items() if not term or k in search(term)]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.info("AI-assisted drafts: QA page (deviation/CAPA/change control), "
            "Documentation page (SOP + templates with DOCX download), QC page "
            "(calculations), Research page (PDF analysis with page citations). "
            "All AI output is DRAFT and needs qualified human review.")

elif page == "AI Pharma Chatbot":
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
                st.caption("AI-generated suggestion (DRAFT) - verify references before use.")
            else:
                st.warning(err)
                show_answer(None)
    st.caption("Local answers are source-labelled; AI answers (if configured) are "
               "suggestions, not verified facts. Citations are never invented.")

elif page == "Quality Assurance (QA)":
    st.subheader("Quality Assurance")
    topic_browser("QA")
    st.divider(); st.subheader("Deviation workflow (AI-assisted draft)")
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
    st.divider(); st.subheader("Change control draft")
    t = st.text_input("Change title"); cur = st.text_area("Current state")
    prop = st.text_area("Proposed change"); just = st.text_area("Justification")
    if st.button("Generate change control draft"):
        text = change_control_draft(t, cur, prop, just)
        st.code(text, language="markdown"); downloads(text, "change-control-draft")
    st.divider(); st.subheader("Risk assessment draft (ICH Q9, FMEA style)")
    proc = st.text_input("Process"); fm = st.text_input("Failure mode")
    eff = st.text_input("Potential effect")
    s1, s2, s3 = st.columns(3)
    S = s1.slider("Severity", 1, 10, 5); O = s2.slider("Occurrence", 1, 10, 3)
    D = s3.slider("Detection", 1, 10, 3)
    if st.button("Generate risk assessment draft"):
        text = risk_assessment_draft(proc, fm, eff, S, O, D)
        st.code(text, language="markdown"); downloads(text, "risk-assessment-draft")

elif page == "Quality Control (QC)":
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

elif page == "Production":
    st.subheader("Production")
    topic_browser("Production")
    st.divider()
    for name in ["Line Clearance Checklist",
                 "Batch Manufacturing Record (BMR) outline",
                 "Batch Packaging Record (BPR) outline"]:
        with st.expander(name):
            text = template_draft(name)
            st.code(text, language="markdown"); downloads(text, name.lower().replace(" ","-").replace("(","").replace(")","")+"-draft")

elif page == "Documentation Templates":
    st.subheader("Documentation - SOP workflow (AI-assisted draft)")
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

elif page == "Validation & Qualification":
    st.subheader("Validation & Qualification")
    topic_browser("Validation")
    st.divider()
    for name in ["Validation Protocol outline","Validation Report outline"]:
        with st.expander(name):
            text = template_draft(name)
            st.code(text, language="markdown"); downloads(text, name.lower().replace(" ","-")+"-draft")
    st.info("DQ/IQ/OQ/PQ, process validation, cleaning validation, analytical "
            "method validation (ICH Q2) and CSV topics are in the browser above. "
            "Equipment qualification status lives in the Equipment Register.")

elif page == "Pharma Research AI (PDF)":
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
            st.dataframe(pd.DataFrame(compare(texts)), use_container_width=True,
                         hide_index=True)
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

elif page == "Interview & Training":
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
                               for d, b in BANKS.items()]),
                 use_container_width=True, hide_index=True)

else:  # Regulatory & References
    st.subheader("Regulatory Knowledge & References")
    st.dataframe(pd.DataFrame(REGULATORY,
                 columns=["Guideline","Jurisdiction","Source","Covers"]),
                 use_container_width=True, hide_index=True)
    st.warning("Summaries only. Never invent regulatory clauses or claim compliance "
               "without evidence - read the current official text (WHO, ICH, "
               "Indian Gazette for Schedule M, pharmacopoeia monographs).")
    st.subheader("Topic references")
    rows = [{"Topic": k.upper(), "Department": v[0], "Reference": v[5]}
            for k, v in KB.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
