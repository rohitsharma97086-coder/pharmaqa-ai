# PharmaQA AI – Intelligent Pharmaceutical Assistant
Python + Streamlit web app for B.Pharm students / pharma professionals. Local rule-based knowledge base (works offline, no API key needed); optional API hook via OPENAI_API_KEY env var.

## Features
Dashboard, AI Pharma Chatbot (local KB), QA & GMP assistant, QC assistant, SOP draft generator, Deviation/CAPA draft assistant, PDF analyzer (pypdf text extraction with page markers), Interview prep, References/verification notes.

## Run
```bash
cd pharmaqa-ai
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Open http://localhost:8501

## Structure
app.py, modules/knowledge.py, modules/generators.py, modules/interview.py, modules/pdf_analyzer.py, requirements.txt

## GitHub
```bash
git init && git add . && git commit -m "PharmaQA AI v1"
git branch -M main && git remote add origin <your-repo-url> && git push -u origin main
```

## Safety
Educational only. Generated SOP/CAPA are DRAFTS, not approved GMP documents. Qualified human/QA review required. Never use to authorize batch release. Verify references against current guidelines/monographs.
