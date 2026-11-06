"""End-to-end check of Module 3 (reminders + escalation). Run from the backend folder:
    python test_module3.py
It uses simulated time, so it finishes in a few seconds."""
import os, sys, time, uuid
from datetime import datetime, timedelta, timezone

os.environ["SCHEDULER_ENABLED"] = "false"          # the scheduler is tested separately at the end
os.environ["REMINDER_HOURS"] = "24"
os.environ["ESCALATE_AFTER_MINUTES"] = "1440"

sys.path.insert(0, ".")
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import Escalation, Task, TaskStatusLog
from app.models.task import utcnow
from app.services.escalation_service import run_escalation_check

c = TestClient(app)
run = uuid.uuid4().hex[:6]
results = []


def check(name, got, expected):
    ok = got == expected
    results.append(ok)
    print(("PASS" if ok else "FAIL"), f"| {name} | got {got}, expected {expected}")


def signup(name, role, reports_to=None):
    body = {"name": name, "email": f"{name.lower().replace(' ', '')}{run}@t.com",
            "password": "test1234", "role": role}
    if reports_to:
        body["reports_to"] = reports_to
    uid = c.post("/auth/signup", json=body).json()["id"]
    tok = c.post("/auth/login", json={"email": body["email"], "password": "test1234"}).json()["access_token"]
    return uid, {"Authorization": f"Bearer {tok}"}


def in_future(**kw):
    return (datetime.now(timezone.utc) + timedelta(**kw)).strftime("%Y-%m-%dT%H:%M:%S")


def new_task(headers, title, assignee, **future):
    r = c.post("/tasks", headers=headers, json={"title": title, "deadline": in_future(**future), "assignee_id": assignee})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def escs_for(task_id):
    db = SessionLocal()
    rows = db.query(Escalation).filter(Escalation.task_id == task_id).order_by(Escalation.escalated_at).all()
    out = [(str(e.escalated_to), e.delay_days, e.resolved_at is not None) for e in rows]
    db.close()
    return out


def run_check(task_id, now):
    """Run the real escalation check at a simulated time; return only the escalations made for this task."""
    db = SessionLocal()
    made = [e for e in run_escalation_check(db, now=now) if str(e.task_id) == task_id]
    out = [str(e.escalated_to) for e in made]
    db.close()
    return out


def get_deadline(task_id):
    db = SessionLocal()
    d = db.query(Task).filter(Task.id == task_id).first().deadline
    db.close()
    return d


def backdate(task_id, days, logs=True):
    db = SessionLocal()
    db.query(Task).filter(Task.id == task_id).update({"deadline": utcnow() - timedelta(days=days)})
    if logs:
        db.query(TaskStatusLog).filter(TaskStatusLog.task_id == task_id).update(
            {"changed_at": utcnow() - timedelta(days=days + 1)})
    db.commit(); db.close()


def notes(headers, kind=None, task_id=None):
    items = c.get("/notifications", headers=headers).json()
    return [n for n in items if (kind is None or n["type"] == kind) and (task_id is None or n["task_id"] == task_id)]


# ---- hierarchy: Director > Principal > HoD > Staff ; Principal > HoD2 > Staff2
dir_id, dir_h = signup("Dir", "DIRECTOR")
pri_id, pri_h = signup("Pri", "PRINCIPAL", dir_id)
hod_id, hod_h = signup("Hod", "HOD", pri_id)
st_id, st_h = signup("Staff", "STAFF", hod_id)
hod2_id, hod2_h = signup("Hod Two", "HOD", pri_id)
st2_id, st2_h = signup("Staff Two", "STAFF", hod2_id)

# ---- reminders
t1 = new_task(hod_h, "Compile attendance records", st_id, days=3)
t2 = new_task(hod_h, "Upload lab report", st_id, hours=10)
check("no reminder for a task due in 3 days", len(notes(st_h, "REMINDER", t1)), 0)
r = notes(st_h, "REMINDER", t2)
check("reminder for a task due in 10 hours", len(r), 1)
check("reminder text mentions the task", "Upload lab report" in r[0]["message"], True)
check("HoD gets no reminder for staff's task", len(notes(hod_h, "REMINDER", t2)), 0)
check("other staff get nothing", len(notes(st2_h)), 0)
check("no escalation before the deadline", run_check(t1, utcnow()), [])

