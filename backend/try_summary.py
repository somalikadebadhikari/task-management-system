"""Try the REAL local model on the director's summary. Run from the backend folder (Ollama must be running):
    python try_summary.py   (with the venv active, or use the venv python)"""
import os, sys, time
os.environ.setdefault("SCHEDULER_ENABLED", "false")
sys.path.insert(0, ".")
from app.database import SessionLocal
from app.models import User
from app.routers.insights import scope_ids
from app.services import summary_service as ss

db = SessionLocal()
who = sys.argv[1] if len(sys.argv) > 1 else "director@synthetic-college.com"
user = db.query(User).filter(User.email == who).first()
facts = ss.build_facts(db, user, scope_ids(db, user), 30)
print("FACTS (written by code):"); [print("  -", l) for l in facts["lines"]]
t = time.time()
row = ss.generate_summary(db, user, scope_ids(db, user), 30)
print(f"\nSOURCE: {row.source}   ({time.time() - t:.0f} s)   {row.check_note or ''}")
print("TEXT:", row.summary_text)
