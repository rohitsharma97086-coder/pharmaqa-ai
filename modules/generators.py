"""Draft document generators. Every output is a DRAFT for human review."""
import io
DRAFT = "DRAFT - FOR HUMAN REVIEW - NOT AN APPROVED GMP DOCUMENT"

def sop_draft(title, dept, purpose, steps, scope="", doc_no="SOP-XXX-000",
              version="0.1", effective="[on approval]"):
    s = "\n".join(f"{i+1}. {x}" for i, x in enumerate(steps or ["[Add step]"]))
    return f"""# {DRAFT}
# Standard Operating Procedure
| Field | Detail |
|---|---|
| Title | {title} |
| Department | {dept} |
| Document No. | {doc_no} |
| Version | {version} (draft) |
| Effective date | {effective} |
| Supersedes | [previous version / NA] |
| Review date | [set per site SOP] |

## 1 Purpose
{purpose or '[State purpose]'}
## 2 Scope
{scope or '[Define area / product / equipment]'}
## 3 Responsibilities
Operator: perform as written. Supervisor: verify. QA: approve and ensure training.
## 4 Definitions
[Define terms / abbreviations]
## 5 Procedure
{s}
## 6 Records
[Form numbers and retention]
## 7 References
[Verify current guidelines / monographs - do not cite from memory]
## 8 Revision history
| Version | Date | Change | By |
|---|---|---|---|
| {version} | [date] | Draft created | [name] |
> Requires qualified human review, QA approval and training before use."""

def classify_deviation(impact_on_quality, batch_affected, repeat):
    """Simple transparent rule-based suggestion; QA makes the real call."""
    if impact_on_quality == "High" or (batch_affected and repeat):
        return "Critical (suggested)"
    if impact_on_quality == "Medium" or batch_affected or repeat:
        return "Major (suggested)"
    return "Minor (suggested)"

def deviation_draft(event, impact, root, classification="", correction="",
                    corrective="", preventive="", effectiveness=""):
    return f"""# {DRAFT}
# Deviation Report
Classification (suggested, QA to confirm): {classification or '[QA to classify]'}
## Event description
{event}
## Immediate correction / containment
{correction or '[What was done immediately]'}
## Impact assessment (product / batch / patient safety)
{impact}
## Investigation questions
- What exactly happened, when, and who detected it?
- Which batches, materials, equipment and records are affected?
- Was the approved procedure followed? Was training current?
- Has this happened before (trend / repeat)?
## Root cause (5-Why / Ishikawa - evidence based)
{root}
## CAPA
Corrective action: {corrective or '[fix cause, owner, due date]'}
Preventive action: {preventive or '[stop recurrence elsewhere]'}
Effectiveness check: {effectiveness or '[how and when verified]'}
## Human review and approval status
Prepared by: [name/date] | Reviewed by QA: [pending] | Approved by: [pending]
> QA disposition required. Never release a batch based on this draft."""

def capa_draft(event, impact, root):
    return deviation_draft(event, impact, root)

def change_control_draft(title, current, proposed, justification, impact=""):
    return f"""# {DRAFT}
# Change Control Form
Title: {title}
## Current state
{current}
## Proposed change
{proposed}
## Justification
{justification}
## Impact / risk assessment (quality, safety, regulatory, validation, stability, documentation, training)
{impact or '[Assess each area; attach evidence]'}
## Action plan
| Action | Owner | Due date | Status |
|---|---|---|---|
| [action] | [name] | [date] | Open |
## Approval BEFORE implementation
QA: [pending] | Regulatory: [pending] | Production/QC: [pending]
## Effectiveness review
[How and when the change will be verified]
> Do not implement before required approvals."""

def risk_assessment_draft(process, failure_mode, effect, severity, occurrence, detection):
    rpn = severity * occurrence * detection
    return f"""# {DRAFT}
# Risk Assessment (FMEA style, ICH Q9 principles)
Process: {process}
Failure mode: {failure_mode}
Potential effect: {effect}
Severity: {severity} | Occurrence: {occurrence} | Detection: {detection}
Risk Priority Number (S x O x D): {rpn}
Risk controls: [existing + proposed]
Residual risk and acceptability: [qualified team decision]
Review trigger/date: [set]
> Scores are team judgements, not measured data. Qualified review required."""

