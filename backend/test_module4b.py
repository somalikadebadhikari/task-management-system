"""Checks for the risk model, anomaly detection, assignee suggestion and task-text parsing.
Needs the synthetic data in the database.  Run from the backend folder:  python test_module4b.py"""
import os, sys, json
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["METRICS_AS_OF"] = "2026-10-31"
sys.path.insert(0, ".")
from datetime import datetime, timedelta
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.database import SessionLocal
from app.models import MlPrediction, User
from app.services import anomaly_service as an, assist_service as asv, ml_service as ml

results = []
def check(name, got, expected):
    ok = got == expected
    results.append(ok); print(("PASS" if ok else "FAIL"), f"| {name} | got {got}, expected {expected}")
def check_true(name, cond, detail=""):
    results.append(bool(cond)); print(("PASS" if cond else "FAIL"), f"| {name} {detail}")

db = SessionLocal()
SYN = "%@synthetic-college.com"

# ================================================================ 1. categorisation
cases = {"Upload NAAC criterion data": "COMPLIANCE", "Evaluate assignment scripts for EN110": "GRADING",
         "Update publication list": "RESEARCH", "Prepare the course file for CS101": "TEACHING",
         "Set question bank for CS301": "TEACHING", "Collect admission fee records": "ADMIN",
         "Submit internal marks for CS301": "GRADING", "Review paper draft for the IEEE conference": "RESEARCH",
         "Prepare AICTE inspection documents": "COMPLIANCE", "Buy a gift": None}
for t, c in cases.items():
    check(f"category of '{t}'", asv.categorize(t)["category"], c)
check_true("matched keywords are reported", "naac" in asv.categorize("Upload NAAC criterion data")["matched"])

# ================================================================ 2. free-text parsing (fixed 'now': Thu 3 Dec 2026, 11:30 IST)
NOW = datetime(2026, 12, 3, 6, 0)
team = [{"id": "1", "name": "Prof. Rahul Singh"}, {"id": "2", "name": "Rahul Verma"}, {"id": "3", "name": "Pooja Singh"},
        {"id": "4", "name": "Lakshmi Gowda"}, {"id": "5", "name": "Dr. Ananya Iyer"}]
def P(t): return asv.parse_task_text(t, team, NOW)
def local(r): return r["deadline_text"]
r = P("Ask Lakshmi Gowda to upload NAAC criterion data by 15 Dec, high priority")
check("parse: title", r["title"], "Upload NAAC criterion data")
check("parse: assignee", r["assignee"]["name"], "Lakshmi Gowda")
check("parse: priority stated", (r["priority"], r["priority_source"]), ("HIGH", "stated"))
check("parse: date + default 5 PM", local(r), "Tue 15 Dec 2026, 5:00 PM")
check("parse: stored as UTC (IST minus 5h30)", r["deadline"], "2026-12-15T11:30")
check("parse: category", r["category"], "COMPLIANCE")
check("parse: nothing missing", r["missing"], [])
r = P("Pooja Singh needs to evaluate assignment scripts for EN110 by next Friday 5pm")
check("parse: name-first title", r["title"], "Evaluate assignment scripts for EN110")
check("parse: 'next Friday' = Friday of next week", local(r), "Fri 11 Dec 2026, 5:00 PM")
r = P("Tell Rahul to submit the marks tomorrow")
check("parse: ambiguous first name is NOT guessed", (r["assignee"], len(r["assignee_candidates"]), r["missing"]), (None, 2, ["assignee"]))
check("parse: tomorrow", local(r), "Fri 4 Dec 2026, 5:00 PM")
r = P("Ask Rahul Verma to submit the marks tomorrow")
check("parse: full name resolves the ambiguity", r["assignee"]["id"], "2")
r = P("Assign to Lakshmi: prepare the course file for CS101 in 3 days, low priority")
check("parse: 'assign to X:' form", (r["title"], r["priority"], local(r)), ("Prepare the course file for CS101", "LOW", "Sun 6 Dec 2026, 5:00 PM"))
r = P("Update the publication list")
check("parse: missing fields are reported, not invented", (r["assignee"], r["deadline"], r["missing"]), (None, None, ["assignee", "deadline"]))
check("parse: unstated priority is marked as a default", (r["priority"], r["priority_source"]), ("MEDIUM", "default"))
check("parse: friday (bare) = coming Friday", local(P("Lakshmi Gowda to send the report by friday")), "Fri 4 Dec 2026, 5:00 PM")
check("parse: thursday (bare, today) = next week", local(P("Lakshmi Gowda to send the report by thursday")), "Thu 10 Dec 2026, 5:00 PM")
check("parse: 'this thursday' = today", local(P("Lakshmi Gowda to send the report this thursday 6pm")), "Thu 3 Dec 2026, 6:00 PM")
check("parse: dd/mm", local(P("Ananya Iyer to file the audit on 20/12")), "Sun 20 Dec 2026, 5:00 PM")
check("parse: 'Dec 20th'", local(P("Ananya Iyer to file the audit by Dec 20th")), "Sun 20 Dec 2026, 5:00 PM")
check("parse: past date rolls to next year", local(P("Ananya Iyer to file the audit by 2 Jan")), "Sat 2 Jan 2027, 5:00 PM")
check("parse: iso date and 24h time", local(P("Ananya Iyer to file the audit by 2026-12-18 14:30")), "Fri 18 Dec 2026, 2:30 PM")
check("parse: in 2 weeks", local(P("Ananya Iyer to file the audit in 2 weeks")), "Thu 17 Dec 2026, 5:00 PM")
check("parse: end of month", local(P("Ananya Iyer to file the audit by end of the month")), "Thu 31 Dec 2026, 5:00 PM")
check("parse: urgent -> HIGH", P("Urgent: Pooja Singh to fix the timetable clash today")["priority"], "HIGH")
check("parse: 'no rush' -> LOW", P("Pooja Singh to tidy the lab records, no rush")["priority"], "LOW")
check("parse: spelling slip in a name still matches", (P("Ask Lakshmi Gouda to send the notice tomorrow")["assignee"] or {}).get("name"), "Lakshmi Gowda")
check("parse: Dr./Prof. titles do not break matching", (P("Ask Prof Rahul Singh to submit the report tomorrow")["assignee"] or {}).get("id"), "1")
r = P("Ask Pooja Singh to prepare the report, about 3 hours, by tomorrow")
check("parse: estimated hours", r["estimated_hours"], 3.0)
check("parse: junk input does not crash", P("asdf qwer")["missing"], ["assignee", "deadline"])
check("parse: empty team does not crash", asv.parse_task_text("Ask Ravi to do it tomorrow", [], NOW)["missing"], ["assignee"])

