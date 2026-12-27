"""Department-wise interview question banks with model answers."""
BANKS = {
 "QA": [
  ("What is GMP?", "System ensuring consistent production and control to quality standards; give a line-clearance example."),
  ("Deviation vs CAPA?", "Deviation is a departure from an approved procedure/specification; CAPA fixes the cause and prevents recurrence, with an effectiveness check."),
  ("What is change control and why is approval before implementation important?", "Formal evaluation and approval of changes; impact on quality, validation, stability, regulatory filings and training is assessed before the change is made."),
  ("ALCOA+?", "Attributable, Legible, Contemporaneous, Original, Accurate + Complete, Consistent, Enduring, Available."),
  ("What would you check in a batch record review?", "Completeness, contemporaneous entries, signatures, yields/reconciliation, deviations, in-process results within limits, corrections per GDP."),
  ("ICH Q9 vs Q10?", "Q9 is quality risk management; Q10 is the pharmaceutical quality system across the lifecycle."),
 ],
 "QC": [
  ("HPLC principle?", "Separation by partitioning between stationary and mobile phases under high pressure; quantification vs a reference standard with system suitability."),
  ("OOS vs OOT?", "OOS is outside specification; OOT is within specification but outside the expected trend. Both need investigation per SOP; never test into compliance."),
  ("What parameters are in analytical method validation?", "Specificity, linearity, range, accuracy, precision, detection/quantitation limits and robustness as applicable per ICH Q2."),
  ("Dissolution: what must match the monograph?", "Apparatus, medium, volume, rpm, temperature, time points and acceptance criteria."),
  ("Why system suitability before sample analysis?", "It proves the chromatographic system is performing adequately (resolution, tailing, RSD) before results are generated."),
  ("FTIR use in QC?", "Identity testing by comparing the sample IR fingerprint with a reference standard."),
 ],
 "Production": [
  ("What is line clearance?", "Documented check that the area/line is clean and free of previous product, materials and documents before starting the next batch."),
  ("BMR vs BPR?", "Batch Manufacturing Record for manufacturing steps; Batch Packaging Record for packaging, coding and material reconciliation."),
  ("IPQC examples in compression?", "Weight variation, hardness, thickness, friability, disintegration as per BMR limits and frequency."),
  ("What do you do if a parameter goes out of limit during production?", "Stop/segregate as per SOP, inform supervisor and QA, raise deviation; never hide or continue without disposition."),
  ("Why yield reconciliation?", "To detect mix-ups, losses or errors by comparing input vs output quantities within justified limits."),
  ("Cleaning status labels?", "Clean/dirty status with product, date, validity and signatures prevents use of uncleaned equipment and cross-contamination."),
 ],
}
QUESTIONS = [(q, a) for bank in BANKS.values() for q, a in bank]
def score_answer(user_text, model_answer):
    """Simple keyword-overlap feedback (not a real assessment)."""
    stop = {"the","a","an","is","of","to","and","or","in","for","with","by","as","on"}
    key = {w.strip(".,()").lower() for w in model_answer.split()} - stop
    got = {w.strip(".,()").lower() for w in (user_text or "").split()} - stop
    if not key:
        return 0, []
    hit = key & got
    return round(len(hit) / len(key) * 100), sorted(key - got)[:8]
