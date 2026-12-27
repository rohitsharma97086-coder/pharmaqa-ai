"""Printable reports for PharmaQA AI.
Every report is stamped SIMULATED DEMONSTRATION RECORD. These are training/
demonstration outputs - not GMP records, never a batch release decision.
PDF generation is dependency-free (simple text layout, Helvetica)."""
import html
from datetime import datetime
from modules.db import SIMULATED_LABEL, batch_record, list_records, dashboard_counts

def _table_md(rows, cols):
    if not rows:
        return "_No records._\n"
    head = "| " + " | ".join(c.replace("_", " ").title() for c in cols) + " |"
    sep = "|" + "---|" * len(cols)
    body = ["| " + " | ".join(str(r.get(c, "") if r.get(c) is not None else "")
                              for c in cols) + " |" for r in rows]
    return "\n".join([head, sep] + body) + "\n"

def batch_record_markdown(conn, batch_no):
    rec = batch_record(conn, batch_no)
    if not rec:
        return f"# Batch record not found: {batch_no}\n"
    b = rec["batch"]
    lines = [
      f"# Batch Manufacturing / Packaging Record - {batch_no}",
      f"**{SIMULATED_LABEL}**",
      "",
      f"- Product: {b.get('product','')} ({b.get('product_code','')})",
      f"- Record type: {b.get('record_type','')} | Batch size: "
      f"{b.get('batch_size','')} {b.get('batch_unit','')}",
      f"- Stage: {b.get('stage','')} | Status: {b.get('status','')} | "
      f"Line clearance: {b.get('line_clearance','')} by {b.get('cleared_by','')}",
      f"- Mfg date: {b.get('mfg_date','')} | Exp date: {b.get('exp_date','')}",
      f"- Review status: {b.get('review_status','')} "
      "(review is not release; no release decision is made by this system)",
      f"- Simulated demo batch: {'YES' if b.get('simulated') else 'No'}",
      "",
      "## 1. Dispensing",
      _table_md(rec["dispensing"],
                ["material_code","material_name","lot_no","required_qty",
                 "dispensed_qty","unit","dispensed_by","checked_by","status"]),
      "## 2. Manufacturing stages",
      _table_md(rec["stages"],
                ["stage_no","stage_name","instruction","start_time","end_time",
                 "operator","status","remarks"]),
      "## 3. In-process checks (IPC)",
      _table_md(rec["ipc"],
                ["stage","parameter","specification","result","status","checked_by"]),
      "## 4. Yield & reconciliation",
      _table_md(rec["reconciliation"],
                ["item","theoretical_qty","actual_qty","unit","yield_percent","status"]),
      "## 5. Batch record review (not release)",
      _table_md(rec["reviews"],
                ["review_type","reviewer","review_date","comments","status"]),
      f"Generated {datetime.now().isoformat(timespec='seconds')} by PharmaQA AI. "
      f"{SIMULATED_LABEL}.",
    ]
    return "\n".join(lines)

def summary_report(conn, kind):
    """Return (title, rows) for summary reports from live records."""
    counts = dashboard_counts(conn)
    if kind == "Management summary":
        return kind, [{"metric": k.replace("_", " ").title(), "value": v}
                      for k, v in counts.items()]
    if kind == "Deviation & CAPA summary":
        return kind, list_records(conn, "deviations")
    if kind == "QC sample summary":
        return kind, list_records(conn, "qc_samples")
    if kind == "Materials expiry report":
        rows = sorted(list_records(conn, "materials"),
                      key=lambda r: str(r.get("expiry_date") or "9999"))
        return kind, rows
    if kind == "Training due report":
        rows = [r for r in list_records(conn, "training_records")
                if r.get("status") != "Completed"]
        return kind, rows
    if kind == "Batch status report":
        return kind, list_records(conn, "batches")
    if kind == "SOP master list":
        rows = [r for r in list_records(conn, "documents")
                if r.get("doc_type") == "SOP"]
        return kind, rows
    raise ValueError(f"Unknown report: {kind}")

REPORT_KINDS = ["Management summary", "Deviation & CAPA summary",
                "QC sample summary", "Materials expiry report",
                "Training due report", "Batch status report", "SOP master list"]

