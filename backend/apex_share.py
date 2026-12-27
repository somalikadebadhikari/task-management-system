"""Table II: share of unresolved escalations held by each role.  Run from the backend folder:  python apex_share.py"""
import sys
sys.path.insert(0, ".")
from sqlalchemy import text
from app.database import SessionLocal

db = SessionLocal()
rows = db.execute(text("""
    select u.role, count(*) as n
    from escalations e join users u on u.id = e.escalated_to
    where e.resolved_at is null
    group by u.role order by n desc
""")).all()
total = sum(r.n for r in rows)
print("unresolved escalations:", total)
for r in rows:
    print(f"  {r.role:<12} {r.n:>5}  {100*r.n/total:5.1f}%")
