"""Table II of the paper, rebuilt for one moment in time so every row comes from the same snapshot.
Read-only: it never changes the database. Only synthetic accounts (@synthetic-college.com) are counted,
so test accounts cannot skew the figures.

Run from the backend folder:
    python table2.py                      # as of now
    python table2.py --at-generated 567   # the moment the database first held 567 escalations
    python table2.py --at "2026-11-20 12:00"   # as of a given UTC time

Escalations and status changes carry timestamps, so the state at an earlier moment is reconstructed
exactly: an escalation counts as unresolved at time T if it was created by T and not resolved by T,
and a task counts as open at T if it was assigned by T and not submitted, verified or closed by T.
"""
import argparse
import sys
from datetime import datetime

sys.path.insert(0, ".")
from sqlalchemy import text
from app.database import SessionLocal, engine

SYN = "au.email LIKE '%@synthetic-college.com'"
ESC = f"""FROM escalations e JOIN tasks t ON t.id = e.task_id
          JOIN users au ON au.id = t.assignee_id JOIN users tu ON tu.id = e.escalated_to WHERE {SYN}"""
DONE_BY_T = """EXISTS (SELECT 1 FROM task_status_log l WHERE l.task_id = t.id AND l.changed_at <= :T
               AND l.new_status IN ('SUBMITTED', 'VERIFIED', 'CLOSED'))"""
# The 30-day window ending with the synthetic history (deadlines 2 Oct to 31 Oct 2026).
WINDOW = ("2026-10-02", "2026-11-01")
HISTORY_END = "2026-11-01"


def main():
    ap = argparse.ArgumentParser(description="Rebuild Table II for one moment")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--at", help='UTC time, e.g. "2026-11-20 12:00"')
    g.add_argument("--at-generated", type=int, help="the moment the database first held this many escalations")
    args = ap.parse_args()

    db = SessionLocal()
    q = lambda sql, **kw: db.execute(text(sql), kw).all()

    if args.at_generated:
        times = [r[0] for r in q(f"SELECT e.escalated_at {ESC} ORDER BY e.escalated_at")]
        if len(times) < args.at_generated:
            sys.exit(f"Only {len(times)} escalations exist; the database never held {args.at_generated}.")
        T = times[args.at_generated - 1]
    elif args.at:
        T = datetime.fromisoformat(args.at)
    else:
        T = q("SELECT (now() AT TIME ZONE 'utc')::timestamp")[0][0]

    gen, unres = q(f"""SELECT count(*), count(*) FILTER (WHERE e.resolved_at IS NULL OR e.resolved_at > :T)
                       {ESC} AND e.escalated_at <= :T""", T=T)[0]
    open_, overdue = q(f"""SELECT count(*), count(*) FILTER (WHERE t.deadline < :T)
                           FROM tasks t JOIN users au ON au.id = t.assignee_id
                           WHERE {SYN} AND t.assigned_at <= :T AND NOT {DONE_BY_T}""", T=T)[0]
    w = q(f"""SELECT count(*) n,
                     avg((t.completed_at <= t.deadline)::int) ontime,
                     avg(extract(epoch FROM t.completed_at - t.deadline) / 3600)
                         FILTER (WHERE t.completed_at > t.deadline) delay_h,
                     avg((EXISTS (SELECT 1 FROM escalations e WHERE e.task_id = t.id
                                  AND e.escalated_at < :h))::int) escalated
              FROM tasks t JOIN users au ON au.id = t.assignee_id
              WHERE {SYN} AND t.deadline >= :a AND t.deadline < :b""",
          a=WINDOW[0], b=WINDOW[1], h=HISTORY_END)[0]
    apex = q(f"""SELECT tu.role, count(*) n {ESC} AND e.escalated_at <= :T
                 AND (e.resolved_at IS NULL OR e.resolved_at > :T) GROUP BY tu.role ORDER BY n DESC""", T=T)
    top = next((r.n for r in apex if r.role == "DIRECTOR"), 0)

    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"
    print(f"Database: {engine.url.host} / {engine.url.database}")
    print(f"Snapshot: {T:%Y-%m-%d %H:%M:%S} UTC\n")
    rows = [
        ("Escalations generated", f"{gen}"),
        ("Escalations unresolved", f"{unres} ({pct(unres, gen)})"),
        ("Open tasks at observation", f"{open_}"),
        ("Open tasks overdue", f"{overdue} ({pct(overdue, open_)})"),
        ("Tasks falling due, 30-day window", f"{w.n}"),
        ("Completed on time", f"{w.ontime:.0%}"),
        ("Mean delay of late tasks", f"{w.delay_h:.0f} h"),
        ("Share of due tasks escalated", f"{w.escalated:.1%}"),
        ("Apex share of unresolved escalations", f"{pct(top, unres)} ({top} of {unres})"),
    ]
    for k, v in rows:
        print(f"  {k:<38} {v}")
    print("\nUnresolved escalations by holder:")
    for r in apex:
        print(f"  {r.role:<10} {r.n:>5}  {100 * r.n / unres:5.1f}%")


if __name__ == "__main__":
    main()
