# PharmaQA AI – Pharmaceutical Manufacturing ERP + QMS Prototype

Python + Streamlit pharmaceutical **operations-support prototype**: premium
navy/teal enterprise UI, database-backed department registers, structured
batch records, role-based login, audit trail, live management dashboard,
printable reports, plus QA/QC/Production/Validation knowledge, AI-assisted
draft documents, QC calculators, research-PDF analysis and interview training.

> **Safety:** Prototype/demo software only. It is **not** a validated GMP
> system, not a QMS/MES replacement, and must never be used to approve or
> release batches or GMP documents. No GMP compliance is claimed. Generated
> documents are **DRAFT – FOR HUMAN REVIEW**; demo batches and reports are
> stamped **SIMULATED DEMONSTRATION RECORD – NOT A GMP RECORD – NOT FOR
> BATCH RELEASE**. Change demo passwords before any real use; do not enter
> real/confidential manufacturing or patient data.

## Login (demo users, PBKDF2-hashed passwords)
| Username | Password | Role | Write access (summary) |
|---|---|---|---|
| admin | admin123 | admin | all registers |
| qa | qa123 | qa | QA/QC/production/warehouse registers, batch reviews |
| qc | qc123 | qc | deviations, QC samples/stability/instruments, IPC, equipment |
| production | prod123 | production | deviations, batches/stages/cleaning, materials, equipment |
| warehouse | wh123 | warehouse | materials, stock movements, dispensing, deviations |
| viewer | view123 | viewer | read-only everywhere |

Every login, create and update is written to the **audit trail** with user
and timestamp. Records are never deleted in the UI — close, obsolete or
reject via status so history stays traceable.

## Dashboard & navigation
Department-grouped sidebar (Operations, QA, QC, Production & Warehouse,
Engineering & Validation, Knowledge & AI), responsive KPI cards, quick
actions, status-distribution charts, department summary, upcoming due
dates (overdue first) and recent activity — **all queried live from the
database, no hardcoded metrics**.

## Registers (search, status filter, sort, CSV + Excel export, add + edit)
- **QA:** Document/SOP register, document revision history, deviation &
  CAPA, change control, internal audits, training records, SOP master &
  training acknowledgements (11 sample SOPs seeded, demo)
- **QC:** sample register (raw material / finished product / in-process /
  stability, Pass/Fail/OOS/OOT), stability studies, instrument usage log,
  QC workflow board (pending, OOS/OOT, stability pulls due)
- **Production & Warehouse:** product master, material master, formula/BOM,
  batch register (BMR/BPR), structured batch record, equipment cleaning,
  warehouse materials (lot/expiry/Quarantine-Approved-Rejected), stock
  movements
- **Engineering:** equipment register (qualification, calibration and
  preventive-maintenance due dates)
- Mandatory fields are enforced; every record carries
  created_at / created_by / updated_at.

## Production data module (simulated demo)
Four **DEMO-** oral-liquid batches — Paracetamol, Cetirizine, Antacid and
Vitamin B Complex — seeded with structured BMR/BPR sections: dispensing,
8 manufacturing stages, in-process checks, yield & reconciliation
(computed %), and production/QA review. Review is explicitly **not**
release; no batch is ever shown as released. Batch Record page downloads:
printable **PDF**, print **HTML**, Markdown and multi-sheet **Excel**,
all stamped SIMULATED. Seeding is idempotent and preserves existing
records in older databases (automatic column migration).

## Reports
Management summary, deviation & CAPA, QC samples, materials expiry,
training due, batch status, SOP master list — CSV, Excel, PDF and
print-HTML, all stamped SIMULATED DEMONSTRATION RECORD.

## Knowledge & AI (preserved)
- QA/QC/Production/Validation/Regulatory knowledge (WHO GMP, Schedule M,
  ICH Q7–Q10, ALCOA+ summaries — verify official current text; citations
  are never invented)
- AI-assisted drafts: SOP generator, deviation/CAPA, change control,
  FMEA risk assessment, templates — Markdown + DOCX, DRAFT-labelled
- QC calculators (assay %, %RSD, dilution, % dissolved) — teaching aids
- Research PDF analysis with page citations and multi-paper compare
- Interview & training question banks with keyword feedback
- Optional OpenAI-compatible AI API via `OPENAI_API_KEY` (env or Streamlit
  secrets; optional `PHARMAQA_API_BASE`, `PHARMAQA_MODEL`). Without a key,
  all local/database features work.

## Run locally
```bash
cd pharmaqa-ai
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Open http://localhost:8501 and log in with a demo user. SQLite database is
created at `data/pharmaqa.db` with demo seed data on first run (delete the
file to reset). Set `PHARMAQA_DB` for a different path.

## Tests
```bash
python -m unittest discover -s tests -v
```
See `TEST_REPORT.md` for executed results and honest limitations.

## Deploy on Streamlit Community Cloud
1. Push this folder to GitHub (main branch, `app.py` at repo root,
   `modules/` included — a missing `modules/` causes ModuleNotFoundError).
2. share.streamlit.io → New app → repo, branch `main`, main file `app.py`.
3. Optional secrets: `OPENAI_API_KEY = "..."`.
4. **Persistence warning:** Streamlit Cloud filesystem is ephemeral — the
   SQLite database resets on restart/redeploy. For persistent multi-user
   production data, move to a hosted database (e.g. Postgres); not included.

## Structure
```
app.py                  Streamlit UI (login, dashboard, registers, modules)
modules/db.py           SQLite schema/migration, auth, CRUD, audit, seeds,
                        dashboard counts, structured batch_record()
modules/reports.py      Batch-record + summary reports (MD/HTML/PDF)
modules/knowledge.py    QA/QC/Production/Validation/Regulatory knowledge
modules/generators.py   Draft SOP/deviation/change/risk/templates + DOCX
modules/qc.py           QC calculators
modules/pdf_analyzer.py PDF extraction, sections, compare, search
modules/interview.py    Interview banks + scoring feedback
modules/ai_engine.py    Optional OpenAI-compatible API (secrets/env only)
tests/                  unittest suite (core + DB + production)
data/                   sample_topics.csv; pharmaqa.db created at runtime
.streamlit/config.toml  Navy/teal theme
```
