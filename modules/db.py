"""SQLite operations database for PharmaQA AI.
Demo/operations-support software only - NOT a validated GMP system, NOT for
batch release or regulatory records. Passwords are PBKDF2-hashed; demo users
must be changed before any real use."""
import hashlib, hmac, os, secrets, sqlite3
from datetime import date, datetime, timedelta

DB_PATH = os.environ.get("PHARMAQA_DB", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "pharmaqa.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT,
 role TEXT, display_name TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS documents(
 id INTEGER PRIMARY KEY, doc_no TEXT, title TEXT, doc_type TEXT, department TEXT,
 version TEXT, status TEXT, effective_date TEXT, review_date TEXT,
 prepared_by TEXT, approved_by TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS deviations(
 id INTEGER PRIMARY KEY, dev_no TEXT, title TEXT, department TEXT, batch_no TEXT,
 classification TEXT, description TEXT, root_cause TEXT, capa TEXT,
 owner TEXT, due_date TEXT, status TEXT, created_at TEXT, closed_at TEXT);
CREATE TABLE IF NOT EXISTS batches(
 id INTEGER PRIMARY KEY, batch_no TEXT, product TEXT, record_type TEXT,
 stage TEXT, line_clearance TEXT, cleared_by TEXT, status TEXT,
 mfg_date TEXT, exp_date TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS qc_samples(
 id INTEGER PRIMARY KEY, sample_no TEXT, product TEXT, batch_no TEXT, test_name TEXT,
 specification TEXT, result TEXT, result_status TEXT, analyst TEXT,
 stability_point TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS equipment(
 id INTEGER PRIMARY KEY, equipment_id TEXT, name TEXT, department TEXT,
 qualification_status TEXT, calibration_due TEXT, maintenance_due TEXT,
 status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS materials(
 id INTEGER PRIMARY KEY, material_code TEXT, name TEXT, lot_no TEXT,
 quantity REAL, unit TEXT, expiry_date TEXT, status TEXT, location TEXT,
 created_at TEXT);
CREATE TABLE IF NOT EXISTS audit_trail(
 id INTEGER PRIMARY KEY, ts TEXT, username TEXT, action TEXT,
 entity TEXT, entity_id TEXT, details TEXT);
"""
TABLES = ["documents","deviations","batches","qc_samples","equipment","materials"]
# Demo accounts: username -> (password, role, display). CHANGE before real use.
DEMO_USERS = {
 "admin": ("admin123", "admin", "Admin (demo)"),
 "qa": ("qa123", "qa", "QA Officer (demo)"),
 "qc": ("qc123", "qc", "QC Analyst (demo)"),
 "production": ("prod123", "production", "Production Officer (demo)"),
}
# Which roles may write to which register (admin may write everywhere).
WRITE_ROLES = {
 "documents": {"admin","qa"},
 "deviations": {"admin","qa","qc","production"},
 "batches": {"admin","qa","production"},
 "qc_samples": {"admin","qa","qc"},
 "equipment": {"admin","qa","qc","production"},
 "materials": {"admin","qa","production"},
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
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)

def init_db(path=None, seed=True):
    conn = connect(path)
    conn.executescript(SCHEMA)
    if seed and conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        for u, (pw, role, name) in DEMO_USERS.items():
            conn.execute("INSERT INTO users(username,password_hash,role,display_name)"
                         " VALUES(?,?,?,?)", (u, hash_password(pw), role, name))
        _seed_demo(conn)
    conn.commit()
    return conn

def _seed_demo(conn):
    today = date.today(); now = datetime.now().isoformat(timespec="seconds")
    iso = lambda d: d.isoformat()
    conn.executemany(
      "INSERT INTO documents(doc_no,title,doc_type,department,version,status,"
      "effective_date,review_date,prepared_by,approved_by,created_at)"
      " VALUES(?,?,?,?,?,?,?,?,?,?,?)", [
       ("SOP-QA-001","Deviation Management","SOP","QA","2.0","Effective",
        iso(today-timedelta(180)), iso(today+timedelta(20)),"qa","qa",now),
       ("SOP-QC-001","HPLC Operation","SOP","QC","1.0","Under Review",
        "", iso(today+timedelta(10)),"qc","",now),
       ("SOP-PR-001","Line Clearance","SOP","Production","3.0","Effective",
        iso(today-timedelta(90)), iso(today-timedelta(5)),"production","qa",now)])
    conn.executemany(
      "INSERT INTO deviations(dev_no,title,department,batch_no,classification,"
      "description,root_cause,capa,owner,due_date,status,created_at,closed_at)"
      " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", [
       ("DEV-001","Temperature excursion in RM store","QA","","Major",
        "Store temperature above limit for 2 hours","AC failure",
        "Repair AC, add alarm","qa",iso(today+timedelta(7)),"Open",now,""),
       ("DEV-002","Tablet weight variation","Production","B-1001","Minor",
        "Weight variation near limit","Feeder speed","Adjust feeder, IPQC check",
        "production",iso(today-timedelta(2)),"CAPA Pending",now,"")])
    conn.executemany(
      "INSERT INTO batches(batch_no,product,record_type,stage,line_clearance,"
      "cleared_by,status,mfg_date,exp_date,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)", [
       ("B-1001","Paracetamol 500mg Tablets","BMR","Compression","Done",
        "production","In Process",iso(today),iso(today+timedelta(730)),now),
       ("B-1000","Paracetamol 500mg Tablets","BPR","Packing","Done",
        "qa","Completed",iso(today-timedelta(30)),iso(today+timedelta(700)),now)])
    conn.executemany(
      "INSERT INTO qc_samples(sample_no,product,batch_no,test_name,specification,"
      "result,result_status,analyst,stability_point,created_at)"
      " VALUES(?,?,?,?,?,?,?,?,?,?)", [
       ("QC-001","Paracetamol 500mg","B-1001","Assay","95.0-105.0%","99.2%","Pass","qc","Release",now),
       ("QC-002","Paracetamol 500mg","B-1000","Assay","95.0-105.0%","94.1%","OOS","qc","3M Stability",now),
       ("QC-003","Paracetamol 500mg","B-1001","Dissolution","NLT 80% in 30 min","88%","Pass","qc","Release",now)])
    conn.executemany(
      "INSERT INTO equipment(equipment_id,name,department,qualification_status,"
      "calibration_due,maintenance_due,status,created_at) VALUES(?,?,?,?,?,?,?,?)", [
       ("EQ-HPLC-01","HPLC System","QC","Qualified",iso(today+timedelta(60)),
        iso(today+timedelta(30)),"In Use",now),
       ("EQ-BAL-01","Analytical Balance","QC","Qualified",iso(today-timedelta(3)),
        iso(today+timedelta(90)),"Calibration Overdue",now),
       ("EQ-COMP-01","Tablet Compression Machine","Production","Qualified",
        iso(today+timedelta(120)),iso(today+timedelta(15)),"In Use",now)])
    conn.executemany(
      "INSERT INTO materials(material_code,name,lot_no,quantity,unit,expiry_date,"
      "status,location,created_at) VALUES(?,?,?,?,?,?,?,?,?)", [
       ("RM-001","Paracetamol API","LOT-A1",500,"kg",iso(today+timedelta(365)),"Approved","RM Store",now),
       ("RM-002","Lactose Monohydrate","LOT-B2",200,"kg",iso(today+timedelta(20)),"Quarantine","Quarantine Area",now),
       ("PM-001","PVC Film","LOT-C3",50,"kg",iso(today-timedelta(10)),"Rejected","Rejected Area",now)])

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

def add_record(conn, table, data, username, role):
    if table not in TABLES:
        raise ValueError("Unknown table")
    if not can_write(role, table):
        raise PermissionError(f"Role '{role}' cannot add to {table}")
    data = dict(data)
    data.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))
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
    cols = [c for c in data if c != "id"]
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

def dashboard_counts(conn):
    today = date.today().isoformat()
    soon = (date.today() + timedelta(days=30)).isoformat()
    q = lambda sql, p=(): conn.execute(sql, p).fetchone()[0]
    return {
     "documents_total": q("SELECT COUNT(*) FROM documents"),
     "documents_effective": q("SELECT COUNT(*) FROM documents WHERE status='Effective'"),
     "documents_review_due": q("SELECT COUNT(*) FROM documents WHERE review_date!='' AND review_date<=?", (soon,)),
     "deviations_open": q("SELECT COUNT(*) FROM deviations WHERE status!='Closed'"),
     "deviations_overdue": q("SELECT COUNT(*) FROM deviations WHERE status!='Closed' AND due_date<?", (today,)),
     "batches_in_process": q("SELECT COUNT(*) FROM batches WHERE status='In Process'"),
     "qc_oos": q("SELECT COUNT(*) FROM qc_samples WHERE result_status='OOS'"),
     "qc_oot": q("SELECT COUNT(*) FROM qc_samples WHERE result_status='OOT'"),
     "equipment_calibration_overdue": q("SELECT COUNT(*) FROM equipment WHERE calibration_due<?", (today,)),
     "materials_quarantine": q("SELECT COUNT(*) FROM materials WHERE status='Quarantine'"),
     "materials_expiring_30d": q("SELECT COUNT(*) FROM materials WHERE expiry_date BETWEEN ? AND ?", (today, soon)),
     "materials_expired": q("SELECT COUNT(*) FROM materials WHERE expiry_date<?", (today,)),
     "audit_entries": q("SELECT COUNT(*) FROM audit_trail"),
    }
