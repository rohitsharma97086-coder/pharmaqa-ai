"""PDF text extraction and simple research-paper structuring.
Extraction only - no invented findings; sections quote the paper's own text."""
import re
def extract_text(file):
    try:
        from pypdf import PdfReader
    except ImportError:
        return "", "pypdf not installed: pip install -r requirements.txt"
    try:
        r = PdfReader(file); pages = []
        for i, p in enumerate(r.pages):
            pages.append(f"\n--- Page {i+1} ---\n" + (p.extract_text() or ""))
        return "".join(pages), None
    except Exception as e:
        return "", str(e)

def summarize(text):
    words = text.split()
    return {"words": len(words), "chars": len(text),
            "pages": text.count("--- Page"),
            "preview": " ".join(words[:120])}

SECTION_KEYS = {
 "Objective": ["objective", "aim", "purpose", "background"],
 "Methodology": ["method", "materials and methods", "experimental", "procedure"],
 "Findings": ["result", "finding", "observation"],
 "Conclusion": ["conclusion", "conclude"],
 "Limitations": ["limitation", "future scope", "further study"],
}
def extract_sections(text):
    """Find sentences containing section keywords, with page markers."""
    out = {}
    pages = re.split(r"--- Page (\d+) ---", text)
    chunks = [(pages[i], pages[i+1]) for i in range(1, len(pages) - 1, 2)] or [("?", text)]
    for name, keys in SECTION_KEYS.items():
        hits = []
        for page_no, body in chunks:
            for sent in re.split(r"(?<=[.!?])\s+", body.replace("\n", " ")):
                low = sent.lower()
                if any(k in low for k in keys) and 30 < len(sent) < 400:
                    hits.append(f"[p.{page_no}] {sent.strip()}")
                if len(hits) >= 3:
                    break
            if len(hits) >= 3:
                break
        out[name] = hits or ["Not found by keyword search - read the paper; do not assume."]
    return out

def compare(texts):
    rows = []
    for i, t in enumerate(texts, 1):
        s = summarize(t); sec = extract_sections(t)
        rows.append({"Paper": i, "Words": s["words"], "Pages": s["pages"],
                     "Objective found": "Yes" if not sec["Objective"][0].startswith("Not found") else "No",
                     "Conclusion found": "Yes" if not sec["Conclusion"][0].startswith("Not found") else "No"})
    return rows

def search_pdf(text, query):
    """Keyword retrieval (simple RAG-style grounding): returns matching
    sentences with page numbers so answers can cite the source."""
    q = (query or "").lower(); hits = []
    pages = re.split(r"--- Page (\d+) ---", text)
    chunks = [(pages[i], pages[i+1]) for i in range(1, len(pages) - 1, 2)] or [("?", text)]
    for page_no, body in chunks:
        for sent in re.split(r"(?<=[.!?])\s+", body.replace("\n", " ")):
            if q and q in sent.lower() and len(sent) < 500:
                hits.append(f"[p.{page_no}] {sent.strip()}")
    return hits[:10]
