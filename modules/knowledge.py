"""Local knowledge base. Entry: (dept, definition, explanation, example,
application, reference). References name the guideline family only - always
verify current version/clause in the official source."""
KB = {
 "gmp": ("QA","Good Manufacturing Practice","System ensuring products are consistently produced and controlled to quality standards appropriate to intended use.","Tablet compression area line clearance before batch start.","Follow SOPs, contemporaneous records, trained personnel, qualified equipment.","WHO GMP / Schedule M, India (verify current version)"),
 "glp": ("QA","Good Laboratory Practice","Quality system for planning, performing, monitoring, recording and reporting non-clinical safety studies.","Preclinical toxicity study records and archives.","Study plan, SOPs, QA unit, raw-data retention.","OECD GLP principles (verify current version)"),
 "qms": ("QA","Quality Management System","Management system directing and controlling quality across the product lifecycle.","Deviation, CAPA, change control and management review working together.","Management responsibility, continual improvement, knowledge management.","ICH Q10"),
 "capa": ("QA","Corrective and Preventive Action","Corrective action fixes the cause of a detected nonconformity; preventive action stops a potential one.","Repeated weight variation -> investigate feeder, fix it and add an in-process check.","Root cause first; effectiveness check is mandatory.","ICH Q10"),
 "deviation": ("QA","Deviation","Departure from an approved procedure, specification or established standard.","Temperature excursion in a storage area.","Record immediately, assess impact, QA disposition; never hide or backdate.","ICH Q10 / site SOP"),
 "change control": ("QA","Change Control","Formal system to propose, evaluate, approve and implement changes.","Change of an excipient supplier.","Impact/risk assessment and approval BEFORE implementation; effectiveness review.","ICH Q10"),
 "document control": ("QA","Document Control","Control of creation, review, approval, issue, revision and obsolescence of documents.","Only the current effective SOP version is available at point of use.","Version, effective date, training before use, archive of superseded copies.","WHO GMP / Schedule M (verify current version)"),
 "audit": ("QA","Audit Preparation","Systematic, independent examination of whether activities comply with planned arrangements.","Internal audit of warehouse before a regulatory inspection.","Checklist, evidence trails, CAPA for findings, follow-up audit.","WHO GMP / ICH Q10 (verify current version)"),
 "risk assessment": ("QA","Quality Risk Management","Systematic process for assessment, control, communication and review of risks to quality.","FMEA for a filling-line failure mode.","Risk tools (FMEA, Ishikawa, 5-Why); effort proportional to risk.","ICH Q9"),
 "data integrity": ("QA","Data Integrity / ALCOA+","Data must be Attributable, Legible, Contemporaneous, Original, Accurate + Complete, Consistent, Enduring, Available.","Analyst signs and dates an entry at the time of the test, no backdating.","Audit trails, unique logins, no shared passwords, second-person review.","ALCOA+ principles; verify current regulator guidance"),
 "oos": ("QC","Out of Specification (OOS)","A test result outside the established specification.","Assay result below the lower specification limit in the monograph.","Phase I lab investigation first; no testing into compliance; QA disposition.","Site OOS SOP / pharmacopoeia monograph (verify current)"),
 "oot": ("QC","Out of Trend (OOT)","A result within specification but outside the expected trend.","Stability assay dropping faster than previous batches.","Trend review, alert/action limits, investigation per SOP.","Site SOP / ICH Q10"),
 "hplc": ("QC","HPLC","High Performance Liquid Chromatography separates and quantifies components by partitioning between stationary and mobile phases under pressure.","Assay of a paracetamol tablet against a reference standard.","System suitability, calibrated standards, audit trail, validated method.","Pharmacopoeia monograph IP/USP (verify current)"),
 "uv": ("QC","UV-Visible Spectroscopy","Measures absorbance of light by a solution; concentration follows Beer-Lambert law within the validated range.","Assay by absorbance at lambda-max vs standard.","Blank, matched cuvettes, linearity range, instrument calibration.","Pharmacopoeia general chapter (verify current)"),
 "ftir": ("QC","FTIR","Fourier-transform infrared spectroscopy identifies functional groups / identity by IR absorption fingerprint.","Identity test comparing sample spectrum with reference standard.","Dry sample, background scan, spectral match criteria per SOP.","Pharmacopoeia general chapter (verify current)"),
 "dissolution": ("QC","Dissolution Testing","Measures rate and extent of drug release from a dosage form under defined conditions.","Immediate-release tablet, % dissolved at a stated time point.","Apparatus, medium, rpm, temperature exactly per monograph.","IP/USP general chapter (verify current)"),
 "assay": ("QC","Assay","Quantitative determination of active ingredient content.","Result expressed as % of label claim (limits only from the monograph).","Use a validated method and qualified reference standard.","Product monograph (verify current)"),
 "method validation": ("QC","Analytical Method Validation","Documented evidence an analytical procedure is suitable for its intended purpose.","Validating an HPLC assay for specificity, linearity, accuracy, precision.","Parameters per ICH Q2; protocol, acceptance criteria, report.","ICH Q2 (verify current version)"),
 "stability": ("QC","Stability Study","Studies how quality varies with time under temperature, humidity and light to set shelf life and storage.","Long-term and accelerated studies on registration batches.","Stability protocol, chambers, pull points, trend/OOT review.","ICH Q1 family (verify current version)"),
 "bmr": ("Production","BMR/BPR","Batch Manufacturing/Packing Record: the executed, contemporaneous record of a batch.","Entries signed as each step is performed; no backdating.","Good documentation practice, ALCOA+, QA batch-record review; release decision only by authorised personnel.","Schedule M / WHO GMP (verify current version)"),
 "line clearance": ("Production","Line Clearance","Documented check that an area or line is clean and free of previous product and materials before starting.","Checklist signed by production and QA before compression starts.","Remove previous labels/materials, verify equipment status and cleanliness.","WHO GMP / site SOP"),
 "ipqc": ("Production","In-Process Quality Control","Checks during manufacturing to monitor and adjust the process within limits.","Tablet weight variation, hardness, friability during compression.","Defined frequency, alert/action limits, documented actions.","Site SOP / BMR"),
 "cleaning": ("Production","Equipment Cleaning","Cleaning procedures that prevent cross-contamination and carry-over between products or batches.","Cleaning logbook with agent, method, and status label (clean/dirty).","Validated cleaning, hold times, visual and analytical verification where required.","WHO GMP / site SOP"),
 "validation": ("Validation","Validation","Documented evidence a process or procedure consistently produces a result meeting predetermined specifications.","Process validation batches run under an approved protocol.","Protocol, acceptance criteria, report, revalidation triggers.","ICH Q8/Q9/Q10 (verify current)"),
 "qualification": ("Validation","Equipment Qualification DQ/IQ/OQ/PQ","Design, Installation, Operational and Performance Qualification prove equipment is suitable and performs as intended.","IQ: installed per spec; OQ: operates over ranges; PQ: performs with product or placebo.","URS -> DQ -> IQ/OQ/PQ, calibrated instruments, deviation handling.","WHO GMP / site validation SOP"),
 "cleaning validation": ("Validation","Cleaning Validation","Evidence cleaning consistently reduces residues and microbes to predetermined acceptable limits.","Worst-case product, hardest-to-clean locations, swab/rinse sampling.","Acceptance-limit rationale by qualified personnel, validated analytical method.","Site SOP / current guidance (verify)"),
 "csv": ("Validation","Computerized System Validation","Evidence a computerized system does what it is intended to do, with data integrity controls.","HPLC CDS audit trail, user access levels, backup/restore test.","Risk-based approach, access control, audit-trail review.","Site SOP / current guidance (verify)"),
 "sop": ("Documentation","SOP","Standard Operating Procedure: approved, step-by-step instructions for a routine operation.","SOP for balance calibration.","Draft is NOT approved; training before the effective date.","Site QMS"),
 "schedule m": ("Regulatory","Schedule M, India","Indian GMP requirements for premises, equipment, manufacture and quality control of drugs; a revised Schedule M was notified by the Government of India.","Facility and QMS expectations for Indian manufacturers.","Always read the current official Gazette text; do not rely on summaries for compliance.","Drugs and Cosmetics Rules, Schedule M (official current text)"),
 "who gmp": ("Regulatory","WHO GMP","WHO Good Manufacturing Practices guidance used widely for pharmaceutical quality systems.","Quality system, sanitation, qualification and validation expectations.","Use the current WHO TRS annex text from WHO.","WHO GMP (current TRS annex)"),
 "ich q7": ("Regulatory","ICH Q7","GMP guide for Active Pharmaceutical Ingredients.","API manufacturing controls, batch records, change control.","Applies to APIs; read the current ICH text.","ICH Q7 (current version)"),
 "ich q8": ("Regulatory","ICH Q8","Pharmaceutical Development: quality by design, design space, control strategy.","Identifying critical quality attributes during development.","Development knowledge supports the control strategy.","ICH Q8 (current version)"),
 "ich q9": ("Regulatory","ICH Q9","Quality Risk Management principles and tools.","FMEA to prioritise a contamination risk.","Risk assessment, control, communication, review.","ICH Q9 (current version)"),
 "ich q10": ("Regulatory","ICH Q10","Pharmaceutical Quality System across the product lifecycle.","Deviation, CAPA, change control and management review.","Continual improvement and knowledge management.","ICH Q10 (current version)"),
}
REGULATORY = [
 ("WHO GMP","Global","WHO TRS annex (current)","Quality system, premises, qualification, validation, documentation."),
 ("Schedule M (incl. revised)","India","Drugs and Cosmetics Rules (official Gazette)","Indian GMP for drug manufacture; read the official current text."),
 ("ICH Q7","International","ICH","GMP for APIs."),
 ("ICH Q8","International","ICH","Pharmaceutical development / QbD."),
 ("ICH Q9","International","ICH","Quality risk management."),
 ("ICH Q10","International","ICH","Pharmaceutical quality system."),
 ("ICH Q2","International","ICH","Analytical procedure validation."),
 ("ICH Q1","International","ICH","Stability testing."),
 ("Data Integrity / ALCOA+","Global","Regulator guidance (verify current)","Attributable, Legible, Contemporaneous, Original, Accurate + Complete, Consistent, Enduring, Available."),
 ("GLP","Global","OECD principles","Non-clinical safety studies."),
]
DEPARTMENTS = ["QA","QC","Production","Documentation","Validation","Regulatory"]
def topics_for(dept=None):
    return [k for k, v in KB.items() if dept is None or v[0] == dept]
def answer(q):
    ql = (q or "").lower(); best = None
    for k, v in KB.items():
        if k in ql and (best is None or len(k) > len(best[0])):
            best = (k, v)
    if not best:
        return None
    k, v = best
    return {"topic": k.upper(), "department": v[0], "definition": v[1],
            "explanation": v[2], "example": v[3], "application": v[4],
            "reference": v[5],
            "verification": "Local knowledge entry. Verify against the current official guideline/monograph before regulated use."}
def search(term):
    t = (term or "").lower()
    return [k for k, v in KB.items() if t in k or t in " ".join(v).lower()]
