"""Checks progress updates and proof files. Run from the backend folder:  python test_progress.py"""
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


def signup(name, role, reports_to=None):
    body = {"name": name, "email": f"{name.lower().replace(' ', '')}{run}@t.com", "password": "test1234", "role": role}
    if reports_to:
        body["reports_to"] = reports_to
    uid = c.post("/auth/signup", json=body).json()["id"]
    tok = c.post("/auth/login", json={"email": body["email"], "password": "test1234"}).json()["access_token"]
    return uid, {"Authorization": f"Bearer {tok}"}


def future(**kw):
    return (datetime.now(timezone.utc) + timedelta(**kw)).strftime("%Y-%m-%dT%H:%M:%S")


dir_id, dir_h = signup("PDir", "DIRECTOR")
hod_id, hod_h = signup("PHod", "HOD", dir_id)
st_id, st_h = signup("PStaff", "STAFF", hod_id)
other_id, other_h = signup("POther", "STAFF", hod_id)

task = c.post("/tasks", headers=hod_h, json={"title": "Upload attendance", "deadline": future(days=3), "assignee_id": st_id}).json()
tid = task["id"]
url = f"/tasks/{tid}/updates"

# ---- who may post
check("assigner cannot post progress", c.post(url, headers=hod_h, data={"note": "x"}).status_code, 403)
check("unrelated staff cannot see the task", c.post(url, headers=other_h, data={"note": "x"}).status_code, 404)
check("empty update is refused", c.post(url, headers=st_h, data={"note": "  "}).status_code, 400)

# ---- a note with progress starts the task
r = c.post(url, headers=st_h, data={"note": "Collected sheets for 3 of 5 sections", "progress_percent": "60"})
check("assignee posts a note", r.status_code, 201)
d = c.get(f"/tasks/{tid}", headers=st_h).json()
check("posting progress starts the task", d["status"], "IN_PROGRESS")
check("latest progress is reported", d["progress_percent"], 60)
check("assignee may post more", d["can_post_update"], True)
check("assigner may not post", c.get(f"/tasks/{tid}", headers=hod_h).json()["can_post_update"], False)

# ---- validation
check("progress above 100 refused", c.post(url, headers=st_h, data={"note": "x", "progress_percent": "120"}).status_code, 422)
check("non-web link refused", c.post(url, headers=st_h, data={"link": "javascript:alert(1)"}).status_code, 422)
check("disallowed file type refused",
      c.post(url, headers=st_h, files=[("files", ("run.exe", b"MZ...", "application/octet-stream"))]).status_code, 400)
check("file over 5 MB refused",
      c.post(url, headers=st_h, files=[("files", ("big.pdf", b"0" * (5 * 1024 * 1024 + 1), "application/pdf"))]).status_code, 413)
check("more than 5 files refused",
      c.post(url, headers=st_h, files=[("files", (f"f{i}.txt", b"hi", "text/plain")) for i in range(6)]).status_code, 400)

# ---- proof file and link
pdf = b"%PDF-1.4 proof"
r = c.post(url, headers=st_h, data={"note": "All sheets uploaded", "progress_percent": "100", "link": "https://drive.example.com/folder"},
           files=[("files", ("C:\\Users\\me\\attendance sheet.pdf", pdf, "text/html"))])
check("update with proof accepted", r.status_code, 201)
att = r.json()["attachments"][0]
check("file name has no folder path", att["filename"], "attendance sheet.pdf")
check("type comes from the extension, not the upload", att["content_type"], "application/pdf")

dl = c.get(f"/tasks/{tid}/attachments/{att['id']}", headers=hod_h)
check("assigner can download proof", dl.status_code, 200)
check("downloaded bytes match", dl.content, pdf)
check("download is sent as an attachment", dl.headers["content-disposition"].startswith("attachment"), True)
check("director (above) can download", c.get(f"/tasks/{tid}/attachments/{att['id']}", headers=dir_h).status_code, 200)
check("unrelated staff cannot download", c.get(f"/tasks/{tid}/attachments/{att['id']}", headers=other_h).status_code, 404)

d = c.get(f"/tasks/{tid}", headers=hod_h).json()
check("reviewer sees every update", len(d["updates"]), 2)
check("reviewer sees the link", d["updates"][-1]["link"], "https://drive.example.com/folder")

# ---- after submitting, no more updates until it is sent back
c.patch(f"/tasks/{tid}/status", headers=st_h, json={"new_status": "SUBMITTED"})
check("no updates once submitted", c.post(url, headers=st_h, data={"note": "late"}).status_code, 400)
c.patch(f"/tasks/{tid}/status", headers=hod_h, json={"new_status": "IN_PROGRESS"})
check("updates allowed again after rework", c.post(url, headers=st_h, data={"note": "Fixed section B"}).status_code, 201)

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