TEMPLATES = {
 "Batch Manufacturing Record (BMR) outline": "# {d}\n# BMR Outline\nProduct: [ ] Batch No: [ ] Batch size: [ ]\n## Materials (name, code, qty, lot, dispensed by/checked by)\n## Equipment (ID, cleaning status, calibration due)\n## Process steps (step, parameter, limit, actual, done by, checked by, time)\n## In-process checks and results\n## Yield reconciliation\n## Deviations during batch: [none / ref]\n## Prepared / Reviewed / QA review signatures\n> Outline only - real BMR must be the approved site document.",
 "Batch Packaging Record (BPR) outline": "# {d}\n# BPR Outline\nProduct: [ ] Batch No: [ ] Pack size: [ ]\n## Packaging materials and reconciliation (issued, used, returned, destroyed)\n## Line clearance confirmation\n## Coding/printing checks (batch, mfg, exp)\n## In-process checks\n## Yield and reconciliation\n## Signatures: operator / supervisor / QA\n> Outline only - real BPR must be the approved site document.",
 "Training Record": "# {d}\n# Training Record\nTopic/SOP: [ ] Version: [ ] Trainer: [ ] Date: [ ]\n| Trainee | Department | Signature | Assessment result |\n|---|---|---|---|\n| [name] | [dept] | | [pass/retrain] |\nEffectiveness check: [quiz / demonstration]\n> Training must be completed before the effective date.",
 "Audit Checklist": "# {d}\n# Audit Preparation Checklist\n- [ ] Current SOP list and versions available\n- [ ] Training records complete\n- [ ] Deviation/CAPA/change-control logs reviewed for overdue items\n- [ ] Equipment qualification and calibration status\n- [ ] Cleaning and line-clearance records\n- [ ] Data-integrity controls: unique logins, audit trails\n- [ ] Warehouse: status labels, FEFO, temperature records\n- [ ] Previous audit findings closed with evidence\n> Checklist aid only; audit conclusions need evidence.",
 "Line Clearance Checklist": "# {d}\n# Line Clearance Checklist\nArea/line: [ ] Previous product: [ ] Next product/batch: [ ]\n- [ ] Previous materials, labels and documents removed\n- [ ] Equipment cleaned, status label verified\n- [ ] Area inspected (including hard-to-see places)\n- [ ] Correct materials and documents for next batch\nCleared by Production: [sign/date] | Verified by QA: [sign/date]",
 "Validation Protocol outline": "# {d}\n# Validation Protocol Outline\nTitle: [ ] Protocol No: [ ] Version: [draft]\n## Objective\n## Scope\n## Responsibilities\n## Prerequisites (qualification, calibration, training)\n## Acceptance criteria (predefined, justified)\n## Sampling / test plan\n## Deviation handling during execution\n## Report and conclusion requirements\n> Protocol must be approved before execution.",
 "Validation Report outline": "# {d}\n# Validation Report Outline\nProtocol reference: [ ]\n## Results vs acceptance criteria (attach raw data references)\n## Deviations and their disposition\n## Conclusion (by qualified personnel)\n## Revalidation / periodic review triggers\n> Conclusion requires qualified human review and QA approval.",
 "Stability Documentation outline": "# {d}\n# Stability Study Documentation Outline\nProduct/batch: [ ] Condition: [long-term/accelerated per protocol]\n## Pull points and tests\n## Results table (attach data)\n## Trend / OOT review\n## Shelf-life conclusion by qualified personnel\n> Follow ICH Q1 and the approved stability protocol.",
}
def template_draft(name):
    return TEMPLATES[name].replace("{d}", DRAFT)

def to_docx_bytes(markdown_text, title="PharmaQA AI Draft"):
    """Convert simple markdown-ish text to DOCX. Requires python-docx."""
    from docx import Document
    doc = Document()
    doc.add_heading(title, level=0)
    for line in markdown_text.splitlines():
        line = line.rstrip()
        if line.startswith("# "):
            doc.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=2)
        elif line.startswith("- [ ]"):
            doc.add_paragraph(line[6:], style="List Bullet")
        elif line.strip():
            doc.add_paragraph(line)
    buf = io.BytesIO(); doc.save(buf)
    return buf.getvalue()
