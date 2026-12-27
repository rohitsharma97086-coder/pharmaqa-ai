KB={
"gmp":("Good Manufacturing Practice","System ensuring products are consistently produced and controlled to quality standards.","Tablet compression area line clearance before batch start.","Follow SOPs, contemporaneous records, trained personnel.","WHO GMP / Schedule M (verify current version)"),
"capa":("Corrective and Preventive Action","Corrective action fixes detected nonconformity cause; preventive action stops potential recurrence.","Repeated weight variation -> investigate feeder, fix + add in-process check.","Root cause first, effectiveness check mandatory.","ICH Q10"),
"deviation":("Deviation","Departure from approved procedure/specification.","Temperature excursion in storage.","Record, assess impact, QA disposition; never hide.","ICH Q10 / site SOP"),
"validation":("Validation","Documented evidence process consistently produces result meeting predetermined specs.","Process validation 3 batches (site protocol).","Protocol, acceptance criteria, report, revalidation triggers.","ICH Q8/Q9/Q10"),
"hplc":("HPLC","High Performance Liquid Chromatography separates/quantifies components.","Assay of paracetamol tablet.","System suitability, calibrated standards, audit trail.","Pharmacopoeia monograph (IP/USP)"),
"dissolution":("Dissolution Testing","Measures drug release from dosage form over time.","IR tablet % dissolved at 30 min.","Apparatus, medium, rpm per monograph.","IP/USP general chapter"),
"sop":("SOP","Standard Operating Procedure: approved step-by-step instructions.","SOP for balance calibration.","Draft != approved; training before effective date.","Site QMS"),
"bmr":("BMR/BPR","Batch Manufacturing/Packing Record: executed record of a batch.","Entries signed contemporaneously, no backdating.","GDP: ALCOA+ principles.","Schedule M / WHO GMP"),
"assay":("Assay","Quantitative determination of active ingredient content.","98-102% of label claim (example only, check monograph).","Use validated method.","Product monograph"),
"change control":("Change Control","Formal system to evaluate/approve changes.","Change in excipient supplier.","Impact assessment, approval before implementation.","ICH Q10"),
}
def answer(q):
    ql=q.lower()
    for k,v in KB.items():
        if k in ql:
            return {"topic":k.upper(),"definition":v[0],"explanation":v[1],"example":v[2],"application":v[3],"reference":v[4]}
    return None
