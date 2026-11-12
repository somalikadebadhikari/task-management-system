"""Checks the endpoints the web front end depends on. Run from the backend folder:  python test_frontend_api.py"""
import os, sys, uuid
from datetime import datetime, timedelta, timezone

os.environ["SCHEDULER_ENABLED"] = "false"
sys.path.insert(0, ".")
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
run = uuid.uuid4().hex[:6]
results = []


def check(name, got, expected):
    ok = got == expected
    results.append(ok)
    print(("PASS" if ok else "FAIL"), f"| {name} | got {got}, expected {expected}")


def signup(name, role, reports_to=None, dept=None):
    body = {"name": name, "email": f"{name.lower().replace(' ', '')}{run}@t.com", "password": "test1234", "role": role}
    if reports_to:
        body["reports_to"] = reports_to
    uid = c.post("/auth/signup", json=body).json()["id"]
    tok = c.post("/auth/login", json={"email": body["email"], "password": "test1234"}).json()["access_token"]
    return uid, {"Authorization": f"Bearer {tok}"}


def future(**kw):
    return (datetime.now(timezone.utc) + timedelta(**kw)).strftime("%Y-%m-%dT%H:%M:%S")


dir_id, dir_h = signup("Dir", "DIRECTOR")
pri_id, pri_h = signup("Pri", "PRINCIPAL", dir_id)
hod_id, hod_h = signup("Hod", "HOD", pri_id)
st_id, st_h = signup("Staff", "STAFF", hod_id)
st2_id, st2_h = signup("Staff Two", "STAFF", hod_id)
hodB_id, hodB_h = signup("Hod Other", "HOD", pri_id)

# ---- profile and team
me = c.get("/users/me", headers=hod_h).json()
check("profile shows who I report to", me["reports_to_name"], "Pri")
check("profile shows team size", me["team_size"], 2)
check("director's team size", c.get("/users/me", headers=dir_h).json()["team_size"], 5)
team = c.get("/users/team", headers=hod_h).json()
check("HoD's team lists exactly their staff", sorted(m["name"] for m in team), ["Staff", "Staff Two"])
check("team entries carry the fields the form needs", sorted(team[0].keys()), ["department", "email", "id", "name", "reports_to", "role"])
check("staff have no team", c.get("/users/team", headers=st_h).json(), [])
check("principal's team includes people two levels down", len(c.get("/users/team", headers=pri_h).json()), 4)
check("team needs a login", c.get("/users/team").status_code in (401, 403), True)

# ---- tasks, then summary and detail
t1 = c.post("/tasks", headers=hod_h, json={"title": "Prepare lab report", "deadline": future(days=3), "assignee_id": st_id}).json()
t2 = c.post("/tasks", headers=hod_h, json={"title": "Collect fee list", "deadline": future(days=20), "assignee_id": st2_id}).json()
check("task output has department_name key", "department_name" in t1, True)

s = c.get("/tasks/summary", headers=hod_h).json()
check("summary total", s["total"], 2)
check("summary open", s["open"], 2)
check("summary due soon (within 7 days)", s["due_soon"], 1)
check("summary overdue", s["overdue"], 0)
check("HoD summary groups by person", s["group_by"], "person")
check("HoD sees a row per team member", sorted(g["label"] for g in s["groups"]), ["Staff", "Staff Two"])
check("staff summary has no groups", c.get("/tasks/summary", headers=st_h).json()["groups"], [])
check("staff only counts their own", c.get("/tasks/summary", headers=st_h).json()["total"], 1)
sd = c.get("/tasks/summary", headers=dir_h).json()
check("director groups by department", sd["group_by"], "department")
check("director sees these tasks", sd["total"] >= 2, True)
check("summary needs a login", c.get("/tasks/summary").status_code in (401, 403), True)
check("'summary' is not mistaken for a task id", c.get("/tasks/summary", headers=hod_h).status_code, 200)

# ---- allowed_next: who sees which buttons
tid = t1["id"]
d = lambda h: c.get(f"/tasks/{tid}", headers=h).json()
check("assignee may start work", d(st_h)["allowed_next"], ["IN_PROGRESS"])
check("assigner has no action yet", d(hod_h)["allowed_next"], [])
check("principal has no action yet", d(pri_h)["allowed_next"], [])
c.patch(f"/tasks/{tid}/status", headers=st_h, json={"new_status": "IN_PROGRESS"})
check("assignee may now submit", d(st_h)["allowed_next"], ["SUBMITTED"])
c.patch(f"/tasks/{tid}/status", headers=st_h, json={"new_status": "SUBMITTED"})
check("assignee has nothing after submitting", d(st_h)["allowed_next"], [])
check("assigner may verify or send back", sorted(d(hod_h)["allowed_next"]), ["IN_PROGRESS", "VERIFIED"])
check("principal (above) may verify or send back", sorted(d(pri_h)["allowed_next"]), ["IN_PROGRESS", "VERIFIED"])
check("director (above) may too", sorted(d(dir_h)["allowed_next"]), ["IN_PROGRESS", "VERIFIED"])
check("HoD of another team has no access", c.get(f"/tasks/{tid}", headers=hodB_h).status_code, 404)
c.patch(f"/tasks/{tid}/status", headers=hod_h, json={"new_status": "VERIFIED"})
check("verified task can be closed by reviewer", d(hod_h)["allowed_next"], ["CLOSED"])
c.patch(f"/tasks/{tid}/status", headers=hod_h, json={"new_status": "CLOSED"})
check("closed task offers nothing", d(hod_h)["allowed_next"], [])
check("detail carries an escalations list", d(hod_h)["escalations"], [])

# ---- every offered action really is accepted, and nothing else is shown
t3 = c.post("/tasks", headers=hod_h, json={"title": "Update stock register", "deadline": future(days=4), "assignee_id": st_id}).json()["id"]
ok_all = True
for step in ["IN_PROGRESS", "SUBMITTED", "VERIFIED", "CLOSED"]:
    actor = st_h if step in ("IN_PROGRESS", "SUBMITTED") else hod_h
    offered = c.get(f"/tasks/{t3}", headers=actor).json()["allowed_next"]
    ok_all &= step in offered and c.patch(f"/tasks/{t3}/status", headers=actor, json={"new_status": step}).status_code == 200
check("each action offered was accepted by the API", ok_all, True)

# ---- CORS: the browser must be allowed to read the total-count header from the allowed site
r = c.options("/tasks", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET",
                                 "Access-Control-Request-Headers": "authorization"})
check("CORS preflight from the dev server is allowed", r.status_code, 200)
r = c.get("/tasks", headers={**hod_h, "Origin": "http://localhost:5173"})
check("total-count header is exposed to the browser", "x-total-count" in r.headers.get("access-control-expose-headers", "").lower(), True)
r = c.get("/tasks", headers={**hod_h, "Origin": "http://evil.example"})
check("an unknown website is not allowed", "access-control-allow-origin" not in r.headers, True)

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
