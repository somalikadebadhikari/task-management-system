"""Module 4 checks (metrics, score, flags, AI summary pipeline, endpoints).
Needs the synthetic data in the database.  Run from the backend folder:  python test_module4.py"""
import os, sys
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["METRICS_AS_OF"] = "2026-10-31"          # the 'today' of the synthetic world
sys.path.insert(0, ".")
from datetime import datetime, timedelta
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.database import SessionLocal
from app.models import User
from app.services import metrics_service as ms, summary_service as ss

results = []
def check(name, got, expected):
    ok = got == expected
    results.append(ok)
    print(("PASS" if ok else "FAIL"), f"| {name} | got {got}, expected {expected}")
def check_true(name, cond, detail=""):
    results.append(bool(cond)); print(("PASS" if cond else "FAIL"), f"| {name} {detail}")

# ------------------------------------------------------------------ 1. arithmetic on a tiny hand-made set
AS_OF = datetime(2026, 10, 31, 12)
S, E = AS_OF - timedelta(days=30), AS_OF
d = lambda days: AS_OF - timedelta(days=days)
def frame(rows):
    df = pd.DataFrame(rows, columns=["deadline", "completed_at", "priority", "escalations"])
    df["deadline"] = pd.to_datetime(df["deadline"]); df["completed_at"] = pd.to_datetime(df["completed_at"])
    return df
rows = [  # deadline, completed, priority, escalations
    (d(20), d(21), "HIGH", 0),                      # on time
    (d(15), d(15) + timedelta(hours=10), "LOW", 1),  # 10 h late, escalated
    (d(10), d(11), "MEDIUM", 0),                    # on time
    (d(5),  d(5) + timedelta(hours=30), "HIGH", 1),  # 30 h late, escalated
    (d(2),  None, "LOW", 1),                        # due, never completed -> late, overdue
    (d(-3), None, "MEDIUM", 0),                     # not due yet -> excluded from rates, counts as workload
]
m = ms.compute_metrics(frame(rows), S, E, AS_OF)
check("due tasks exclude not-yet-due", m["due_tasks"], 5)
check("completed", m["completed"], 4)
check("completion rate", round(m["completion_rate"], 3), 0.8)
check("on-time rate", round(m["on_time_rate"], 3), 0.4)
check("average delay (late finished tasks only)", round(m["avg_delay_hours"], 1), 20.0)
check("late tasks incl. overdue-open", m["late_tasks"], 3)
check("escalation rate", round(m["escalation_rate"], 3), 0.6)
check("workload = open tasks incl. not yet due", m["workload"], 2)
# priority-weighted on time: on-time weights HIGH 3 + MEDIUM 2 = 5, total 3+1+2+3+1 = 10
check("priority-weighted on-time", round(m["priority_weighted_on_time"], 3), 0.5)
expected = 100 * (0.4*0.4 + 0.3*0.5 + 0.3*0.8 - 0.2*(0.5*1.0 + 0.5*(20/72)))
check("score matches the written formula", m["score"], round(expected, 1))
check_true("score within 0..100", 0 <= m["score"] <= 100)
empty = ms.compute_metrics(frame([]), S, E, AS_OF)
check("empty period gives None, not a crash or a fake 0", (empty["on_time_rate"], empty["score"]), (None, None))
good = ms.compute_metrics(frame([(d(i), d(i) + timedelta(hours=-1), "MEDIUM", 0) for i in range(1, 9)]), S, E, AS_OF)
check("perfect record scores 100", good["score"], 100.0)
# missing one HIGH hurts more than missing one LOW
mk = lambda hi_late: frame([(d(5), d(5) + timedelta(hours=(5 if hi_late else -1)), "HIGH", 0)] +
                           [(d(6), d(6) + timedelta(hours=(-1 if hi_late else 5)), "LOW", 0)] +
                           [(d(7 + i), d(8 + i), "MEDIUM", 0) for i in range(4)])
check_true("late HIGH task scores lower than late LOW task",
           ms.compute_metrics(mk(True), S, E, AS_OF)["score"] < ms.compute_metrics(mk(False), S, E, AS_OF)["score"])
tr = ms.trend({"on_time_rate": 0.82}, {"on_time_rate": 0.87})
check("trend direction computed by code", (tr["direction"], tr["change_points"]), ("down", -5))
check("small change counts as flat", ms.trend({"on_time_rate": 0.80}, {"on_time_rate": 0.82})["direction"], "flat")
thin = dict(m, due_tasks=3)
check("too few tasks -> no label", ms.quadrant(thin), None)

