# PharmaQA AI – Test Report (Industry / Operations Edition)

Executed 2026-12-28 (IST) in a clean venv with streamlit 1.69.0, pandas,
pypdf, python-docx, openpyxl installed from requirements.

| # | Test | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | Python syntax compile (app.py, modules/*.py, tests/*.py) | No errors | COMPILE-OK | Pass |
| 2 | Unit tests `python -m unittest discover -s tests -v` | All pass | 17 tests ran, OK (1.7s) | Pass |
| 3 | Knowledge base (≥30 topics, QA/QC/Production/Validation, CAPA answer, unknown → None, regulatory list) | Correct entries | As expected | Pass |
| 4 | Generators (SOP draft + DRAFT label, deviation classification, change control, FMEA RPN, all templates) | Draft text with safety labels | As expected | Pass |
| 5 | QC calculators (assay 100%, % dissolved 96%, dilution 0.1, %RSD, divide-by-zero error) | Correct values | As expected | Pass |
| 6 | Interview banks QA/QC/Production + keyword scoring | Banks present, score > 0 | As expected | Pass |
| 7 | PDF pipeline (pypdf blank-page extraction, section extraction with [p.1] citation, keyword search, summarize) | Text + sections | As expected | Pass |
| 8 | Real PDF extraction (existing resume PDF) | Text extracted | 301 words, 2345 chars, 1 page, no error | Pass |
| 9 | DOCX generation from SOP draft | Valid DOCX (PK zip) | 37,188 bytes, starts with PK | Pass |
| 10 | AI engine without API key | Graceful fallback message | "No API key configured…" | Pass |
| 11 | DB login/roles (qa/qa123 ok, wrong password rejected, unknown user rejected) | Correct auth | As expected | Pass |
| 12 | Passwords hashed (PBKDF2, plaintext absent) | Hash stored | As expected | Pass |
| 13 | DB CRUD + role permissions (qa adds/updates document; qc blocked with PermissionError) | CRUD works, permission enforced | As expected | Pass |
| 14 | All 6 registers seeded with demo records | Non-empty | As expected | Pass |
| 15 | Dashboard counts from real DB (documents_total matches rows; adding deviation increments open count) | Live counts | As expected | Pass |
| 16 | Audit trail (LOGIN and CREATE entries recorded) | Entries present | As expected | Pass |
| 17 | Search + status filter (materials Quarantine) | Filtered rows only | As expected | Pass |
| 18 | Streamlit AppTest: login screen renders, qa login succeeds, operations dashboard metrics show DB values (Documents 3, Effective SOPs 2, Overdue deviations 1, Calibration overdue 1), 18 sidebar pages, deviation register page renders with dataframe, no exceptions | App runs end-to-end | No exceptions | Pass |
| 19 | Headless server smoke (`streamlit run`, HTTP GET /) | HTTP 200 | HTTP 200 | Pass |

## Known limitations (honest)
- **Not a validated GMP system.** No GMP compliance claim; not for batch
  release, regulatory records, or confidential manufacturing/patient data.
- Demo users/passwords are published in README – change before any real use.
  No password-change UI, no user-management UI, no session timeout.
- SQLite is single-file; on Streamlit Community Cloud the filesystem is
  ephemeral, so data resets on restart/redeploy. Multi-user concurrent
  writing is limited; a hosted Postgres would be needed for production.
- Audit trail records login/create/update/logout, but records can still be
  edited directly in the database file; it is not a tamper-proof e-record
  system (no e-signatures, no 21 CFR Part 11 claim).
- PDF analysis is keyword-based extraction quoting the paper's own sentences;
  tables extract as plain text, scanned/image PDFs yield no text (no OCR),
  and section detection can miss content. Verify in the original PDF.
- AI API integration code is implemented but was **not tested with a real API
  key** (none configured); only the no-key fallback was tested.
- Interview scoring is simple keyword overlap, not a formal assessment.
- QC calculators are simplified teaching formulas; reported results must use
  the validated method/monograph and site SOP.
- Knowledge/regulatory entries are summaries naming guideline families;
  clauses/versions must be verified in the official current text.
- Mobile responsiveness: Streamlit wide layout with columns; not tested on a
  physical phone in this run.
- Excel export uses openpyxl via pandas; CSV/Excel buttons render in AppTest
  pages but file download itself was not clicked in automated tests.
