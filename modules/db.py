"""SQLite operations database for PharmaQA AI (ERP + QMS prototype).
Demo/operations-support software only - NOT a validated GMP system, NOT for
batch release or regulatory records. No GMP compliance is claimed. Passwords
are PBKDF2-hashed; demo users must be changed before any real use.
Records are never silently deleted: close/obsolete/reject via status instead.
Note: on Streamlit Community Cloud the filesystem is ephemeral, so this
SQLite file resets on restart/redeploy; use a hosted database (e.g. Postgres)
for persistent multi-user production data."""
import hashlib, hmac, os, secrets, sqlite3
from datetime import date, datetime, timedelta

DB_PATH = os.environ.get("PHARMAQA_DB", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "pharmaqa.db"))

# Every register table carries created_at/created_by/updated_at for attribution.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT,
 role TEXT, display_name TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS documents(
 id INTEGER PRIMARY KEY, doc_no TEXT, title TEXT, doc_type TEXT, department TEXT,
 version TEXT, status TEXT, effective_date TEXT, review_date TEXT,
 prepared_by TEXT, approved_by TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS document_revisions(
 id INTEGER PRIMARY KEY, doc_no TEXT, version TEXT, change_summary TEXT,
 reason TEXT, changed_by TEXT, revision_date TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS deviations(
 id INTEGER PRIMARY KEY, dev_no TEXT, title TEXT, department TEXT, batch_no TEXT,
 classification TEXT, description TEXT, root_cause TEXT, capa TEXT,
 owner TEXT, due_date TEXT, status TEXT, closed_at TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS change_controls(
 id INTEGER PRIMARY KEY, change_no TEXT, title TEXT, department TEXT,
 current_state TEXT, proposed_change TEXT, justification TEXT,
 impact_assessment TEXT, owner TEXT, target_date TEXT, status TEXT,
 approved_by TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS audits(
 id INTEGER PRIMARY KEY, audit_no TEXT, audit_type TEXT, department TEXT,
 auditor TEXT, scheduled_date TEXT, findings TEXT, open_findings INTEGER,
 status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS training_records(
 id INTEGER PRIMARY KEY, employee TEXT, department TEXT, topic TEXT,
 trainer TEXT, training_date TEXT, due_date TEXT, assessment TEXT,
 status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS batches(
 id INTEGER PRIMARY KEY, batch_no TEXT, product TEXT, record_type TEXT,
 stage TEXT, line_clearance TEXT, cleared_by TEXT, status TEXT,
 mfg_date TEXT, exp_date TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS qc_samples(
 id INTEGER PRIMARY KEY, sample_no TEXT, product TEXT, batch_no TEXT, test_name TEXT,
 sample_type TEXT, specification TEXT, result TEXT, result_status TEXT,
 analyst TEXT, stability_point TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS stability_studies(
 id INTEGER PRIMARY KEY, study_no TEXT, product TEXT, batch_no TEXT,
 condition TEXT, start_date TEXT, next_pull_date TEXT, time_points TEXT,
 status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS instrument_usage(
 id INTEGER PRIMARY KEY, instrument_id TEXT, instrument_name TEXT, analyst TEXT,
 sample_no TEXT, purpose TEXT, usage_date TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS cleaning_records(
 id INTEGER PRIMARY KEY, equipment_id TEXT, equipment_name TEXT, product TEXT,
 cleaning_type TEXT, cleaned_by TEXT, verified_by TEXT, cleaning_date TEXT,
 status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS equipment(
 id INTEGER PRIMARY KEY, equipment_id TEXT, name TEXT, department TEXT,
 qualification_status TEXT, calibration_due TEXT, maintenance_due TEXT,
 status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS materials(
 id INTEGER PRIMARY KEY, material_code TEXT, name TEXT, lot_no TEXT,
 quantity REAL, unit TEXT, expiry_date TEXT, status TEXT, location TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS stock_movements(
 id INTEGER PRIMARY KEY, material_code TEXT, lot_no TEXT, movement_type TEXT,
 quantity REAL, unit TEXT, from_location TEXT, to_location TEXT,
 reference TEXT, movement_date TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS products(
 id INTEGER PRIMARY KEY, product_code TEXT, name TEXT, dosage_form TEXT,
 strength TEXT, pack_size TEXT, shelf_life TEXT, storage TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS material_master(
 id INTEGER PRIMARY KEY, material_code TEXT, name TEXT, category TEXT,
 specification TEXT, storage TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS formula_items(
 id INTEGER PRIMARY KEY, product_code TEXT, material_code TEXT,
 material_name TEXT, quantity_per_batch REAL, unit TEXT, stage TEXT,
 status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS batch_dispensing(
 id INTEGER PRIMARY KEY, batch_no TEXT, material_code TEXT, material_name TEXT,
 lot_no TEXT, required_qty REAL, dispensed_qty REAL, unit TEXT,
 dispensed_by TEXT, checked_by TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS batch_stages(
 id INTEGER PRIMARY KEY, batch_no TEXT, stage_no INTEGER, stage_name TEXT,
 instruction TEXT, start_time TEXT, end_time TEXT, operator TEXT,
 status TEXT, remarks TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS batch_ipc(
 id INTEGER PRIMARY KEY, batch_no TEXT, stage TEXT, parameter TEXT,
 specification TEXT, result TEXT, status TEXT, checked_by TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS batch_reconciliation(
 id INTEGER PRIMARY KEY, batch_no TEXT, item TEXT, theoretical_qty REAL,
 actual_qty REAL, unit TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS batch_reviews(
 id INTEGER PRIMARY KEY, batch_no TEXT, review_type TEXT, reviewer TEXT,
 review_date TEXT, comments TEXT, status TEXT,
 created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS training_acknowledgements(
 id INTEGER PRIMARY KEY, employee TEXT, sop_no TEXT, version TEXT,
 ack_date TEXT, status TEXT, created_at TEXT, created_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS audit_trail(
 id INTEGER PRIMARY KEY, ts TEXT, username TEXT, action TEXT,
 entity TEXT, entity_id TEXT, details TEXT);
"""
TABLES = ["documents", "document_revisions", "deviations", "change_controls",
          "audits", "training_records", "batches", "qc_samples",
          "stability_studies", "instrument_usage", "cleaning_records",
          "equipment", "materials", "stock_movements",
          "products", "material_master", "formula_items", "batch_dispensing",
          "batch_stages", "batch_ipc", "batch_reconciliation",
          "batch_reviews", "training_acknowledgements"]
# Demo accounts: username -> (password, role, display). CHANGE before real use.
DEMO_USERS = {
 "admin": ("admin123", "admin", "Admin (demo)"),
 "qa": ("qa123", "qa", "QA Officer (demo)"),
 "qc": ("qc123", "qc", "QC Analyst (demo)"),
 "production": ("prod123", "production", "Production Officer (demo)"),
 "warehouse": ("wh123", "warehouse", "Warehouse Officer (demo)"),
 "viewer": ("view123", "viewer", "Viewer (demo, read-only)"),
}
ROLES = ["admin", "qa", "qc", "production", "warehouse", "viewer"]
# Which roles may write to which register (viewer writes nowhere).
WRITE_ROLES = {
 "documents": {"admin", "qa"},
 "document_revisions": {"admin", "qa"},
 "deviations": {"admin", "qa", "qc", "production", "warehouse"},
 "change_controls": {"admin", "qa"},
 "audits": {"admin", "qa"},
 "training_records": {"admin", "qa"},
 "batches": {"admin", "qa", "production"},
 "qc_samples": {"admin", "qa", "qc"},
 "stability_studies": {"admin", "qa", "qc"},
 "instrument_usage": {"admin", "qa", "qc"},
 "cleaning_records": {"admin", "qa", "production"},
 "equipment": {"admin", "qa", "qc", "production"},
 "materials": {"admin", "qa", "production", "warehouse"},
 "stock_movements": {"admin", "qa", "warehouse"},
 "products": {"admin", "qa", "production"},
 "material_master": {"admin", "qa", "warehouse"},
 "formula_items": {"admin", "qa", "production"},
 "batch_dispensing": {"admin", "qa", "production", "warehouse"},
 "batch_stages": {"admin", "qa", "production"},
 "batch_ipc": {"admin", "qa", "qc", "production"},
 "batch_reconciliation": {"admin", "qa", "production"},
 "batch_reviews": {"admin", "qa"},
 "training_acknowledgements": {"admin", "qa"},
}
# Mandatory fields enforced on create (blank values are rejected).
REQUIRED = {
 "documents": ["doc_no", "title"],
 "document_revisions": ["doc_no", "version"],
 "deviations": ["dev_no", "title"],
 "change_controls": ["change_no", "title"],
 "audits": ["audit_no", "department"],
 "training_records": ["employee", "topic"],
 "batches": ["batch_no", "product"],
 "qc_samples": ["sample_no", "test_name"],
 "stability_studies": ["study_no", "product"],
 "instrument_usage": ["instrument_id", "analyst"],
 "cleaning_records": ["equipment_id", "cleaned_by"],
 "equipment": ["equipment_id", "name"],
 "materials": ["material_code", "name", "lot_no"],
 "stock_movements": ["material_code", "lot_no", "movement_type"],
 "products": ["product_code", "name"],
 "material_master": ["material_code", "name"],
 "formula_items": ["product_code", "material_code"],
 "batch_dispensing": ["batch_no", "material_code"],
 "batch_stages": ["batch_no", "stage_name"],
 "batch_ipc": ["batch_no", "parameter"],
 "batch_reconciliation": ["batch_no", "item"],
 "batch_reviews": ["batch_no", "review_type"],
 "training_acknowledgements": ["employee", "sop_no"],
}

def connect(path=None):
    p = path or DB_PATH
    if p != ":memory:":
        os.makedirs(os.path.dirname(p), exist_ok=True)
    conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000)
    return f"{salt}${dk.hex()}"

def verify_password(password, stored):
    try:
        salt, _ = stored.split("$", 1)
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)

def _migrate(conn):
    """Add attribution columns / new sample_type to databases created by
    earlier versions, preserving existing records."""
    for table in TABLES:
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for col in ("created_by", "updated_at"):
            if col not in cols:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT")
    bcols = {r[1] for r in conn.execute("PRAGMA table_info(batches)")}
    for col, typ in [("product_code","TEXT"),("batch_size","REAL"),
                     ("batch_unit","TEXT"),("simulated","INTEGER DEFAULT 0"),
                     ("review_status","TEXT")]:
        if col not in bcols:
            conn.execute(f"ALTER TABLE batches ADD COLUMN {col} {typ}")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(qc_samples)")}
    if "sample_type" not in cols:
        conn.execute("ALTER TABLE qc_samples ADD COLUMN sample_type TEXT")

def init_db(path=None, seed=True):
    conn = connect(path)
    conn.executescript(SCHEMA)
    _migrate(conn)
    if seed:
        # Add any missing demo users (e.g. warehouse/viewer on old databases).
        for u, (pw, role, name) in DEMO_USERS.items():
            conn.execute("INSERT OR IGNORE INTO users(username,password_hash,role,"
                         "display_name) VALUES(?,?,?,?)",
                         (u, hash_password(pw), role, name))
        _seed_demo(conn)
        _seed_production(conn)
    conn.commit()
    return conn

def _seed_demo(conn):
    """Insert demo rows only into empty registers, so existing records in a
    pre-existing database are preserved untouched."""
    today = date.today(); now = datetime.now().isoformat(timespec="seconds")
    iso = lambda d: d.isoformat()
    seed = {
     "documents": (
      "doc_no,title,doc_type,department,version,status,effective_date,"
      "review_date,prepared_by,approved_by,created_at,created_by,updated_at", [
       ("SOP-QA-001","Deviation Management","SOP","QA","2.0","Effective",
        iso(today-timedelta(180)), iso(today+timedelta(20)),"qa","qa",now,"qa",now),
       ("SOP-QC-001","HPLC Operation","SOP","QC","1.0","Under Review",
        "", iso(today+timedelta(10)),"qc","",now,"qc",now),
       ("SOP-PR-001","Line Clearance","SOP","Production","3.0","Effective",
        iso(today-timedelta(90)), iso(today-timedelta(5)),"production","qa",now,"qa",now)]),
     "document_revisions": (
      "doc_no,version,change_summary,reason,changed_by,revision_date,status,"
      "created_at,created_by,updated_at", [
       ("SOP-QA-001","2.0","Added CAPA effectiveness check","Audit observation",
        "qa",iso(today-timedelta(180)),"Effective",now,"qa",now),
       ("SOP-QC-001","1.0","New SOP drafted","New HPLC installed",
        "qc",iso(today-timedelta(7)),"Under Review",now,"qc",now)]),
     "deviations": (
      "dev_no,title,department,batch_no,classification,description,root_cause,"
      "capa,owner,due_date,status,created_at,closed_at,created_by,updated_at", [
       ("DEV-001","Temperature excursion in RM store","QA","","Major",
        "Store temperature above limit for 2 hours","AC failure",
        "Repair AC, add alarm","qa",iso(today+timedelta(7)),"Open",now,"","qa",now),
       ("DEV-002","Tablet weight variation","Production","B-1001","Minor",
        "Weight variation near limit","Feeder speed","Adjust feeder, IPQC check",
        "production",iso(today-timedelta(2)),"CAPA Pending",now,"","production",now)]),
     "change_controls": (
      "change_no,title,department,current_state,proposed_change,justification,"
      "impact_assessment,owner,target_date,status,approved_by,created_at,"
      "created_by,updated_at", [
       ("CC-001","New lactose supplier","QA","Single approved supplier",
        "Add second supplier","Supply security","Vendor audit + trial batches",
        "qa",iso(today+timedelta(30)),"Under Review","",now,"qa",now),
       ("CC-002","Compression speed increase","Production","40k tabs/hr",
        "50k tabs/hr","Capacity","Process validation required",
        "production",iso(today+timedelta(45)),"Draft","",now,"production",now)]),
     "audits": (
      "audit_no,audit_type,department,auditor,scheduled_date,findings,"
      "open_findings,status,created_at,created_by,updated_at", [
       ("AUD-001","Internal","Warehouse","qa",iso(today-timedelta(14)),
        "2 minor findings: labelling, FIFO",2,"CAPA Pending",now,"qa",now),
       ("AUD-002","Internal","QC","qa",iso(today+timedelta(21)),
        "",0,"Scheduled",now,"qa",now)]),
     "training_records": (
      "employee,department,topic,trainer,training_date,due_date,assessment,"
      "status,created_at,created_by,updated_at", [
       ("production","Production","SOP-PR-001 Line Clearance","qa",
        iso(today-timedelta(30)),iso(today+timedelta(335)),"Pass","Completed",now,"qa",now),
       ("qc","QC","Data Integrity / ALCOA+","qa","",iso(today+timedelta(10)),
        "","Scheduled",now,"qa",now),
       ("warehouse","Warehouse","GMP Warehouse Practices","qa","",
        iso(today-timedelta(3)),"","Overdue",now,"qa",now)]),
     "batches": (
      "batch_no,product,record_type,stage,line_clearance,cleared_by,status,"
      "mfg_date,exp_date,created_at,created_by,updated_at", [
       ("B-1001","Paracetamol 500mg Tablets","BMR","Compression","Done",
        "production","In Process",iso(today),iso(today+timedelta(730)),now,"production",now),
       ("B-1000","Paracetamol 500mg Tablets","BPR","Packing","Done",
        "qa","Completed",iso(today-timedelta(30)),iso(today+timedelta(700)),now,"qa",now)]),
     "qc_samples": (
      "sample_no,product,batch_no,test_name,sample_type,specification,result,"
      "result_status,analyst,stability_point,created_at,created_by,updated_at", [
       ("QC-001","Paracetamol 500mg","B-1001","Assay","Finished Product",
        "95.0-105.0%","99.2%","Pass","qc","Release",now,"qc",now),
       ("QC-002","Paracetamol 500mg","B-1000","Assay","Stability",
        "95.0-105.0%","94.1%","OOS","qc","3M Stability",now,"qc",now),
       ("QC-003","Paracetamol 500mg","B-1001","Dissolution","In-Process",
        "NLT 80% in 30 min","88%","Pass","qc","Release",now,"qc",now),
       ("QC-004","Paracetamol API","LOT-A1","Identification","Raw Material",
        "Complies","","Pending","qc","NA",now,"qc",now)]),
     "stability_studies": (
      "study_no,product,batch_no,condition,start_date,next_pull_date,"
      "time_points,status,created_at,created_by,updated_at", [
       ("STAB-001","Paracetamol 500mg","B-1000","40C/75%RH accelerated",
        iso(today-timedelta(90)),iso(today+timedelta(5)),
        "0,3,6 months","Active",now,"qc",now),
       ("STAB-002","Paracetamol 500mg","B-0990","25C/60%RH long term",
        iso(today-timedelta(365)),iso(today+timedelta(60)),
        "0,3,6,9,12,18,24 months","Active",now,"qc",now)]),
     "instrument_usage": (
      "instrument_id,instrument_name,analyst,sample_no,purpose,usage_date,"
      "status,created_at,created_by,updated_at", [
       ("EQ-HPLC-01","HPLC System","qc","QC-001","Assay",iso(today),
        "Completed",now,"qc",now),
       ("EQ-BAL-01","Analytical Balance","qc","QC-004","Weighing",iso(today),
        "Completed",now,"qc",now)]),
     "cleaning_records": (
      "equipment_id,equipment_name,product,cleaning_type,cleaned_by,"
      "verified_by,cleaning_date,status,created_at,created_by,updated_at", [
       ("EQ-COMP-01","Tablet Compression Machine","Paracetamol 500mg",
        "Type B (product changeover)","production","qa",iso(today),
        "Verified",now,"production",now),
       ("EQ-COMP-01","Tablet Compression Machine","Paracetamol 500mg",
        "Type A (batch to batch)","production","",iso(today),
        "Pending Verification",now,"production",now)]),
     "equipment": (
      "equipment_id,name,department,qualification_status,calibration_due,"
      "maintenance_due,status,created_at,created_by,updated_at", [
       ("EQ-HPLC-01","HPLC System","QC","Qualified",iso(today+timedelta(60)),
        iso(today+timedelta(30)),"In Use",now,"qc",now),
       ("EQ-BAL-01","Analytical Balance","QC","Qualified",iso(today-timedelta(3)),
        iso(today+timedelta(90)),"Calibration Overdue",now,"qc",now),
       ("EQ-COMP-01","Tablet Compression Machine","Production","Qualified",
        iso(today+timedelta(120)),iso(today+timedelta(15)),"In Use",now,"production",now)]),
     "materials": (
      "material_code,name,lot_no,quantity,unit,expiry_date,status,location,"
      "created_at,created_by,updated_at", [
       ("RM-001","Paracetamol API","LOT-A1",500,"kg",iso(today+timedelta(365)),
        "Approved","RM Store",now,"warehouse",now),
       ("RM-002","Lactose Monohydrate","LOT-B2",200,"kg",iso(today+timedelta(20)),
        "Quarantine","Quarantine Area",now,"warehouse",now),
       ("PM-001","PVC Film","LOT-C3",50,"kg",iso(today-timedelta(10)),
        "Rejected","Rejected Area",now,"warehouse",now)]),
     "stock_movements": (
      "material_code,lot_no,movement_type,quantity,unit,from_location,"
      "to_location,reference,movement_date,status,created_at,created_by,"
      "updated_at", [
       ("RM-001","LOT-A1","Receipt",500,"kg","Supplier","Quarantine Area",
        "GRN-001",iso(today-timedelta(20)),"Completed",now,"warehouse",now),
       ("RM-001","LOT-A1","Issue to Production",50,"kg","RM Store",
        "Dispensing","B-1001",iso(today),"Completed",now,"warehouse",now),
       ("RM-002","LOT-B2","Receipt",200,"kg","Supplier","Quarantine Area",
        "GRN-002",iso(today-timedelta(2)),"Completed",now,"warehouse",now)]),
    }
    for table, (cols, rows) in seed.items():
        if conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0:
            marks = ",".join("?" * len(cols.split(",")))
            conn.executemany(f"INSERT INTO {table}({cols}) VALUES({marks})", rows)

SIMULATED_LABEL = ("SIMULATED DEMONSTRATION RECORD - NOT A GMP RECORD - "
                   "NOT FOR BATCH RELEASE")

def _insert_if_missing(conn, table, key_col, key_val, cols, row):
    if not conn.execute(f"SELECT 1 FROM {table} WHERE {key_col}=?",
                        (key_val,)).fetchone():
        marks = ",".join("?" * len(cols.split(",")))
        conn.execute(f"INSERT INTO {table}({cols}) VALUES({marks})", row)
        return True
    return False

def _seed_production(conn):
    """Idempotent DEMO production data (oral liquids). Every demo batch is
    flagged simulated=1 and named DEMO-*; nothing here is a real record,
    and no batch is ever shown as released."""
    today = date.today(); now = datetime.now().isoformat(timespec="seconds")
    iso = lambda d: d.isoformat()
    products = [
      ("FG-PARA-OL","Paracetamol Oral Liquid (Demo)","Oral Liquid","120 mg/5 ml",
       "100 ml PET bottle","24 months","Store below 30C","Active"),
      ("FG-CET-OL","Cetirizine Oral Liquid (Demo)","Oral Liquid","5 mg/5 ml",
       "60 ml PET bottle","24 months","Store below 30C","Active"),
      ("FG-ANT-OL","Antacid Oral Liquid (Demo)","Oral Liquid",
       "Al(OH)3 250 mg + Mg(OH)2 250 mg/5 ml","200 ml PET bottle",
       "24 months","Store below 30C, do not freeze","Active"),
      ("FG-VITB-OL","Vitamin B Complex Oral Liquid (Demo)","Oral Liquid",
       "B1/B2/B6/B12","100 ml amber bottle","18 months",
       "Protect from light","Active"),
      ("FG-PARA-TAB","Paracetamol 500mg Tablets (Demo)","Tablet","500 mg",
       "10x10 blister","36 months","Store below 30C","Active")]
    for p in products:
        _insert_if_missing(conn, "products", "product_code", p[0],
          "product_code,name,dosage_form,strength,pack_size,shelf_life,storage,"
          "status,created_at,created_by,updated_at", p + (now, "qa", now))
    materials = [
      ("RM-PARA","Paracetamol API (Demo)","API","IP/BP monograph","Controlled room temp","Active"),
      ("RM-CET","Cetirizine Hydrochloride (Demo)","API","IP/BP monograph","Controlled room temp","Active"),
      ("RM-ALOH","Aluminium Hydroxide Gel (Demo)","API","IP monograph","Do not freeze","Active"),
      ("RM-MGOH","Magnesium Hydroxide (Demo)","API","IP monograph","Controlled room temp","Active"),
      ("RM-VITB","Vitamin B Premix (Demo)","API","In-house spec","Protect from light","Active"),
      ("EX-SORB","Sorbitol Solution 70% (Demo)","Excipient","IP monograph","Controlled room temp","Active"),
      ("EX-GLY","Glycerin (Demo)","Excipient","IP monograph","Controlled room temp","Active"),
      ("EX-PW","Purified Water (Demo)","Excipient","IP monograph","Use within 24 h","Active"),
      ("PM-BOT100","PET Bottle 100 ml (Demo)","Packaging","In-house spec","Clean area","Active"),
      ("PM-CAP","PP Cap 28 mm (Demo)","Packaging","In-house spec","Clean area","Active"),
      ("PM-LBL","Product Label (Demo)","Packaging","Approved artwork (demo)","Locked store","Active"),
      ("PM-CTN","Printed Carton (Demo)","Packaging","Approved artwork (demo)","Dry store","Active")]
    for m in materials:
        _insert_if_missing(conn, "material_master", "material_code", m[0],
          "material_code,name,category,specification,storage,status,"
          "created_at,created_by,updated_at", m + (now, "warehouse", now))
    formula = [
      ("FG-PARA-OL","RM-PARA","Paracetamol API",12.0,"kg","Compounding"),
      ("FG-PARA-OL","EX-SORB","Sorbitol Solution 70%",150.0,"kg","Compounding"),
      ("FG-PARA-OL","EX-GLY","Glycerin",50.0,"kg","Compounding"),
      ("FG-PARA-OL","EX-PW","Purified Water",500.0,"L","Compounding"),
      ("FG-PARA-OL","PM-BOT100","PET Bottle 100 ml",5000,"nos","Filling"),
      ("FG-PARA-OL","PM-CAP","PP Cap 28 mm",5000,"nos","Sealing"),
      ("FG-PARA-OL","PM-LBL","Product Label",5000,"nos","Labelling"),
      ("FG-CET-OL","RM-CET","Cetirizine Hydrochloride",0.5,"kg","Compounding"),
      ("FG-CET-OL","EX-SORB","Sorbitol Solution 70%",90.0,"kg","Compounding"),
      ("FG-CET-OL","EX-PW","Purified Water",300.0,"L","Compounding"),
      ("FG-ANT-OL","RM-ALOH","Aluminium Hydroxide Gel",100.0,"kg","Compounding"),
      ("FG-ANT-OL","RM-MGOH","Magnesium Hydroxide",25.0,"kg","Compounding"),
      ("FG-ANT-OL","EX-PW","Purified Water",500.0,"L","Compounding"),
      ("FG-VITB-OL","RM-VITB","Vitamin B Premix",2.0,"kg","Compounding"),
      ("FG-VITB-OL","EX-GLY","Glycerin",40.0,"kg","Compounding"),
      ("FG-VITB-OL","EX-PW","Purified Water",200.0,"L","Compounding")]
    for f in formula:
        exists = conn.execute(
            "SELECT 1 FROM formula_items WHERE product_code=? AND material_code=?",
            (f[0], f[1])).fetchone()
        if not exists:
            conn.execute("INSERT INTO formula_items(product_code,material_code,"
              "material_name,quantity_per_batch,unit,stage,status,created_at,"
              "created_by,updated_at) VALUES(?,?,?,?,?,?,'Active',?, 'qa',?)",
              f + (now, now))
    equipment = [
      ("EQ-VESSEL-01","Compounding Vessel 1000L (Demo)","Production","Qualified",40,20),
      ("EQ-HOMO-01","Homogenizer (Demo)","Production","Qualified",75,25),
      ("EQ-FILT-01","Filter Press (Demo)","Production","Qualified",90,10),
      ("EQ-FILL-01","Liquid Filling Machine (Demo)","Production","Qualified",55,12),
      ("EQ-CAP-01","Capping Machine (Demo)","Production","Qualified",80,30),
      ("EQ-LBL-01","Labelling Machine (Demo)","Production","Qualified",100,18)]
    for eid, name, dept, qual, cal, maint in equipment:
        _insert_if_missing(conn, "equipment", "equipment_id", eid,
          "equipment_id,name,department,qualification_status,calibration_due,"
          "maintenance_due,status,created_at,created_by,updated_at",
          (eid, name, dept, qual, iso(today+timedelta(cal)),
           iso(today+timedelta(maint)), "In Use", now, "production", now))
    # SOP master: 8+ sample SOPs (demo), idempotent by doc_no
    sops = [
      ("SOP-QA-002","CAPA Management (Demo)","QA","1.0","Effective",25),
      ("SOP-QA-003","Change Control (Demo)","QA","1.0","Effective",40),
      ("SOP-QC-002","Sampling of Materials (Demo)","QC","2.0","Effective",15),
      ("SOP-QC-003","OOS/OOT Handling (Demo)","QC","1.0","Under Review",12),
      ("SOP-PR-002","Oral Liquid Manufacturing (Demo)","Production","1.0","Effective",60),
      ("SOP-PR-003","Batch Record Review (Demo)","Production","1.0","Effective",45),
      ("SOP-WH-001","Material Dispensing (Demo)","Warehouse","2.0","Effective",30),
      ("SOP-EN-001","Calibration of Instruments (Demo)","Engineering","1.0","Effective",50)]
    for doc_no, title, dept, ver, status, review_in in sops:
        _insert_if_missing(conn, "documents", "doc_no", doc_no,
          "doc_no,title,doc_type,department,version,status,effective_date,"
          "review_date,prepared_by,approved_by,created_at,created_by,updated_at",
          (doc_no, title, "SOP", dept, ver, status,
           iso(today-timedelta(120)) if status == "Effective" else "",
           iso(today+timedelta(review_in)), "qa",
           "qa" if status == "Effective" else "", now, "qa", now))
    acks = [("production","SOP-PR-002","1.0","Acknowledged"),
            ("production","SOP-PR-001","3.0","Acknowledged"),
            ("warehouse","SOP-WH-001","2.0","Acknowledged"),
            ("qc","SOP-QC-002","2.0","Pending"),
            ("qc","SOP-QC-003","1.0","Pending")]
    for emp, sop, ver, status in acks:
        exists = conn.execute("SELECT 1 FROM training_acknowledgements"
                              " WHERE employee=? AND sop_no=?",
                              (emp, sop)).fetchone()
        if not exists:
            conn.execute("INSERT INTO training_acknowledgements(employee,sop_no,"
              "version,ack_date,status,created_at,created_by,updated_at)"
              " VALUES(?,?,?,?,?,?, 'qa',?)",
              (emp, sop, ver, iso(today-timedelta(5)) if status == "Acknowledged" else "",
               status, now, now))
    # DEMO oral-liquid batches with structured BMR/BPR child records
    demo_batches = [
      # batch_no, product, code, size L, stage, status, review_status
      ("DEMO-PARA-001","Paracetamol Oral Liquid 120mg/5ml (Demo)","FG-PARA-OL",
       500,"Filling","In Process","Pending"),
      ("DEMO-CET-001","Cetirizine Oral Liquid 5mg/5ml (Demo)","FG-CET-OL",
       300,"Packing","Completed","Reviewed (Demo)"),
      ("DEMO-ANT-001","Antacid Oral Liquid (Demo)","FG-ANT-OL",
       500,"Compounding","In Process","Pending"),
      ("DEMO-VITB-001","Vitamin B Complex Oral Liquid (Demo)","FG-VITB-OL",
       200,"Dispensing","Planned","Pending")]
    stage_names = ["Dispensing","Compounding / Mixing","Filtration",
                   "Bulk IPC / QC Sample","Filling","Sealing / Capping",
                   "Labelling","Packing"]
    for batch_no, product, code, size, stage, status, review in demo_batches:
        _insert_if_missing(conn, "batches", "batch_no", batch_no,
          "batch_no,product,record_type,stage,line_clearance,cleared_by,status,"
          "mfg_date,exp_date,created_at,created_by,updated_at,product_code,"
          "batch_size,batch_unit,simulated,review_status",
          (batch_no, product, "BMR", stage,
           "Done" if status != "Planned" else "Pending",
           "production" if status != "Planned" else "", status,
           iso(today), iso(today+timedelta(730)), now, "production", now,
           code, size, "L", 1, review))
        if conn.execute("SELECT 1 FROM batch_stages WHERE batch_no=?",
                        (batch_no,)).fetchone():
            continue  # child records already seeded
        done_upto = stage_names.index(stage) if stage in stage_names else 0
        if status == "Completed":
            done_upto = len(stage_names)
        for i, sname in enumerate(stage_names, 1):
            st = "Completed" if i <= done_upto else \
                 "In Progress" if i == done_upto + 1 and status == "In Process" \
                 else "Pending"
            conn.execute("INSERT INTO batch_stages(batch_no,stage_no,stage_name,"
              "instruction,start_time,end_time,operator,status,remarks,"
              "created_at,created_by,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,'production',?)",
              (batch_no, i, sname,
               f"Follow SOP-PR-002 step {i} (demo instruction)",
               iso(today) if st != "Pending" else "",
               iso(today) if st == "Completed" else "",
               "production" if st != "Pending" else "", st,
               "Simulated demo entry", now, now))
        for f in [x for x in formula if x[0] == code]:
            conn.execute("INSERT INTO batch_dispensing(batch_no,material_code,"
              "material_name,lot_no,required_qty,dispensed_qty,unit,"
              "dispensed_by,checked_by,status,created_at,created_by,updated_at)"
              " VALUES(?,?,?,?,?,?,?,?,?,?,?,'warehouse',?)",
              (batch_no, f[1], f[2], "DEMO-LOT-" + f[1].split("-")[-1],
               f[3], f[3] if status != "Planned" else 0, f[4],
               "warehouse" if status != "Planned" else "",
               "qa" if status != "Planned" else "",
               "Dispensed (Demo)" if status != "Planned" else "Pending",
               now, now))
        ipc = [("Compounding / Mixing","Appearance","Clear / uniform (demo)",
                "Complies (demo)","Pass"),
               ("Compounding / Mixing","pH","4.5 - 6.5 (demo spec)","5.4 (demo)","Pass"),
               ("Bulk IPC / QC Sample","Specific gravity","1.05 - 1.15 (demo)",
                "1.10 (demo)","Pass"),
               ("Filling","Fill volume","100 ml +/- 2% (demo)","100.5 ml (demo)","Pass")]
        for stg, param, spec, result, st in ipc:
            conn.execute("INSERT INTO batch_ipc(batch_no,stage,parameter,"
              "specification,result,status,checked_by,created_at,created_by,"
              "updated_at) VALUES(?,?,?,?,?,?, 'qc',?, 'qc',?)",
              (batch_no, stg, param, spec,
               result if status != "Planned" else "",
               st if status != "Planned" else "Pending", now, now))
        bottles = int(size * 10)  # 100 ml bottles, demo arithmetic
        recon = [("Bulk liquid", size, round(size * 0.992, 1), "L"),
                 ("Filled bottles", bottles, int(bottles * 0.985), "nos"),
                 ("Labels used", bottles, int(bottles * 0.99), "nos"),
                 ("Cartons used", bottles // 24, int(bottles // 24 * 0.99), "nos")]
        for item, theo, actual, unit in recon:
            conn.execute("INSERT INTO batch_reconciliation(batch_no,item,"
              "theoretical_qty,actual_qty,unit,status,created_at,created_by,"
              "updated_at) VALUES(?,?,?,?,?,?,?, 'production',?)",
              (batch_no, item, theo, actual if status == "Completed" else 0,
               unit, "Reconciled (Demo)" if status == "Completed" else "Pending",
               now, now))
        for rtype, reviewer, st in [
                ("Production Review", "production",
                 "Reviewed (Demo)" if status == "Completed" else "Pending"),
                ("QA Review", "qa",
                 "Reviewed (Demo)" if status == "Completed" else "Pending")]:
            conn.execute("INSERT INTO batch_reviews(batch_no,review_type,"
              "reviewer,review_date,comments,status,created_at,created_by,"
              "updated_at) VALUES(?,?,?,?,?,?,?, 'qa',?)",
              (batch_no, rtype, reviewer,
               iso(today) if st != "Pending" else "",
               "Simulated review - NOT a batch release decision"
               if st != "Pending" else "", st, now, now))

def batch_record(conn, batch_no):
    """Structured BMR/BPR for one batch: header + child sections."""
    row = conn.execute("SELECT * FROM batches WHERE batch_no=?",
                       (batch_no,)).fetchone()
    if not row:
        return None
    def rows(table, order="id"):
        return [dict(r) for r in conn.execute(
            f"SELECT * FROM {table} WHERE batch_no=? ORDER BY {order}",
            (batch_no,))]
    recon = rows("batch_reconciliation")
    for r in recon:
        theo, actual = r.get("theoretical_qty") or 0, r.get("actual_qty") or 0
        r["yield_percent"] = round(actual / theo * 100, 2) if theo else None
    return {"batch": dict(row), "dispensing": rows("batch_dispensing"),
            "stages": rows("batch_stages", "stage_no"),
            "ipc": rows("batch_ipc"), "reconciliation": recon,
            "reviews": rows("batch_reviews")}

def authenticate(conn, username, password):
    row = conn.execute("SELECT * FROM users WHERE username=? AND active=1",
                       (username.strip().lower(),)).fetchone()
    if row and verify_password(password, row["password_hash"]):
        audit(conn, username, "LOGIN", "users", row["id"], "Successful login")
        return {"username": row["username"], "role": row["role"],
                "display_name": row["display_name"]}
    return None

def can_write(role, table):
    return role in WRITE_ROLES.get(table, set())

def audit(conn, username, action, entity, entity_id, details=""):
    conn.execute("INSERT INTO audit_trail(ts,username,action,entity,entity_id,details)"
                 " VALUES(?,?,?,?,?,?)",
                 (datetime.now().isoformat(timespec="seconds"), username,
                  action, entity, str(entity_id), details))
    conn.commit()

def _now():
    return datetime.now().isoformat(timespec="seconds")

def add_record(conn, table, data, username, role):
    if table not in TABLES:
        raise ValueError("Unknown table")
    if not can_write(role, table):
        raise PermissionError(f"Role '{role}' cannot add to {table}")
    data = dict(data)
    for field in REQUIRED.get(table, []):
        if not str(data.get(field, "")).strip():
            raise ValueError(f"'{field}' is mandatory")
    data.setdefault("created_at", _now())
    data["created_by"] = username
    data["updated_at"] = _now()
    cols = [c for c in data if c != "id"]
    cur = conn.execute(
        f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?'*len(cols))})",
        [data[c] for c in cols])
    conn.commit()
    audit(conn, username, "CREATE", table, cur.lastrowid, str(data)[:300])
    return cur.lastrowid

def update_record(conn, table, record_id, data, username, role):
    if table not in TABLES:
        raise ValueError("Unknown table")
    if not can_write(role, table):
        raise PermissionError(f"Role '{role}' cannot update {table}")
    if not conn.execute(f"SELECT 1 FROM {table} WHERE id=?",
                        (record_id,)).fetchone():
        raise ValueError(f"No record #{record_id} in {table}")
    data = dict(data); data["updated_at"] = _now()
    cols = [c for c in data if c not in ("id", "created_at", "created_by")]
    conn.execute(f"UPDATE {table} SET {','.join(c+'=?' for c in cols)} WHERE id=?",
                 [data[c] for c in cols] + [record_id])
    conn.commit()
    audit(conn, username, "UPDATE", table, record_id, str(data)[:300])

def list_records(conn, table, search="", status_col=None, status_val=""):
    if table not in TABLES + ["audit_trail"]:
        raise ValueError("Unknown table")
    rows = [dict(r) for r in conn.execute(f"SELECT * FROM {table} ORDER BY id DESC")]
    if status_col and status_val:
        rows = [r for r in rows if str(r.get(status_col, "")) == status_val]
    if search:
        s = search.lower()
        rows = [r for r in rows if s in " ".join(str(v) for v in r.values()).lower()]
    return rows

def status_distribution(conn, table, status_col="status"):
    """{status: count} from actual records (for dashboard charts)."""
    if table not in TABLES:
        raise ValueError("Unknown table")
    return {str(r[0] or "(blank)"): r[1] for r in conn.execute(
        f"SELECT {status_col}, COUNT(*) FROM {table} GROUP BY {status_col}")}

def recent_activity(conn, limit=8):
    return [dict(r) for r in conn.execute(
        "SELECT ts, username, action, entity, entity_id FROM audit_trail"
        " ORDER BY id DESC LIMIT ?", (limit,))]

def upcoming_due(conn, limit=10):
    """Next due dates across registers, overdue first. Real records only."""
    today = date.today()
    sources = [
      ("Deviation CAPA", "SELECT dev_no, title, due_date FROM deviations"
       " WHERE status!='Closed' AND due_date!=''"),
      ("SOP review", "SELECT doc_no, title, review_date FROM documents"
       " WHERE status='Effective' AND review_date!=''"),
      ("Change control", "SELECT change_no, title, target_date FROM change_controls"
       " WHERE status NOT IN ('Closed','Implemented') AND target_date!=''"),
      ("Training", "SELECT employee, topic, due_date FROM training_records"
       " WHERE status!='Completed' AND due_date!=''"),
      ("Calibration", "SELECT equipment_id, name, calibration_due FROM equipment"
       " WHERE status!='Retired' AND calibration_due!=''"),
      ("Maintenance", "SELECT equipment_id, name, maintenance_due FROM equipment"
       " WHERE status!='Retired' AND maintenance_due!=''"),
      ("Material expiry", "SELECT lot_no, name, expiry_date FROM materials"
       " WHERE status!='Rejected' AND expiry_date!=''"),
      ("Stability pull", "SELECT study_no, product, next_pull_date"
       " FROM stability_studies WHERE status='Active' AND next_pull_date!=''"),
      ("Audit", "SELECT audit_no, department, scheduled_date FROM audits"
       " WHERE status='Scheduled' AND scheduled_date!=''"),
    ]
    items = []
    for kind, sql in sources:
        for ref, title, due in conn.execute(sql):
            try:
                days = (date.fromisoformat(str(due)[:10]) - today).days
            except ValueError:
                continue
            items.append({"type": kind, "reference": ref, "item": title,
                          "due_date": str(due)[:10], "days_left": days,
                          "state": "Overdue" if days < 0 else
                                   "Due ≤7d" if days <= 7 else "Upcoming"})
    items.sort(key=lambda x: x["days_left"])
    return items[:limit]

def department_summary(conn):
    """Per-department record counts from documents/deviations/equipment."""
    depts = {}
    for table in ("documents", "deviations", "equipment", "audits"):
        for dept, n in conn.execute(
                f"SELECT department, COUNT(*) FROM {table} GROUP BY department"):
            depts.setdefault(dept or "(blank)", {})[table] = n
    return [{"department": d, **{t: v.get(t, 0) for t in
             ("documents", "deviations", "equipment", "audits")}}
            for d, v in sorted(depts.items())]

def dashboard_counts(conn):
    today = date.today().isoformat()
    soon = (date.today() + timedelta(days=30)).isoformat()
    q = lambda sql, p=(): conn.execute(sql, p).fetchone()[0]
    return {
     "documents_total": q("SELECT COUNT(*) FROM documents"),
     "documents_effective": q("SELECT COUNT(*) FROM documents WHERE status='Effective'"),
     "documents_review_due": q("SELECT COUNT(*) FROM documents WHERE status='Effective' AND review_date!='' AND review_date<=?", (soon,)),
     "deviations_open": q("SELECT COUNT(*) FROM deviations WHERE status!='Closed'"),
     "deviations_overdue": q("SELECT COUNT(*) FROM deviations WHERE status!='Closed' AND due_date<?", (today,)),
     "capa_pending": q("SELECT COUNT(*) FROM deviations WHERE status='CAPA Pending'"),
     "change_controls_open": q("SELECT COUNT(*) FROM change_controls WHERE status NOT IN ('Closed','Implemented')"),
     "audits_open_findings": q("SELECT COALESCE(SUM(open_findings),0) FROM audits WHERE status!='Closed'"),
     "training_due": q("SELECT COUNT(*) FROM training_records WHERE status!='Completed' AND due_date!='' AND due_date<=?", (soon,)),
     "pending_approvals": q("SELECT (SELECT COUNT(*) FROM documents WHERE status='Under Review') + (SELECT COUNT(*) FROM change_controls WHERE status='Under Review')"),
     "batches_total": q("SELECT COUNT(*) FROM batches"),
     "batches_in_process": q("SELECT COUNT(*) FROM batches WHERE status='In Process'"),
     "qc_samples_total": q("SELECT COUNT(*) FROM qc_samples"),
     "qc_pending": q("SELECT COUNT(*) FROM qc_samples WHERE result_status='Pending'"),
     "qc_oos": q("SELECT COUNT(*) FROM qc_samples WHERE result_status='OOS'"),
     "qc_oot": q("SELECT COUNT(*) FROM qc_samples WHERE result_status='OOT'"),
     "stability_active": q("SELECT COUNT(*) FROM stability_studies WHERE status='Active'"),
     "equipment_total": q("SELECT COUNT(*) FROM equipment"),
     "equipment_calibration_overdue": q("SELECT COUNT(*) FROM equipment WHERE calibration_due<?", (today,)),
     "equipment_maintenance_due": q("SELECT COUNT(*) FROM equipment WHERE maintenance_due!='' AND maintenance_due<=?", (soon,)),
     "materials_total": q("SELECT COUNT(*) FROM materials"),
     "materials_quarantine": q("SELECT COUNT(*) FROM materials WHERE status='Quarantine'"),
     "materials_expiring_30d": q("SELECT COUNT(*) FROM materials WHERE expiry_date BETWEEN ? AND ?", (today, soon)),
     "materials_expired": q("SELECT COUNT(*) FROM materials WHERE expiry_date<?", (today,)),
     "products_total": q("SELECT COUNT(*) FROM products"),
     "demo_batches": q("SELECT COUNT(*) FROM batches WHERE simulated=1"),
     "batch_reviews_pending": q("SELECT COUNT(*) FROM batch_reviews WHERE status='Pending'"),
     "training_ack_pending": q("SELECT COUNT(*) FROM training_acknowledgements WHERE status='Pending'"),
     "audit_entries": q("SELECT COUNT(*) FROM audit_trail"),
    }