def rows_markdown(title, rows):
    cols = list(rows[0].keys()) if rows else []
    return (f"# {title}\n**{SIMULATED_LABEL}**\n\n"
            + _table_md(rows, cols)
            + f"\nGenerated {datetime.now().isoformat(timespec='seconds')} "
              f"by PharmaQA AI. {SIMULATED_LABEL}.\n")

def markdown_to_print_html(md, title):
    """Simple printable HTML (browser Print -> PDF) with demo banner."""
    out = []
    in_table = False
    for line in md.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            tag = "th" if not in_table else "td"
            if not in_table:
                out.append("<table>"); in_table = True
            out.append("<tr>" + "".join(
                f"<{tag}>{html.escape(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>"); in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.strip():
            text = html.escape(line).replace("**", "")
            out.append(f"<p>{text}</p>")
    if in_table:
        out.append("</table>")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>{html.escape(title)}</title><style>
body{{font-family:Arial,sans-serif;color:#0a2540;margin:32px;font-size:13px}}
.banner{{background:#b02a2a;color:#fff;font-weight:700;text-align:center;
padding:10px;border-radius:6px;margin-bottom:16px}}
h1{{font-size:20px}} h2{{font-size:15px;color:#0b4f7c;margin-top:20px}}
table{{border-collapse:collapse;width:100%;margin:8px 0}}
th,td{{border:1px solid #b9c9d6;padding:5px 8px;text-align:left;font-size:12px}}
th{{background:#0a2540;color:#fff}}
@media print{{body{{margin:12px}}}}
</style></head><body><div class="banner">{SIMULATED_LABEL}</div>
{''.join(out)}
<div class="banner">{SIMULATED_LABEL}</div></body></html>"""

def _pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

def text_to_pdf_bytes(title, md):
    """Minimal multi-page text PDF. Header/footer stamp on every page."""
    raw_lines = []
    for line in md.splitlines():
        line = line.replace("**", "").replace("#", "").strip()
        while len(line) > 108:
            raw_lines.append(line[:108]); line = line[108:]
        raw_lines.append(line)
    per_page = 46
    pages = [raw_lines[i:i + per_page]
             for i in range(0, max(len(raw_lines), 1), per_page)]
    objects = []
    def add(obj):
        objects.append(obj if isinstance(obj, bytes) else obj.encode("latin-1", "replace"))
        return len(objects)
    font_id = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids = []
    for pno, page_lines in enumerate(pages, 1):
        content = ["BT /F1 13 Tf 40 800 Td (%s) Tj ET" % _pdf_escape(title[:80]),
                   "BT /F1 9 Tf 40 784 Td (%s) Tj ET" % _pdf_escape(SIMULATED_LABEL),
                   "BT /F1 9 Tf 40 770 Td (Page %d of %d) Tj ET" % (pno, len(pages))]
        y = 748
        for line in page_lines:
            content.append("BT /F1 8.5 Tf 40 %d Td (%s) Tj ET"
                           % (y, _pdf_escape(line)))
            y -= 13
        content.append("BT /F1 9 Tf 40 36 Td (%s) Tj ET"
                       % _pdf_escape(SIMULATED_LABEL))
        stream = "\n".join(content).encode("latin-1", "replace")
        cid = add(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
                  + stream + b"\nendstream")
        pid = add("<< /Type /Page /Parent {PAGES} /MediaBox [0 0 595 842] "
                  "/Contents %d 0 R /Resources << /Font << /F1 %d 0 R >> >> >>"
                  % (cid, font_id))
        page_ids.append(pid)
    pages_id = add("<< /Type /Pages /Kids [%s] /Count %d >>"
                   % (" ".join(f"{p} 0 R" for p in page_ids), len(page_ids)))
    # patch parent refs now that pages object id is known
    objects = [o.replace(b"{PAGES}", f"{pages_id} 0 R".encode())
               if isinstance(o, bytes) else o for o in objects]
    catalog_id = add("<< /Type /Catalog /Pages %d 0 R >>" % pages_id)
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref}\n%%EOF").encode()
    return bytes(out)
