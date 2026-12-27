# PharmaQA AI – Test Report (ERP + QMS Redesign + Production Data Module)

Executed 2026-12-28 (IST) in the project venv: streamlit 1.69.0, pandas,
pypdf, python-docx, openpyxl. Only tests actually run are listed as Pass.

| # | Test | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | Syntax compile (app.py, modules/db.py, modules/reports.py) | No errors | compile-ok | Pass |
| 2 | Unit tests `python -m unittest discover -s tests` | All pass | 28 tests ran, OK (core 10, DB 11, production 7) | Pass |
| 3 | DB auth/roles incl. new warehouse + viewer; viewer writes nowhere; warehouse writes materials/stock/dispensing, blocked from documents | Enforced | As expected | Pass |
| 4 | Mandatory-field validation (blank doc_no rejected); created_by/updated_at attribution; update of missing record rejected | Enforced | As expected | Pass |
| 5 | Dashboard helpers: new counts (CAPA pending, change controls, pending approvals, QC pending, stability, training due), upcoming_due sorted with Overdue states, status distribution sums to row count, department summary, recent activity | Live DB values | As expected | Pass |
| 6 | Seed idempotency (re-running _seed_demo + _seed_production changes no row counts) | No duplicates | As expected | Pass |
| 7 | Old-schema DB migration: legacy document row preserved, created_by/updated_at + batch columns added, warehouse user + new registers seeded | Records preserved | As expected | Pass |
| 8 | Production masters: ≥4 products (Oral Liquid present), ≥10 materials, formula/BOM rows | Seeded | 5 products, 12 materials, 16 formula rows | Pass |
| 9 | DEMO batches: 4 simulated (Paracetamol/Cetirizine/Antacid/Vitamin B oral liquids), DEMO-* numbers, no "Released" status anywhere incl. reviews | Simulated only | As expected | Pass |
| 10 | Structured batch record DEMO-CET-001: dispensing/stages(1-8)/IPC/reconciliation/reviews non-empty; bulk yield 99.2% computed | Correct | As expected | Pass |
| 11 | SOP master ≥8 SOPs; training acknowledgements Pending + Acknowledged present | Seeded | 11 SOPs, 5 acks | Pass |
| 12 | Reports: batch-record markdown has SIMULATED stamp + all sections; PDF starts %PDF, pypdf reads 2 pages, stamp in extracted text; print HTML has banner + tables; all 7 summary reports return rows | Valid outputs | As expected | Pass |
| 13 | AppTest end-to-end: qa login, dashboard KPI cards + due dates + recent activity render, quick-action navigates to Deviation register | No exceptions | As expected | Pass |
| 14 | AppTest page walk: all 31 pages across 6 nav groups render (incl. Product/Material/Formula masters, Batch Record, SOP Master & Ack, QC Workflow, Reports) | No exceptions | ALL APPTEST PAGES PASSED | Pass |
| 15 | AppTest UI add-record: qa adds SOP-QA-777 via form, row in DB with created_by=qa | Saved | As expected | Pass |
| 16 | AppTest viewer read-only: no save button on Warehouse Materials, read-only notice shown | Enforced | As expected | Pass |
| 17 | Headless server smoke (`streamlit run`, HTTP GET /) | HTTP 200 | HTTP 200 | Pass |
| 18 | Earlier core tests retained: knowledge, generators + DRAFT labels, QC calculators, interview, PDF extraction/sections, DOCX, AI no-key fallback | Still pass | In the 28-test run | Pass |

Bug found and fixed during testing: duplicate download-button element IDs on
Validation/Production template pages (pre-existing); download buttons now use
unique keys.

## Known limitations (honest)
- **Not a validated GMP system.** No GMP compliance claim; never for batch
  release, regulatory records, or confidential manufacturing/patient data.
  Demo batches/products/SOPs are simulated training data, clearly labelled.
- Demo users/passwords are published in README – change before any real use.
  No password-change/user-management UI, no session timeout.
- SQLite single-file; on Streamlit Community Cloud the filesystem is
  ephemeral, so data resets on restart/redeploy. Hosted Postgres needed for
  persistent multi-user production.
- Audit trail logs login/create/update/logout but is not tamper-proof; no
  e-signatures, no 21 CFR Part 11 claim. Records are never deleted in the UI
  (close/obsolete/reject via status), but the DB file itself can be edited.
- Batch Record page: add-row per section; editing existing child rows is via
  the generic registers/DB, not inline in the batch view. Yield is simple
  actual/theoretical arithmetic on entered/demo numbers.
- PDF reports use a dependency-free text layout (no tables/graphics);
  print-HTML gives formatted tables via browser Print. Excel/CSV exports
  render as buttons; actual browser download click not automated.
- AI API code implemented but **not tested with a real API key**; only the
  no-key local fallback was tested. AI output is DRAFT, citations not invented.
- PDF research analysis is keyword extraction; scanned PDFs yield no text
  (no OCR); verify values in the original paper.
- QC calculators/interview scoring are teaching aids, not validated methods
  or formal assessments.
- Mobile: responsive KPI grid + collapsible sidebar in CSS; not tested on a
  physical phone in this run.
- GitHub push / Streamlit Cloud redeploy were **not** done in this run.