# ================================================================ 3. risk model
rep = ml.train(db)
check("three splits, in time order", sorted(rep["rows"]), ["test", "train", "validation"])
chosen = rep["models"][rep["chosen"]]
print("   risk model:", rep["chosen"], chosen, "| baseline always-on-time accuracy", rep["baseline_always_on_time"]["accuracy"])
print("   late rate by risk label on unseen tasks:", rep["test_late_rate_by_risk_label"])
check_true("model ranks better than chance (ROC-AUC > 0.6)", chosen["roc_auc"] > 0.6, f"({chosen['roc_auc']})")
b = rep["test_late_rate_by_risk_label"]
check_true("HIGH-risk tasks are late more often than LOW-risk ones", b["HIGH"]["late_rate"] > b["LOW"]["late_rate"], f"({b['HIGH']['late_rate']} vs {b['LOW']['late_rate']})")
check_true("MEDIUM sits between LOW and HIGH", b["LOW"]["late_rate"] < b["MEDIUM"]["late_rate"] < b["HIGH"]["late_rate"])
check_true("recall beats the do-nothing baseline of 0", chosen["recall"] > 0.2)
# --- leakage: change the FUTURE of a person and an earlier task's features must not move
df = ml.load_task_frame(db)
df = df[df["user_id"].isin([str(r[0]) for r in db.execute(text("select id from users where email like :p"), {"p": SYN}).all()])]
uid = df.groupby("user_id").size().idxmax()
hist = df[df["user_id"] == uid].sort_values("assigned_at").reset_index(drop=True)
t = hist.iloc[len(hist) // 2]
before = ml.feature_row(t.to_dict(), ml.person_state(hist, t["assigned_at"]), t["assigned_at"])
fut = hist.copy()
mask = fut["assigned_at"] >= t["assigned_at"]
fut.loc[mask & fut["completed_at"].notna(), "completed_at"] = fut["deadline"] + pd.Timedelta(days=30)      # make every later task very late
fut.loc[mask & fut["completed_at"].notna(), "late"] = 1.0
after = ml.feature_row(t.to_dict(), ml.person_state(fut, t["assigned_at"]), t["assigned_at"])
check_true("NO LEAK: rewriting later outcomes leaves earlier features unchanged",
           all(abs(before[k] - after[k]) < 1e-9 for k in before if k not in ("open_load",)), "")
# open_load counts tasks open at that moment, which depends on completed_at of tasks assigned earlier: only those assigned before t may count
check("NO LEAK: workload counts only tasks assigned before the moment", before["open_load"], after["open_load"])
check_true("history length counts only tasks already completed", before["history_n"] == int((hist["completed_at"] < t["assigned_at"]).sum()))
# --- scoring open tasks
all_syn = [r[0] for r in db.execute(text("select id from users where email like :p"), {"p": SYN}).all()]
scored = ml.score_open_tasks(db, all_syn, as_of=datetime(2026, 10, 31, 23, 59))
open_n = db.execute(text("select count(*) from tasks t join users u on u.id=t.assignee_id where t.completed_at is null and u.email like :p"), {"p": SYN}).scalar()
check("every open task of the scope is scored", len(scored), open_n)
check_true("risks are probabilities and sorted high to low", all(0 <= s["risk"] <= 1 for s in scored) and scored == sorted(scored, key=lambda s: -s["risk"]))
check_true("labels follow the thresholds", all(s["level"] == ml.risk_label(s["risk"]) for s in scored))
ver = ml.get_model(db)["version"]
check("predictions stored once per task", db.query(MlPrediction).filter(MlPrediction.model_version == ver).count(), open_n)
ml.score_open_tasks(db, all_syn, as_of=datetime(2026, 10, 31, 23, 59))
check("scoring again does not duplicate rows", db.query(MlPrediction).filter(MlPrediction.model_version == ver).count(), open_n)
check_true("high-risk tasks come with reasons", any(s["reasons"] for s in scored[:10]), f"(top: {scored[0]['reasons']})")

# ================================================================ 4. anomalies
gt = {p["email"]: p for p in json.load(open("synthetic_ground_truth.json"))["people"]}
em = {str(r[0]): r[1] for r in db.execute(text("select id,email from users")).all()}
r = an.detect(db, all_syn, 30, 120, include_departments=True, universe_ids=all_syn)
drops = {em[p["user_id"]].split("@")[0] for p in r["people"] if p["status"] == "DROP"}
planted = {e.split("@")[0] for e, v in gt.items() if v["declining_recently"]}
check("all planted decliners are flagged DROP", planted - drops, set())
check_true("no one else is wrongly flagged DROP", drops <= planted, f"(extra: {drops - planted})")
check_true("institution-wide shift is reported (busy period)", r["institution_shift_points"] < 0, f"({r['institution_shift_points']} points)")
check_true("every flagged person has a plain-language message", all(p["message"] for p in r["people"]))
small = ml.load_task_frame(db).iloc[:3]
check("too little evidence -> nobody is judged", an._assess(small, (datetime(2026, 10, 1), datetime(2026, 10, 31)), (datetime(2026, 6, 1), datetime(2026, 10, 1)), 0.0, datetime(2026, 10, 31)), None)
rises = {em[p["user_id"]].split("@")[0] for p in r["people"] if p["status"] == "RISE"}
print("   unplanted RISE flags (expected ~0.25 by chance):", rises)

# ================================================================ 5. assignee suggestion
hod = db.query(User).filter(User.email == "hod.cs@synthetic-college.com").first()
c = TestClient(app)
def login(e):
    tok = c.post("/auth/login", json={"email": e, "password": "synthetic123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}
hh, dh, sh = login("hod.cs@synthetic-college.com"), login("director@synthetic-college.com"), login("staff.cs5@synthetic-college.com")
team_cs = c.get("/users/team", headers=hh).json()
q = {"deadline": "2026-11-10T12:00:00", "priority": "HIGH", "category": "TEACHING", "limit": 20}
sug = c.get("/assist/suggest-assignee", params=q, headers=hh).json()
check("suggestions cover the HoD's team (7 staff)", len(sug), len(team_cs))
keys = [(round(s["predicted_late_risk"] / 0.03), s["open_tasks"]) for s in sug]
check_true("ranked by predicted risk (in steps of 3 points), then lighter workload", keys == sorted(keys), f"({keys[:3]}...)")
risks = [s["predicted_late_risk"] for s in sug]
check_true("best candidate is not riskier than the worst", risks[0] <= risks[-1], f"({risks[0]} vs {risks[-1]})")
check_true("each suggestion explains itself", all(len(s["reasons"]) >= 2 for s in sug))
check_true("suggestions come only from my own team", {s["user_id"] for s in sug} <= {t["id"] for t in team_cs})
orig = ml.get_model
def broken(db=None): raise RuntimeError("no model")
asv.ml.get_model = broken
fallback = asv.suggest_assignees(db, [{"id": t["id"], "name": t["name"]} for t in team_cs], "TEACHING", "HIGH", datetime(2026, 11, 10, 12), None)
asv.ml.get_model = orig
check("falls back to a plain rule when the model is unavailable", {s["method"] for s in fallback}, {"rule"})
far = [asv.suggest_assignees(db, [{"id": t["id"], "name": t["name"]} for t in team_cs], "TEACHING", "HIGH", datetime(2026, 10, 31) + timedelta(days=d), None, as_of=datetime(2026, 10, 31, 23, 59), limit=20) for d in (60, 400)]
check("a deadline far beyond anything seen gives the same risk as the edge of the data (no extrapolation)",
      {x["user_id"]: x["predicted_late_risk"] for x in far[0]}, {x["user_id"]: x["predicted_late_risk"] for x in far[1]})
typical = asv.suggest_assignees(db, [{"id": t["id"], "name": t["name"]} for t in team_cs], "TEACHING", "HIGH", datetime(2026, 10, 31, 23, 59) + timedelta(days=5), 3.0, as_of=datetime(2026, 10, 31, 23, 59), limit=20)
mean_risk = sum(x["predicted_late_risk"] for x in typical) / len(typical)
check_true("for a typical task the average predicted risk is near the real late rate of HIGH-priority tasks (22%)", 0.10 < mean_risk < 0.40, f"(mean {mean_risk:.3f})")
check_true("a typical task is not marked 'rough'", not any(x["rough"] for x in typical))
check_true("a deadline far outside the data IS marked 'rough'", all(x["rough"] for x in far[1]))
check("a person with no history does not crash the ranking", len(asv.suggest_assignees(db, [{"id": "00000000-0000-0000-0000-000000000000", "name": "New Joiner"}], "ADMIN", "LOW", datetime(2026, 11, 10, 12), 2.0)), 1)

# ================================================================ 6. endpoints and permissions
check("staff cannot parse text", c.post("/assist/parse", json={"text": "do something tomorrow"}, headers=sh).status_code, 403)
check("staff cannot ask for suggestions", c.get("/assist/suggest-assignee", params=q, headers=sh).status_code, 403)
check("staff cannot see anomalies", c.get("/insights/anomalies", headers=sh).status_code, 403)
check("staff cannot see the model report", c.get("/ml/report", headers=sh).status_code, 403)
check("hod cannot retrain", c.post("/ml/retrain", headers=hh).status_code, 403)
check("no token is refused", c.get("/ml/risk").status_code in (401, 403), True)
row = db.execute(text("select u.email, u.name from users u join tasks t on t.assignee_id=u.id where u.role='STAFF' and u.email like :p and t.completed_at is null group by 1,2 order by count(*) desc limit 1"), {"p": SYN}).one()
sh2 = login(row.email)
rr = c.get("/ml/risk", params={"limit": 200}, headers=sh2).json()
check_true("staff see only their own open tasks", all(i["assignee"] == row.name for i in rr["items"]) and rr["total_open"] > 0, f"({rr['total_open']} open, all {row.name}'s)")
check("a staff member with no open tasks gets an empty list, not an error", c.get("/ml/risk", headers=sh).json()["total_open"], 0)
hr = c.get("/ml/risk", params={"limit": 200}, headers=hh).json()
check_true("hod sees more than one person, all in the department", len({i["assignee"] for i in hr["items"]}) > 1)
check("parse over the API uses MY team", (c.post("/assist/parse", json={"text": "Ask Lakshmi Gowda to send the notice tomorrow"}, headers=hh).json()["assignee"] or {}).get("name"), "Lakshmi Gowda")
check("a name outside my team is not found", c.post("/assist/parse", json={"text": "Ask Pooja Singh to send the notice tomorrow"}, headers=hh).json()["assignee"], None)
check("parse rejects empty text", c.post("/assist/parse", json={"text": ""}, headers=hh).status_code, 422)
check("categorize endpoint", c.post("/assist/categorize", json={"title": "Upload NAAC data"}, headers=hh).json()["category"], "COMPLIANCE")
check("suggest rejects a bad priority", c.get("/assist/suggest-assignee", params={**q, "priority": "URGENT"}, headers=hh).status_code, 422)
an_hod = c.get("/insights/anomalies", headers=hh).json()
an_dir = c.get("/insights/anomalies", headers=dh).json()
check_true("anomaly endpoint returns only unusual entries", all(p["status"] != "NORMAL" for p in an_dir["people"]))
check_true("director sees the planted decliners", len(an_dir["people"]) >= 3, f"({len(an_dir['people'])})")
check_true("hod sees only own team's anomalies", {p["name"] for p in an_hod["people"]} <= {t["name"] for t in team_cs})
check_true("model report is available to the director", "baseline_always_on_time" in c.get("/ml/report", headers=dh).json())

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
