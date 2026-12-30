import sqlite3, json, uuid
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "amendmenttrace.db"

def connect(db_path=None):
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db(db_path=None):
    with connect(db_path) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS documents(
          id TEXT PRIMARY KEY, filename TEXT NOT NULL, category TEXT NOT NULL,
          content_type TEXT, sha256 TEXT NOT NULL, uploaded_at TEXT NOT NULL,
          metadata_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS pages(
          id INTEGER PRIMARY KEY AUTOINCREMENT, document_id TEXT NOT NULL,
          page_number INTEGER NOT NULL, text TEXT NOT NULL, extraction_method TEXT NOT NULL,
          FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE,
          UNIQUE(document_id,page_number)
        );
        CREATE TABLE IF NOT EXISTS clause_versions(
          id TEXT PRIMARY KEY, clause_key TEXT NOT NULL, document_id TEXT NOT NULL,
          version_label TEXT NOT NULL, effective_from TEXT NOT NULL, effective_to TEXT,
          precedence_rank INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'candidate',
          section TEXT, page_number INTEGER, text TEXT NOT NULL,
          FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS covenant_results(
          id TEXT PRIMARY KEY, covenant_id TEXT NOT NULL, reporting_date TEXT NOT NULL,
          metric TEXT NOT NULL, actual TEXT, threshold TEXT NOT NULL, operator TEXT NOT NULL,
          status TEXT NOT NULL, formula TEXT NOT NULL, inputs_json TEXT NOT NULL,
          evidence_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS waivers(
          id TEXT PRIMARY KEY, title TEXT NOT NULL, document_id TEXT,
          effective_from TEXT, expires_on TEXT, status TEXT NOT NULL,
          details TEXT NOT NULL, evidence_json TEXT NOT NULL DEFAULT '[]',
          FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE SET NULL
        );
        """)
    return str(Path(db_path or DB_PATH))

def add_document(filename, category, content_type, sha256, pages, metadata=None, db_path=None):
    doc_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as con:
        con.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?)",
                    (doc_id, filename, category, content_type, sha256, now, json.dumps(metadata or {})))
        for page in pages:
            con.execute("INSERT INTO pages(document_id,page_number,text,extraction_method) VALUES(?,?,?,?)",
                        (doc_id, int(page.get("page", page.get("index", 0)+1)), page.get("text", ""),
                         page.get("method", "native")))
    return doc_id

def list_documents(db_path=None):
    init_db(db_path)
    with connect(db_path) as con:
        rows=con.execute("""SELECT d.*, COUNT(p.id) page_count,
          SUM(LENGTH(p.text)) character_count FROM documents d
          LEFT JOIN pages p ON p.document_id=d.id GROUP BY d.id ORDER BY uploaded_at DESC""").fetchall()
        return [dict(r) for r in rows]

def get_document(doc_id, db_path=None):
    init_db(db_path)
    with connect(db_path) as con:
        doc=con.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        if not doc: return None
        pages=con.execute("SELECT page_number,text,extraction_method FROM pages WHERE document_id=? ORDER BY page_number",(doc_id,)).fetchall()
        out=dict(doc); out["metadata_json"]=json.loads(out["metadata_json"]); out["pages"]=[dict(p) for p in pages]
        return out

def delete_document(doc_id, db_path=None):
    with connect(db_path) as con:
        cur=con.execute("DELETE FROM documents WHERE id=?", (doc_id,))
        return cur.rowcount > 0

def search_evidence(query, limit=20, db_path=None):
    terms=[x.lower() for x in query.split() if len(x)>2]
    if not terms: return []
    init_db(db_path)
    with connect(db_path) as con:
        rows=con.execute("""SELECT p.document_id,d.filename,p.page_number,p.text
          FROM pages p JOIN documents d ON d.id=p.document_id""").fetchall()
    scored=[]
    for r in rows:
        text=r["text"]; low=text.lower()
        score=sum(low.count(t) for t in terms)
        if score:
            scored.append({"document_id":r["document_id"],"filename":r["filename"],
                "page":r["page_number"],"score":score,"text":text[:12000]})
    return sorted(scored,key=lambda x:x["score"],reverse=True)[:limit]
