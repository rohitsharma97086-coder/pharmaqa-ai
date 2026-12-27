def extract_text(file):
    try:
        from pypdf import PdfReader
    except ImportError:
        return "", "pypdf not installed: pip install -r requirements.txt"
    try:
        r=PdfReader(file); pages=[]
        for i,p in enumerate(r.pages):
            pages.append(f"\n--- Page {i+1} ---\n"+(p.extract_text() or ""))
        return "".join(pages), None
    except Exception as e:
        return "", str(e)
def summarize(text):
    words=text.split()
    return {"words":len(words),"chars":len(text),"preview":" ".join(words[:120])}