# ------------------------------------------------------------------ 2. synthetic data: planted patterns
db = SessionLocal()
staff_ids = [r[0] for r in db.execute(text("SELECT id FROM users WHERE role='STAFF' AND email LIKE '%@synthetic-college.com'")).all()]
rows_ = {r["email"].split("@")[0]: r for r in ms.people_table(db, staff_ids, 30)}
check("35 staff in the table", len(rows_), 35)
for who in ("staff.cs5", "staff.ph1", "staff.ma4"):
    check_true(f"planted decliner {who} flagged DECLINING", "DECLINING" in rows_[who]["flags"],
               f"(on-time {ms.pct if False else round(rows_[who]['previous']['on_time_rate']*100)}% -> {round(rows_[who]['current']['on_time_rate']*100)}%)")
check("planted improver staff.cs1 trend direction is up", rows_["staff.cs1"]["trend"]["direction"], "up")
check_true("...but +17 points is below the 20-point IMPROVING flag, so no flag", "IMPROVING" not in rows_["staff.cs1"]["flags"],
           f"(change {rows_['staff.cs1']['trend']['change_points']})")
all_ids = [r[0] for r in db.execute(text("SELECT id FROM users WHERE email LIKE '%@synthetic-college.com'")).all()]
inst = ms.scope_metrics(db, all_ids, 30)["current"]
deps = ms.departments_table(db, all_ids, 30)
check("5 departments + the institution-level group", len(deps), 6)
check("department roll-ups add up to the institution total", sum(x["current"]["due_tasks"] for x in deps), inst["due_tasks"])
check_true("scores always 0..100", all(0 <= r["current"]["score"] <= 100 for r in rows_.values() if r["current"]["score"] is not None))
worst = list(ms.people_table(db, staff_ids, 30))[0]
check_true("table is sorted weakest first", worst["current"]["score"] == min(r["current"]["score"] for r in rows_.values() if r["current"]["score"] is not None))

# ------------------------------------------------------------------ 3. summary: facts and the checker
director = db.query(User).filter(User.email == "director@synthetic-college.com").first()
hod = db.query(User).filter(User.email == "hod.cs@synthetic-college.com").first()
staff = db.query(User).filter(User.email == "staff.cs5@synthetic-college.com").first()
dir_ids = ss_ids = None
from app.routers.insights import scope_ids
f_dir = ss.build_facts(db, director, scope_ids(db, director), 30)
check("director gets the institution scope", f_dir["scope"], "INSTITUTION")
check("hod gets the department scope", ss.build_facts(db, hod, scope_ids(db, hod), 30)["scope"], "DEPARTMENT")
check("staff gets the personal scope", ss.build_facts(db, staff, [staff.id], 30)["scope"], "PERSONAL")
check("headline direction is code-computed (all depts fell)", f_dir["direction"], "down")
check_true("institution-level tasks are not ranked as a department", not any("No department" in l for l in f_dir["lines"]))
print("   facts:", " | ".join(f_dir["lines"]))
tpl = ss.template_summary(f_dir)
H = f_dir["headline"]
base = (f"The team finished {H['on_time_pct']}% of its {H['due_tasks']} due tasks on time, "
        f"down from {H['prev_on_time_pct']}% in the previous 30 days.")
ok, why = ss.check_summary(base, f_dir)
check_true("a faithful rewording passes", ok, why)
def rejected(label, bad_text, reason_part):
    ok, why = ss.check_summary(bad_text, f_dir)
    check_true(f"checker rejects: {label}", (not ok) and reason_part in why, f"({why})")
rejected("trend direction reversed", base.replace("down from", "up from"), "trend is down")
rejected("a rise word in a falling trend", base + " Results improved in places.", "trend is down")
rejected("a number that is not in the facts", base + " Escalations reached 99% of tasks.", "number not in the facts")
rejected("a wrong number", base.replace(str(H["on_time_pct"]) + "%", str(H["on_time_pct"] + 5) + "%", 1), "number not in the facts")
rejected("an invented cause", base + " This is because of the exam season.", "unsupported wording")
rejected("praise", base + " This is an excellent result.", "unsupported wording")
rejected("advice", base + " The principal should step in.", "unsupported wording")
other = next(n for n in f_dir["all_names"] if n not in tpl and n not in f_dir["names_allowed"])
rejected("a person who is not in the facts", base + f" {other} was also late.", "not in the facts")
rejected("bullet formatting", "- " + base, "list or heading")
rejected("too many sentences", " ".join([base] * 6), "sentences")
rejected("empty text", "   ", "empty")
up_facts = dict(f_dir, direction="up")
ok, why = ss.check_summary(base.replace("down from", "up from"), up_facts)
check_true("an 'up' trend accepts 'up'", ok, why)
ok, why = ss.check_summary(base.replace("down from", "up from") + " Scores fell.", up_facts)
check_true("an 'up' trend rejects a fall word", not ok and "trend is up" in why, f"({why})")

