"""Optional AI API integration (OpenAI-compatible chat endpoint).
No key configured -> returns None and the app uses the local knowledge base.
Keys come only from environment / Streamlit secrets, never from code."""
import json, os, urllib.request

def get_config(secrets=None):
    key = os.environ.get("OPENAI_API_KEY") or os.environ.get("PHARMAQA_API_KEY")
    base = os.environ.get("PHARMAQA_API_BASE", "https://api.openai.com/v1")
    model = os.environ.get("PHARMAQA_MODEL", "gpt-4o-mini")
    if secrets is not None:
        try:
            key = key or secrets.get("OPENAI_API_KEY")
            base = secrets.get("PHARMAQA_API_BASE", base)
            model = secrets.get("PHARMAQA_MODEL", model)
        except Exception:
            pass
    return key, base, model

SYSTEM = ("You are PharmaQA AI, a pharmaceutical QA/QC assistant. Answer with: "
          "Definition, Technical Explanation, Pharmaceutical Example, Practical "
          "Application, Reference/Verification, Interview Points. Never fabricate "
          "citations, clauses or test results. Generated documents are drafts for "
          "human review; never approve batches or GMP documents. If evidence is "
          "missing, say so.")

def ask_ai(question, context="", secrets=None, timeout=30):
    key, base, model = get_config(secrets)
    if not key:
        return None, "No API key configured (optional). Local knowledge base is active."
    payload = {"model": model, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": (f"Source context (cite pages if used):\n{context}\n\n"
                                     f"Question: {question}") if context else question}]}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"], None
    except Exception as e:
        return None, f"AI API error: {e}. Local knowledge base still works."
