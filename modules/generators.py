def sop_draft(title,dept,purpose,steps):
    s="\n".join(f"{i+1}. {x}" for i,x in enumerate(steps if steps else ["[Add step]"]))
    return f"""# DRAFT SOP — NOT AN APPROVED GMP DOCUMENT
Title: {title} | Department: {dept} | Status: DRAFT v0.1
## 1 Purpose\n{purpose}
## 2 Scope\n[Define area/product]
## 3 Responsibilities\nOperator / Supervisor / QA
## 4 Procedure\n{s}
## 5 Records\n[Form numbers]
## 6 References\n[Verify current guidelines]
> Requires qualified human review and QA approval before use."""
def capa_draft(event,impact,root):
    return f"""# Deviation / CAPA Draft (not approved)
Event: {event}\nImpact assessment: {impact}\nProvisional root cause: {root}
Correction: [immediate] \nCorrective action: [fix cause, owner, due date]
Preventive action: [stop recurrence] \nEffectiveness check: [how/when]
> QA disposition required. Do not release batch based on this draft."""