# ------------------------------------------------------------------ 4. summary pipeline with a stand-in model
def count_rows(): return db.execute(text("SELECT COUNT(*) FROM ai_summaries")).scalar()
before = count_rows()
r1 = ss.generate_summary(db, director, scope_ids(db, director), 30, llm=lambda p: "Everything improved a lot in 12 areas.")
check("bad AI text -> falls back to the facts", (r1.source, r1.summary_text), ("template", ss.template_summary(f_dir)))
check_true("the reason is recorded", r1.check_note and "rejected" in r1.check_note, f"({r1.check_note})")
good_text = (f"The team finished {f_dir['headline']['on_time_pct']}% of its {f_dir['headline']['due_tasks']} due tasks on time, "
             f"down from {f_dir['headline']['prev_on_time_pct']}% in the previous 30 days.")
r2 = ss.generate_summary(db, director, scope_ids(db, director), 30, llm=lambda p: good_text)
check("good AI text is kept and labelled", (r2.source, r2.summary_text), ("llm", good_text))
def boom(p): raise ConnectionError("ollama down")
r3 = ss.generate_summary(db, director, scope_ids(db, director), 30, llm=boom)
check("model unavailable -> facts still delivered", (r3.source, r3.check_note), ("template", "AI unavailable: ConnectionError"))
check("each generation stored one row", count_rows(), before + 3)
prompt = ss.build_prompt(f_dir)
check_true("prompt contains every fact line", all(l in prompt for l in f_dir["lines"]))
check_true("prompt forbids causes and opinions", "Do not give reasons" in prompt)
check_true("latest_summary returns the newest", ss.latest_summary(db, director, 30).id == r3.id)

# ------------------------------------------------------------------ 5. endpoints and permissions
c = TestClient(app)
def login(email):
    t = c.post("/auth/login", json={"email": email, "password": "synthetic123"}).json()["access_token"]
    return {"Authorization": f"Bearer {t}"}
dh, hh, sh = login("director@synthetic-college.com"), login("hod.cs@synthetic-college.com"), login("staff.cs5@synthetic-college.com")
check("staff cannot read the people table", c.get("/insights/people", headers=sh).status_code, 403)
check("no token is refused", c.get("/insights/people").status_code in (401, 403), True)
check("hod sees only own department staff", len(c.get("/insights/people", headers=hh).json()), 7)
dp = c.get("/insights/people", headers=dh).json()
check_true("director sees the whole institution", len(dp) >= 40, f"({len(dp)} rows)")
check("hod's rows are all Computer Science", {r["department"] for r in c.get("/insights/people", headers=hh).json()}, {"Computer Science"})
ov = c.get("/insights/overview", headers=dh).json()
check("director overview has 5 departments + institution level", len(ov["departments"]), 6)
check("hod overview has no department table", c.get("/insights/overview", headers=hh).json()["departments"], [])
me = c.get("/insights/me", headers=sh).json()
check("staff /me returns their own row", me["email"], "staff.cs5@synthetic-college.com")
check("days out of range is rejected", c.get("/insights/overview?days=2", headers=dh).status_code, 422)
db.execute(text("DELETE FROM ai_summaries WHERE user_id = :u"), {"u": staff.id}); db.commit()
s1 = c.get("/insights/summary", headers=sh)
check("summary answers immediately", s1.status_code, 200)
check_true("first answer is plain facts and says it is refreshing", s1.json()["source"] in ("template", "llm") and s1.json()["refreshing"] is True)
check_true("summary text is not empty", len(s1.json()["text"]) > 20, "-> " + s1.json()["text"][:90])
check("staff summary is personal", s1.json()["scope"], "PERSONAL")
check_true("a refresh request is accepted", c.post("/insights/summary/refresh", headers=sh).status_code == 200)
check_true("staff cannot see another person's summary (same call, own scope only)",
           c.get("/insights/summary", headers=sh).json()["scope"] == "PERSONAL")

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
