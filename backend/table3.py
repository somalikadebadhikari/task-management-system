"""Table III of the paper: open, overdue and completed tasks by department, for one moment in time.
Also prints the figures quoted in the paragraph above Table III. Read-only; synthetic accounts only.

Run from the backend folder (same options as table2.py, so both tables can come from one snapshot):
    python table3.py
    python table3.py --at-generated 567
    python table3.py --at "2026-11-20 12:00"
"""
import argparse
import sys
from datetime import datetime

sys.path.insert(0, ".")
from sqlalchemy import text
from app.database import SessionLocal, engine

SYN = "au.email LIKE '%@synthetic-college.com'"
DEPT = "COALESCE(d.name, 'Leadership')"          # the Director and Principal have no department
TASKS = f"""FROM tasks t JOIN users au ON au.id = t.assignee_id
            LEFT JOIN departments d ON d.id = au.department_id WHERE {SYN}"""
DONE_BY_T = """EXISTS (SELECT 1 FROM task_status_log l WHERE l.task_id = t.id AND l.changed_at <= :T
               AND l.new_status IN ('SUBMITTED', 'VERIFIED', 'CLOSED'))"""
HISTORY_END = "2026-11-01"
# On-time rate uses the same 30-day window as Table II (deadlines 2 Oct to 31 Oct 2026).
WINDOW = ("2026-10-02", "2026-11-01")


def snapshot_time(q, args):
    if args.at_generated:
        times = [r[0] for r in q(f"""SELECT e.escalated_at FROM escalations e JOIN tasks t ON t.id = e.task_id
                                     JOIN users au ON au.id = t.assignee_id WHERE {SYN} ORDER BY e.escalated_at""")]
        if len(times) < args.at_generated:
            sys.exit(f"Only {len(times)} escalations exist; the database never held {args.at_generated}.")
        return times[args.at_generated - 1]
    if args.at:
        return datetime.fromisoformat(args.at)
    return q("SELECT (now() AT TIME ZONE 'utc')::timestamp")[0][0]


def main():
    ap = argparse.ArgumentParser(description="Rebuild Table III for one moment")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--at", help='UTC time, e.g. "2026-11-20 12:00"')
    g.add_argument("--at-generated", type=int, help="the moment the database first held this many escalations")
    args = ap.parse_args()

    db = SessionLocal()
    q = lambda sql, **kw: db.execute(text(sql), kw).all()
    T = snapshot_time(q, args)

    rows = q(f"""SELECT {DEPT} dept,
                   count(*) FILTER (WHERE t.assigned_at <= :T AND NOT {DONE_BY_T}) open_,
                   count(*) FILTER (WHERE t.assigned_at <= :T AND NOT {DONE_BY_T} AND t.deadline < :T) overdue,
                   count(*) FILTER (WHERE {DONE_BY_T}) done,
                   avg((t.completed_at IS NOT NULL AND t.completed_at <= t.deadline)::int)
                       FILTER (WHERE t.deadline >= :a AND t.deadline < :b) ontime
                 {TASKS} GROUP BY 1 ORDER BY (COALESCE(d.name, 'Leadership') = 'Leadership'), 2 DESC, 1""",
             T=T, a=WINDOW[0], b=WINDOW[1])

    print(f"Database: {engine.url.host} / {engine.url.database}")
    print(f"Snapshot: {T:%Y-%m-%d %H:%M:%S} UTC\n")
    print(f"  {'Department':<18} {'Open':>5} {'Overdue':>8} {'Done':>6}   On time (30-day window)")
    for r in rows:
        ontime = f"{r.ontime:.0%}" if r.ontime is not None else "-"
        print(f"  {r.dept:<18} {r.open_:>5} {r.overdue:>8} {r.done:>6}   {ontime}")
    print(f"  {'Total':<18} {sum(r.open_ for r in rows):>5} {sum(r.overdue for r in rows):>8} {sum(r.done for r in rows):>6}")

    depts = [r for r in rows if r.dept != "Leadership"]
    lo, hi = min(r.ontime for r in depts), max(r.ontime for r in depts)
    print(f"\nOn-time rate across the five departments (30-day window): {lo:.0%} to {hi:.0%}")

    print("\nEscalations the Director received during the history (before 1 Nov 2026), by the task's department:")
    esc = q(f"""SELECT {DEPT} dept, count(*) n
                FROM escalations e JOIN tasks t ON t.id = e.task_id JOIN users au ON au.id = t.assignee_id
                LEFT JOIN departments d ON d.id = au.department_id JOIN users tu ON tu.id = e.escalated_to
                WHERE {SYN} AND tu.role = 'DIRECTOR' AND e.escalated_at < :h
                GROUP BY 1 ORDER BY 2 DESC""", h=HISTORY_END)
    names = {r.dept for r in esc}
    for r in esc:
        label = "Principal's own tasks" if r.dept == "Leadership" else r.dept
        print(f"  {label:<22} {r.n}")
    for r in depts:
        if r.dept not in names:
            print(f"  {r.dept:<22} 0")


if __name__ == "__main__":
    main()
