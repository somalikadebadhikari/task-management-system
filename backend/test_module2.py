"""End-to-end check of Module 2. Run from the backend folder:  python test_module2.py
Needs the server's database to be reachable (same .env as the app)."""
import sys, uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, ".")
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import Task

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
    r = c.post("/auth/signup", json=body)
    assert r.status_code == 201, r.text
    uid = r.json()["id"]
    tok = c.post("/auth/login", json={"email": body["email"], "password": "test1234"}).json()["access_token"]
    return uid, {"Authorization": f"Bearer {tok}"}


def future(days=3):
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")


# ---- hierarchy: Director > Principal > HoD1 > Staff1 ; Principal > HoD2 > Staff2
dir_id, dir_h = signup("Dir", "DIRECTOR")
pri_id, pri_h = signup("Pri", "PRINCIPAL", dir_id)
hod_id, hod_h = signup("Hod", "HOD", pri_id)
st_id, st_h = signup("Staff", "STAFF", hod_id)
hod2_id, hod2_h = signup("Hod Two", "HOD", pri_id)
st2_id, st2_h = signup("Staff Two", "STAFF", hod2_id)

# ---- create
r = c.post("/tasks", headers=hod_h, json={"title": "Submit internal marks", "priority": "HIGH",
                                          "category": "GRADING", "deadline": future(), "assignee_id": st_id})
check("HoD creates task for own staff", r.status_code, 201)
task = r.json(); tid = task["id"]
check("new task status", task["status"], "ASSIGNED")
check("assignee name returned", task["assignee_name"], "Staff")
check("not overdue yet", task["overdue"], False)

check("Staff cannot create tasks (role)", c.post("/tasks", headers=st_h, json={
    "title": "Nope nope", "deadline": future(), "assignee_id": st2_id}).status_code, 403)
check("HoD cannot assign to another HoD's staff", c.post("/tasks", headers=hod_h, json={
    "title": "Cross dept", "deadline": future(), "assignee_id": st2_id}).status_code, 403)
check("HoD cannot assign upwards (to Principal)", c.post("/tasks", headers=hod_h, json={
    "title": "Upwards", "deadline": future(), "assignee_id": pri_id}).status_code, 403)
check("Director CAN assign two levels down", c.post("/tasks", headers=dir_h, json={
    "title": "Director to staff", "deadline": future(), "assignee_id": st_id}).status_code, 201)
check("Deadline in the past rejected", c.post("/tasks", headers=hod_h, json={
    "title": "Late already", "deadline": "2020-01-01T00:00:00", "assignee_id": st_id}).status_code, 400)
check("Unknown assignee", c.post("/tasks", headers=hod_h, json={
    "title": "Ghost task", "deadline": future(), "assignee_id": str(uuid.uuid4())}).status_code, 404)
check("Bad priority rejected by validation", c.post("/tasks", headers=hod_h, json={
    "title": "Bad priority", "priority": "URGENT", "deadline": future(), "assignee_id": st_id}).status_code, 422)
check("No token", c.get("/tasks").status_code in (401, 403), True)

# ---- visibility
check("Staff sees own tasks (2)", len(c.get("/tasks", headers=st_h).json()), 2)
check("Staff2 sees none", len(c.get("/tasks", headers=st2_h).json()), 0)
check("HoD2 sees none", len(c.get("/tasks", headers=hod2_h).json()), 0)
check("Principal sees tasks below (2)", len(c.get("/tasks", headers=pri_h).json()), 2)
check("Staff2 cannot open the task", c.get(f"/tasks/{tid}", headers=st2_h).status_code, 404)
check("HoD2 cannot open the task", c.get(f"/tasks/{tid}", headers=hod2_h).status_code, 404)
check("Principal can open the task", c.get(f"/tasks/{tid}", headers=pri_h).status_code, 200)
check("Status filter works", len(c.get("/tasks?status=IN_PROGRESS", headers=st_h).json()), 0)

# ---- lifecycle rules
def move(h, new, t=tid):
    return c.patch(f"/tasks/{t}/status", headers=h, json={"new_status": new})

check("Cannot skip ASSIGNED -> SUBMITTED", move(st_h, "SUBMITTED").status_code, 400)
check("Assigner cannot start the work", move(hod_h, "IN_PROGRESS").status_code, 403)
check("Staff2 cannot touch it", move(st2_h, "IN_PROGRESS").status_code, 404)
check("Assignee starts work", move(st_h, "IN_PROGRESS").status_code, 200)
r = move(st_h, "SUBMITTED")
check("Assignee submits", r.status_code, 200)
check("completed_at set on submit", r.json()["completed_at"] is not None, True)
check("Assignee cannot verify own work", move(st_h, "VERIFIED").status_code, 403)
check("Principal (above) verifies", move(pri_h, "VERIFIED").status_code, 200)
check("HoD closes", move(hod_h, "CLOSED").status_code, 200)
check("Closed task cannot move", move(hod_h, "IN_PROGRESS").status_code, 400)

d = c.get(f"/tasks/{tid}", headers=hod_h).json()
check("audit trail has 5 rows", len(d["history"]), 5)
check("first row is creation", (d["history"][0]["old_status"], d["history"][0]["new_status"]), (None, "ASSIGNED"))
check("rows record who acted", [h["changed_by_name"] for h in d["history"]], ["Hod", "Staff", "Staff", "Pri", "Hod"])

# ---- send-back flow clears completed_at
t2 = c.post("/tasks", headers=hod_h, json={"title": "Rework me", "deadline": future(), "assignee_id": st_id}).json()["id"]
move(st_h, "IN_PROGRESS", t2); move(st_h, "SUBMITTED", t2)
r = move(hod_h, "IN_PROGRESS", t2)
check("Reviewer sends back", r.status_code, 200)
check("completed_at cleared on send-back", r.json()["completed_at"], None)

# ---- overdue flag
t3 = c.post("/tasks", headers=hod_h, json={"title": "Will be overdue", "deadline": future(), "assignee_id": st_id}).json()["id"]
db = SessionLocal()
db.query(Task).filter(Task.id == t3).update({"deadline": datetime.utcnow() - timedelta(days=2)})
db.commit(); db.close()
over = [t for t in c.get("/tasks", headers=hod_h).json() if t["id"] == t3][0]
check("overdue flag true for past-deadline open task", over["overdue"], True)

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