# ---- escalation climbs the chain, one level per threshold, never twice
d = get_deadline(t1)
day, minute = timedelta(days=1), timedelta(minutes=1)
check("not yet escalated just before threshold", run_check(t1, d + day - minute), [])
check("level 1 -> HoD", run_check(t1, d + day + minute), [hod_id])
check("same moment again: nothing new (idempotent)", run_check(t1, d + day + minute), [])
check("too soon for next level", run_check(t1, d + day + 30 * minute), [])
check("level 2 -> Principal", run_check(t1, d + 2 * day + 2 * minute), [pri_id])
check("level 3 -> Director", run_check(t1, d + 3 * day + 3 * minute), [dir_id])
check("top of chain: nothing further", run_check(t1, d + 6 * day), [])
rows = escs_for(t1)
check("exactly 3 escalations", len(rows), 3)
check("delay_days recorded", [r[1] for r in rows], [1, 2, 3])
check("all unresolved while task is open", [r[2] for r in rows], [False, False, False])

# ---- who is told
check("HoD is told", len(notes(hod_h, "ESCALATION", t1)), 1)
check("Principal is told", len(notes(pri_h, "ESCALATION", t1)), 1)
check("Director is told", len(notes(dir_h, "ESCALATION", t1)), 1)
check("HoD of another dept is NOT told", len(notes(hod2_h, "ESCALATION", t1)), 0)
check("other staff NOT told", len(notes(st2_h, "ESCALATION", t1)), 0)
msg = notes(hod_h, "ESCALATION", t1)[0]["message"]
check("message names the assignee", "Staff" in msg and "overdue" in msg, True)
check("HoD sees the escalation history", len([e for e in c.get("/escalations", headers=hod_h).json() if e["task_id"] == t1]), 3)
check("Director sees the escalation history", len([e for e in c.get("/escalations", headers=dir_h).json() if e["task_id"] == t1]), 3)
check("unrelated HoD sees none", len([e for e in c.get("/escalations", headers=hod2_h).json() if e["task_id"] == t1]), 0)
check("unrelated staff sees none", len(c.get("/escalations", headers=st2_h).json()), 0)

# ---- resolution when the assignee finally acts
def move(h, new, t):
    return c.patch(f"/tasks/{t}/status", headers=h, json={"new_status": new})

move(st_h, "IN_PROGRESS", t1)
check("starting work does not resolve (still open)", [r[2] for r in escs_for(t1)], [False, False, False])
move(st_h, "SUBMITTED", t1)
check("submitting resolves every escalation", [r[2] for r in escs_for(t1)], [True, True, True])
check("HoD no longer shown the escalation", len(notes(hod_h, "ESCALATION", t1)), 0)
check("Director no longer shown the escalation", len(notes(dir_h, "ESCALATION", t1)), 0)

# ---- sent back: counting restarts from the status change, not from the old deadline
check("reviewer sends it back", move(hod_h, "IN_PROGRESS", t1).status_code, 200)
backdate(t1, days=3, logs=False)                   # deadline long gone, but the send-back is recent
real_now = utcnow()
check("just sent back: no instant re-escalation", run_check(t1, real_now + day - minute), [])
check("a full threshold after the send-back: escalates", run_check(t1, real_now + day + minute), [hod_id])
check("overdue notice for the assignee", len(notes(st_h, "OVERDUE", t1)), 1)

# ---- admin trigger endpoint
t3 = new_task(hod_h, "Prepare audit file", st_id, days=1)
backdate(t3, days=3)
check("HoD cannot run the check", c.post("/escalations/run", headers=hod_h).status_code, 403)
check("staff cannot run the check", c.post("/escalations/run", headers=st_h).status_code, 403)
r = c.post("/escalations/run", headers=dir_h)
check("Director can run the check", r.status_code, 200)
mine = [e for e in r.json()["escalations"] if e["task_id"] == t3]
check("it escalated the overdue task", len(mine), 1)
check("... to the HoD", mine[0]["escalated_to"], hod_id)
check("running again creates nothing for it", len([e for e in c.post("/escalations/run", headers=dir_h).json()["escalations"] if e["task_id"] == t3]), 0)

# ---- the background scheduler does it with nobody calling anything
t4 = new_task(hod_h, "Update course files", st_id, days=1)
backdate(t4, days=3)
os.environ["SCHEDULER_ENABLED"] = "true"
os.environ["SCHEDULER_INTERVAL_SECONDS"] = "1"
os.environ["ESCALATE_AFTER_MINUTES"] = "0.01"      # under a second, so it may climb several levels while we wait
with TestClient(app):                              # entering the block starts the app's lifespan = the scheduler
    time.sleep(4)
chain = [r[0] for r in escs_for(t4)]
check("scheduler escalated on its own, HoD first", chain[:1], [hod_id])
check("... and climbed the chain in order", chain, [hod_id, pri_id, dir_id][:len(chain)])

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
