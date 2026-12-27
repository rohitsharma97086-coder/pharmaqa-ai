# PharmaQA AI – Intelligent Pharmaceutical Industry Assistant

Python + Streamlit pharmaceutical **operations-support** software: database-backed
registers (documents/SOPs, deviations & CAPA, batches, QC samples, equipment,
warehouse materials), role-based login, audit trail, management dashboard from
live database counts, plus QA/QC/Production/Validation knowledge, draft document
generation (Markdown + DOCX), QC calculators, research-PDF analysis and
interview training.

> **Safety:** Assistant/demo software only. It is **not** a validated GMP system,
> not a QMS/MES replacement, and must never be used to approve/release batches or
> GMP documents. All generated documents are **DRAFT – FOR HUMAN REVIEW**.
> No GMP compliance is claimed. Demo passwords must be changed before any real use,
> and real/confidential manufacturing or patient data should not be entered.

## Login (demo users, PBKDF2-hashed passwords)
| Username | Password | Role | Write access |
|---|---|---|---|
| admin | admin123 | admin | all registers |
| qa | qa123 | qa | all registers |
| qc | qc123 | qc | deviations, QC samples, equipment |
| production | prod123 | production | deviations, batches, equipment, materials |

Other registers are read-only for a role without write access. Every login,
create and update is written to the **audit trail** table.

## Features
- **Operations Dashboard** – live SQLite counts (open/overdue deviations, OOS/OOT,
  calibration overdue, quarantine/expiring materials, review-due SOPs…), no hardcoded metrics
- **Document/SOP Register** – version, status, effective/review dates, prepared/approved by
- **Deviation & CAPA Register** – classification, RCA, CAPA, owner, due date, closure
- **Batch Register (BMR/BPR)** – stage, line clearance, mfg/exp dates
- **QC Sample Register** – specification, result, Pass/Fail/OOS/OOT, stability point
- **Equipment Register** – qualification, calibration/maintenance due dates
- **Warehouse Materials** – lot, quantity, expiry, Quarantine/Approved/Rejected, location
- **Audit Trail** – who did what, when; search + CSV export
- All registers: **search, status filter, CSV + Excel export**, add record, update status
- **Knowledge modules** – QA, QC, Production, Documentation, Validation, Regulatory
  (WHO GMP, Schedule M, ICH Q7–Q10, ALCOA+ summaries; verify official current text)
- **Workflows** – deviation (classification suggestion + draft report), SOP generator
  with DOCX download, change control, FMEA risk assessment, templates
  (BMR/BPR outline, training record, audit/line-clearance checklists, validation
  protocol/report, stability outline)
- **QC calculators** – assay %, %RSD, dilution, % dissolved (teaching aids)
- **Research PDF AI** – text extraction with page markers, objective/method/
  findings/conclusion/limitations by keyword, multi-paper compare, keyword search
  with page citations; optional AI answer grounded in extracted excerpts
- **Interview & Training** – QA/QC/Production question banks, keyword feedback
- **Optional AI API** – OpenAI-compatible; set `OPENAI_API_KEY` (and optionally
  `PHARMAQA_API_BASE`, `PHARMAQA_MODEL`) in environment or Streamlit secrets.
  Without a key, all local/database features work.

## Run locally
```bash
cd pharmaqa-ai
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Open http://localhost:8501 and log in with a demo user.
The SQLite database is created automatically at `data/pharmaqa.db` with demo
seed records on first run. Delete that file to reset demo data.
Set `PHARMAQA_DB` to use a different database path.

## Tests
```bash
python -m unittest discover -s tests -v
```
See `TEST_REPORT.md` for the actual executed results and limitations.

## Deploy on Streamlit Community Cloud
1. Push this folder to GitHub (main branch, `app.py` at repo root,
   `modules/` folder included – a missing `modules/` folder causes
   `ModuleNotFoundError`).
2. share.streamlit.io → New app → repo `rohitsharma97086-coder/pharmaqa-ai`,
   branch `main`, main file `app.py`.
3. Optional: App settings → Secrets → `OPENAI_API_KEY = "..."`.
4. Note: Streamlit Cloud filesystem is ephemeral – the SQLite database resets
   when the app restarts/redeploys. For persistent multi-user production data,
   move to a hosted database (e.g. Postgres) – not included here.

## Structure
```
app.py                  Streamlit UI (login, registers, dashboard, modules)
modules/db.py           SQLite schema, auth (hashed), CRUD, audit, dashboard counts
modules/knowledge.py    QA/QC/Production/Validation/Regulatory knowledge base
modules/generators.py   Draft SOP/deviation/change/risk/templates + DOCX export
modules/qc.py           QC calculators
modules/pdf_analyzer.py PDF extraction, sections, compare, keyword search
modules/interview.py    Interview banks + scoring feedback
modules/ai_engine.py    Optional OpenAI-compatible API (secrets/env only)
tests/                  unittest suite (core + database)
data/                   sample_topics.csv; pharmaqa.db created at runtime
.streamlit/config.toml  Blue/teal theme
```
