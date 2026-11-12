"""Synthetic data generator for the AI-Based Task Tracking and Accountability System.

Builds a made-up institution (Director > Principal > HoDs > Staff) and about six months of
task history, then writes it into the same tables the real app uses. Module 4 (metrics,
risk model, anomaly detection, summaries) is developed and evaluated on this data.

USAGE (run from the backend folder, with the venv's Python):
    python generate_data.py --dry-run      build it in memory and print the report; writes nothing
    python generate_data.py                write it to the database (stops if synthetic data exists)
    python generate_data.py --reset        delete the previous synthetic data, then write fresh data
Options: --seed 7   --tasks 4000

Every synthetic user has the email  <something>@synthetic-college.com  and the password below,
so you can log in as any of them. Your own test users are never touched.

HOW A TASK'S OUTCOME IS DECIDED
Each person has a hidden 'lateness tendency' (reliable / average / unreliable). For every task
the chance of being late is built from that tendency plus: task priority, category, how long
the person had, how many tasks they already had open, whether it falls in an exam period, and
random noise. A dice roll then decides late or on time, and consistent timestamps are made up.
The noise is deliberate: if lateness were a clean function of a few columns, any model would
score ~100% and the result would mean nothing.
"""
import argparse
import json
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta

sys.path.insert(0, ".")

# =====================================================================
# SETTINGS - change these, re-run with --reset, and the whole dataset changes
# =====================================================================
SEED = 42
END_DATE = date(2026, 10, 31)          # "today" inside the synthetic world
DAYS = 180                             # how far back the history goes
N_TASKS = 3000

DEPARTMENTS = [("Computer Science", "cs"), ("Mathematics", "ma"), ("Physics", "ph"),
               ("Commerce", "co"), ("English", "en")]
STAFF_PER_DEPT = 7

PASSWORD = "synthetic123"
DOMAIN = "synthetic-college.com"      # must look like a real address: the login rejects reserved names such as .local

# Lateness tendency by type: (share of people, average log-odds of being late, spread between people)
#   -2.2 ~ 10% late    -0.85 ~ 30% late    +0.4 ~ 60% late
TYPES = {
    "reliable":   (0.50, -2.2, 0.35),
    "average":    (0.35, -0.85, 0.35),
    "unreliable": (0.15, 0.40, 0.35),
}
N_DECLINING, DECLINE_DAYS, DECLINE_SHIFT = 3, 30, 2.8     # reliable staff who slip on work due in the last month
N_IMPROVING, IMPROVE_DAYS, IMPROVE_SHIFT = 2, 45, -1.5    # unreliable staff who recover

# Exam / admission periods: more tasks arrive and they are more often late
BUSY_WINDOWS = [(date(2026, 6, 15), date(2026, 7, 10)), (date(2026, 9, 20), date(2026, 10, 15))]
BUSY_RATE_MULT = 1.8
BUSY_LATE_SHIFT = 0.5

PRIORITY_SHARE = {"HIGH": 0.20, "MEDIUM": 0.50, "LOW": 0.30}
PRIORITY_SHIFT = {"HIGH": -0.5, "MEDIUM": 0.0, "LOW": 0.4}          # urgent work gets done sooner
LEAD_DAYS = {"HIGH": (2, 7), "MEDIUM": (5, 14), "LOW": (10, 30)}    # time given to do it
CATEGORY_SHARE = {"TEACHING": 0.25, "ADMIN": 0.25, "GRADING": 0.20, "RESEARCH": 0.15, "COMPLIANCE": 0.10, "OTHER": 0.05}
CATEGORY_SHIFT = {"COMPLIANCE": 0.4, "GRADING": 0.15}
WORKLOAD_SHIFT = 0.12                  # extra log-odds per open task above 3 (max 6 counted)
SHORT_LEAD_SHIFT, LONG_LEAD_SHIFT = 0.5, -0.3     # under 3 days / over 14 days
TASK_NOISE_SD = 0.5
INTERCEPT_SHIFT = -0.8                 # calibrated so the overall late rate is about 25% and the types land near 10% / 30% / 60%
LATE_MEAN_HOURS = 20                   # how late a late task typically is
REWORK_RATE = 0.06                     # share of submitted tasks sent back once

ASSIGNEE_SHARE = {"STAFF": 0.80, "HOD": 0.17, "PRINCIPAL": 0.03}

FIRST = ["Aarav", "Ananya", "Vikram", "Priya", "Rohan", "Kavya", "Arjun", "Meera", "Karthik", "Divya", "Rahul",
         "Sneha", "Aditya", "Pooja", "Suresh", "Lakshmi", "Manoj", "Deepa", "Naveen", "Shruti", "Ganesh", "Ritu",
         "Harish", "Nisha", "Prakash", "Swathi", "Mahesh", "Anjali", "Ramesh", "Bhavana", "Sanjay", "Tanvi"]
LAST = ["Rao", "Nair", "Sharma", "Iyer", "Patel", "Reddy", "Menon", "Gowda", "Kulkarni", "Bhat", "Shetty", "Joshi",
        "Hegde", "Kamath", "Pillai", "Naik", "Desai", "Murthy", "Acharya", "Singh"]

TITLES = {
    "TEACHING":   ["Prepare lesson plan for {c}", "Update course file for {c}", "Conduct remedial class for {c}", "Set question bank for {c}"],
    "ADMIN":      ["Submit department attendance report", "Update stock register", "Coordinate timetable changes", "Collect fee defaulter list"],
    "GRADING":    ["Submit internal marks for {c}", "Evaluate assignment scripts for {c}", "Verify marks entry for {c}", "Prepare result sheet for {c}"],
    "RESEARCH":   ["Submit research progress note", "Update publication list", "Review paper draft", "Prepare lab project proposal"],
    "COMPLIANCE": ["Upload NAAC criterion data", "Submit AICTE compliance form", "Update faculty profile records", "Prepare audit documents"],
    "OTHER":      ["Arrange seminar hall booking", "Coordinate guest lecture", "Prepare event feedback summary"],
}
COURSES = ["CS101", "CS204", "CS301", "MA102", "MA210", "PH105", "CO203", "EN110", "CS402", "MA305"]

END_TS = datetime.combine(END_DATE, time(23, 59))
START_DATE = END_DATE - timedelta(days=DAYS)


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


class Person:
    def __init__(self, role, name, email, dept=None, boss=None):
        self.role, self.name, self.email, self.dept, self.boss = role, name, email, dept, boss
        self.id = None
        self.kind = None          # reliable / average / unreliable
        self.base = 0.0           # personal log-odds of being late
        self.declining = False
        self.improving = False

    def chain_above(self):
        out, p = [], self.boss
        while p is not None:
            out.append(p)
            p = p.boss
        return out


def is_busy(d):
    return any(a <= d <= b for a, b in BUSY_WINDOWS)


# =====================================================================
# Build the people
# =====================================================================
def build_people(rng):
    names = [f"{f} {l}" for f in FIRST for l in LAST]
    rng.shuffle(names)
    nxt = iter(names)
    director = Person("DIRECTOR", "Dr. " + next(nxt), f"director@{DOMAIN}")
    principal = Person("PRINCIPAL", "Dr. " + next(nxt), f"principal@{DOMAIN}", boss=director)
    hods, staff, depts = [], [], {}
    for dname, code in DEPARTMENTS:
        depts[code] = dname
        hod = Person("HOD", "Prof. " + next(nxt), f"hod.{code}@{DOMAIN}", dept=dname, boss=principal)
        hods.append(hod)
        for i in range(1, STAFF_PER_DEPT + 1):
            staff.append(Person("STAFF", next(nxt), f"staff.{code}{i}@{DOMAIN}", dept=dname, boss=hod))

    def assign_types(group):
        shuffled = group[:]
        rng.shuffle(shuffled)
        n = len(shuffled)
        counts = {k: round(v[0] * n) for k, v in TYPES.items()}
        counts["reliable"] += n - sum(counts.values())      # fix rounding
        i = 0
        for kind, cnt in counts.items():
            for p in shuffled[i:i + cnt]:
                p.kind = kind
            i += cnt

    assign_types(staff)
    assign_types(hods)
    principal.kind = "reliable"
    for p in staff + hods + [principal]:
        _, mean, sd = TYPES[p.kind]
        p.base = rng.gauss(mean, sd)
    reliable_staff = [p for p in staff if p.kind == "reliable"]
    unreliable_staff = [p for p in staff if p.kind == "unreliable"]
    for p in rng.sample(reliable_staff, min(N_DECLINING, len(reliable_staff))):
        p.declining = True
    for p in rng.sample(unreliable_staff, min(N_IMPROVING, len(unreliable_staff))):
        p.improving = True
    return director, principal, hods, staff


# =====================================================================
# Build the tasks
# =====================================================================
def make_task(rng, created, assignee, assigner, open_ends, threshold):
    priority = rng.choices(list(PRIORITY_SHARE), list(PRIORITY_SHARE.values()))[0]
    category = rng.choices(list(CATEGORY_SHARE), list(CATEGORY_SHARE.values()))[0]
    lo, hi = LEAD_DAYS[priority]
    lead_days = rng.uniform(lo, hi)

    deadline = datetime.combine((created + timedelta(days=lead_days)).date(), time(11, 30))
    if deadline.weekday() == 6:
        deadline += timedelta(days=1)
    if deadline <= created + timedelta(hours=4):
        deadline += timedelta(days=1)
    lead_days = (deadline - created).total_seconds() / 86400

    busy = is_busy(created.date())
    n_open = sum(1 for end in open_ends[assignee.id] if end > created)

    logit = assignee.base + INTERCEPT_SHIFT + PRIORITY_SHIFT[priority] + CATEGORY_SHIFT.get(category, 0.0)
    logit += WORKLOAD_SHIFT * min(max(n_open - 3, 0), 6)
    logit += BUSY_LATE_SHIFT if busy else 0.0
    logit += SHORT_LEAD_SHIFT if lead_days < 3 else (LONG_LEAD_SHIFT if lead_days > 14 else 0.0)
    due_in_last = (END_TS - deadline).total_seconds() / 86400      # judged by DEADLINE: that is when lateness shows up
    if assignee.declining and due_in_last <= DECLINE_DAYS:
        logit += DECLINE_SHIFT
    if assignee.improving and due_in_last <= IMPROVE_DAYS:
        logit += IMPROVE_SHIFT
    logit += rng.gauss(0, TASK_NOISE_SD)
    wants_late = rng.random() < sigmoid(logit)

    # --- timestamps that hang together
    frac = rng.uniform(0.1, 0.6) if wants_late else rng.uniform(0.0, 0.4)
    start = max(created + (deadline - created) * frac, created + timedelta(minutes=20))
    if wants_late:
        submit = deadline + timedelta(hours=min(1 + rng.expovariate(1 / (LATE_MEAN_HOURS - 1)), 14 * 24))
    else:
        submit = start + (deadline - start) * rng.uniform(0.3, 0.95)
    if submit > END_TS and deadline < END_TS:       # the world ends "now": past-deadline work is finished by then
        submit = deadline + (END_TS - deadline) * rng.uniform(0.2, 0.9)

    # who reviews: usually the assigner, sometimes someone above them
    reviewer = assigner if (rng.random() < 0.85 or assigner.boss is None) else assigner.boss

    events = [("ASSIGNED", created, assigner), ("IN_PROGRESS", start, assignee), ("SUBMITTED", submit, assignee)]
    final_submit = submit
    reworked = False
    if rng.random() < REWORK_RATE:
        sb = submit + timedelta(hours=rng.uniform(2, 48))
        s2 = sb + timedelta(hours=rng.uniform(4, 72))
        if s2 <= END_TS - timedelta(days=1):
            events += [("IN_PROGRESS", sb, reviewer), ("SUBMITTED", s2, assignee)]
            final_submit, reworked = s2, True
    verified = final_submit + timedelta(hours=rng.uniform(2, 72))
    events.append(("VERIFIED", verified, reviewer))
    if rng.random() < 0.8:
        events.append(("CLOSED", verified + timedelta(hours=rng.uniform(1, 48)), reviewer))

    kept, last = [], None
    for st, ts, who in events:                      # nothing may happen after "now"
        if ts > END_TS:
            break
        if last is not None and ts <= last:
            ts = last + timedelta(minutes=1)
        kept.append((st, ts, who))
        last = ts

    completed_at = None
    for st, ts, who in kept:
        if st == "SUBMITTED":
            completed_at = ts
        elif st == "IN_PROGRESS" and completed_at is not None:
            completed_at = None

    # --- escalations, using exactly the Module 3 rules
    escs = []
    chain = assignee.chain_above()
    intervals, open_from = [], created
    for st, ts, who in kept:
        if st == "SUBMITTED" and open_from is not None:
            intervals.append((open_from, ts))
            open_from = None
        elif st == "IN_PROGRESS" and open_from is None:
            open_from = ts
    if open_from is not None:
        intervals.append((open_from, END_TS + timedelta(days=3650)))   # still open: nothing to resolve yet
    for idx, (o_start, o_end) in enumerate(intervals):
        ref = deadline if idx == 0 else max(deadline, o_start)
        for k, target in enumerate(chain, start=1):
            t = ref + k * threshold
            if t >= o_end or t > END_TS:
                break
            resolved = o_end if o_end <= END_TS else None
            escs.append({"to": target, "at": t, "days": max(0, (t - deadline).days), "resolved": resolved})

    final_status = kept[-1][0]
    open_ends[assignee.id].append(final_submit if completed_at else END_TS + timedelta(days=3650))

    course = rng.choice(COURSES)
    title = rng.choice(TITLES[category]).format(c=course)
    return {
        "assignee": assignee, "assigner": assigner, "title": title, "category": category, "priority": priority,
        "created": created, "deadline": deadline, "events": kept, "status": final_status,
        "completed_at": completed_at, "escs": escs, "busy": busy, "n_open": n_open, "reworked": reworked,
        "hours": round(rng.uniform(1, 6) * {"HIGH": 2.0, "MEDIUM": 1.5, "LOW": 1.0}[priority], 2),
    }


def build_tasks(rng, director, principal, hods, staff, n_tasks):
    days = [START_DATE + timedelta(days=i) for i in range(DAYS + 1)]
    weights = [(1.0 if d.weekday() < 5 else (0.25 if d.weekday() == 5 else 0.05)) * (BUSY_RATE_MULT if is_busy(d) else 1.0)
               for d in days]
    created_times = []
    for d in rng.choices(days, weights, k=n_tasks):
        created_times.append(datetime.combine(d, time(rng.randint(4, 11), rng.randint(0, 59))))
    created_times.sort()

    staff_w = {p.id if p.id else id(p): rng.uniform(0.7, 1.3) for p in staff}
    threshold = escalate_after_default()
    open_ends = defaultdict(list)
    records = []
    for created in created_times:
        role = rng.choices(list(ASSIGNEE_SHARE), list(ASSIGNEE_SHARE.values()))[0]
        if role == "STAFF":
            assignee = rng.choices(staff, [staff_w[p.id if p.id else id(p)] for p in staff])[0]
            assigner = rng.choices([assignee.boss, principal, director], [0.80, 0.12, 0.08])[0]
        elif role == "HOD":
            assignee = rng.choice(hods)
            assigner = rng.choices([principal, director], [0.75, 0.25])[0]
        else:
            assignee, assigner = principal, director
        records.append(make_task(rng, created, assignee, assigner, open_ends, threshold))
    return records


def escalate_after_default():
    """Use the same threshold the live escalation engine uses (ESCALATE_AFTER_MINUTES, default 1 day)."""
    from app.services.escalation_service import escalate_after
    return escalate_after()


# =====================================================================
# Report and sanity checks
# =====================================================================
def pct(a, b):
    return f"{100 * a / b:5.1f}%" if b else "   n/a"


def report(records, people):
    done = [r for r in records if r["completed_at"] is not None]
    late = lambda r: r["completed_at"] > r["deadline"]
    print("\n" + "=" * 62 + "\nSYNTHETIC DATA REPORT\n" + "=" * 62)
    print(f"Users: {len(people)}   Tasks: {len(records)}   Period: {START_DATE} to {END_DATE}")
    print("Status:", dict(Counter(r["status"] for r in records)))
    print(f"Tasks with a known outcome (submitted): {len(done)}")
    print(f"OVERALL LATE RATE: {pct(sum(late(r) for r in done), len(done))}   (target 22-32%)")
    print(f"Sent back for rework: {pct(sum(r['reworked'] for r in records), len(records))}")
    print("\nLate rate by reliability type (should be ~10% / ~30% / ~60%):")
    for kind in TYPES:
        sub = [r for r in done if r["assignee"].kind == kind]
        print(f"  {kind:11s} {pct(sum(late(r) for r in sub), len(sub))}   ({len(sub)} tasks)")
    print("\nLate rate by priority:")
    for k in PRIORITY_SHARE:
        sub = [r for r in done if r["priority"] == k]
        print(f"  {k:11s} {pct(sum(late(r) for r in sub), len(sub))}   ({len(sub)} tasks)")
    print("\nLate rate by category:")
    for k in CATEGORY_SHARE:
        sub = [r for r in done if r["category"] == k]
        print(f"  {k:11s} {pct(sum(late(r) for r in sub), len(sub))}   ({len(sub)} tasks)")
    b, n = [r for r in done if r["busy"]], [r for r in done if not r["busy"]]
    print(f"\nExam periods: {pct(sum(late(r) for r in b), len(b))} late over {len(b)} tasks   |   "
          f"normal periods: {pct(sum(late(r) for r in n), len(n))} over {len(n)} tasks")
    by_month = defaultdict(list)
    for r in done:
        by_month[r["created"].strftime("%Y-%m")].append(r)
    print("\nBy month (tasks created / late rate):")
    for m in sorted(by_month):
        print(f"  {m}   {len(by_month[m]):4d}   {pct(sum(late(r) for r in by_month[m]), len(by_month[m]))}")
    wl_b = [("0-2 open", 0, 2), ("3-5 open", 3, 5), ("6+ open", 6, 99)]
    print("\nLate rate by workload (tasks the person already had open when this was assigned):")
    for label, lo, hi in wl_b:
        sub = [r for r in done if lo <= r["n_open"] <= hi]
        print(f"  {label:11s} {pct(sum(late(r) for r in sub), len(sub))}   ({len(sub)} tasks)")
    print("\nPlanted patterns (judged on work DUE in the last 30 days, for testing anomaly detection later):")
    for p in people:
        if p.declining or p.improving:
            win = DECLINE_DAYS if p.declining else IMPROVE_DAYS
            before = [r for r in done if r["assignee"] is p and (END_TS - r["deadline"]).days > win]
            after = [r for r in done if r["assignee"] is p and 0 <= (END_TS - r["deadline"]).days <= win]
            tag = "DECLINING" if p.declining else "IMPROVING"
            print(f"  {tag:9s} {p.email:22s} before {pct(sum(late(r) for r in before), len(before))} ({len(before):3d} tasks)"
                  f"  ->  last {win} days {pct(sum(late(r) for r in after), len(after))} ({len(after):2d} tasks)")
    escs = [e for r in records for e in r["escs"]]
    print(f"\nEscalations: {len(escs)} in total, on {sum(1 for r in records if r['escs'])} tasks "
          f"({pct(sum(1 for r in records if r['escs']), len(records))} of tasks)")
    per_target = Counter(e["to"].role for e in escs)
    print("  sent to:", dict(per_target))
    wl = Counter(r["assignee"].email for r in records)
    print(f"\nTasks per person: min {min(wl.values())}, median {sorted(wl.values())[len(wl) // 2]}, max {max(wl.values())}")
    open_t = [r for r in records if r["status"] in ("ASSIGNED", "IN_PROGRESS")]
    print(f"Still-open tasks: {len(open_t)} (all with future deadlines)")


def sanity_check(records):
    problems = []
    order = ["ASSIGNED", "IN_PROGRESS", "SUBMITTED", "VERIFIED", "CLOSED"]
    for r in records:
        ts = [t for _, t, _ in r["events"]]
        if ts != sorted(ts):
            problems.append(f"events out of order: {r['title']}")
        if any(t > END_TS for t in ts):
            problems.append(f"event in the future: {r['title']}")
        if r["status"] in ("ASSIGNED", "IN_PROGRESS") and r["deadline"] < END_TS:
            problems.append(f"open but already overdue (the live scheduler would escalate it): {r['title']}")
        if r["events"][0][0] != "ASSIGNED" or r["events"][0][1] != r["created"]:
            problems.append(f"bad first event: {r['title']}")
        if r["deadline"] <= r["created"]:
            problems.append(f"deadline before creation: {r['title']}")
        for e in r["escs"]:
            if e["resolved"] is not None and e["resolved"] < e["at"]:
                problems.append(f"escalation resolved before it happened: {r['title']}")
    return problems


# =====================================================================
# Database
# =====================================================================
def write_to_db(records, director, principal, hods, staff):
    import uuid as uuidlib
    from app.database import SessionLocal
    from app.models import Department, Escalation, Task, TaskStatusLog, User
    from app.services.auth_service import hash_password

    rng = random.Random(SEED + 1)
    new_id = lambda: uuidlib.UUID(int=rng.getrandbits(128), version=4)
    db = SessionLocal()
    try:
        pw = hash_password(PASSWORD)
        dept_ids = {}
        for dname, _ in DEPARTMENTS:
            d = db.query(Department).filter(Department.name == dname).first()
            if d is None:
                d = Department(name=dname)
                db.add(d)
                db.flush()
            dept_ids[dname] = d.id

        everyone = [director, principal] + hods + staff
        for level in ([director], [principal], hods, staff):          # bosses first, so reports_to always exists
            for p in level:
                p.id = new_id()
                db.add(User(id=p.id, name=p.name, email=p.email, password_hash=pw, role=p.role,
                            department_id=dept_ids.get(p.dept), reports_to=p.boss.id if p.boss else None,
                            date_joined=START_DATE - timedelta(days=rng.randint(30, 700))))
            db.flush()

        logs, escs, task_rows = [], [], []
        for r in records:
            tid = new_id()
            task_rows.append(Task(
                id=tid, title=r["title"], description=None, category=r["category"], priority=r["priority"],
                estimated_hours=r["hours"], deadline=r["deadline"], created_at=r["created"], assigned_at=r["created"],
                completed_at=r["completed_at"], assigner_id=r["assigner"].id, assignee_id=r["assignee"].id,
                department_id=dept_ids.get(r["assignee"].dept), status=r["status"]))
            prev = None
            for st, ts, who in r["events"]:
                logs.append(TaskStatusLog(id=new_id(), task_id=tid, old_status=prev, new_status=st,
                                          changed_by=who.id, changed_at=ts))
                prev = st
            for e in r["escs"]:
                escs.append(Escalation(id=new_id(), task_id=tid, escalated_to=e["to"].id, delay_days=e["days"],
                                       escalated_at=e["at"], resolved_at=e["resolved"],
                                       resolution_note="Task moved to SUBMITTED" if e["resolved"] else None))
        db.add_all(task_rows)
        db.flush()
        db.add_all(logs)
        db.add_all(escs)
        db.commit()
        return len(everyone), len(task_rows), len(logs), len(escs)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def synthetic_user_ids(db):
    from app.models import User
    return [u.id for u in db.query(User).filter(User.email.like(f"%@{DOMAIN}")).all()]


def reset_db():
    from sqlalchemy import bindparam, or_, text
    from app.database import SessionLocal
    from app.models import Task, User
    db = SessionLocal()
    try:
        ids = synthetic_user_ids(db)
        if not ids:
            return 0
        # deleting tasks cascades to their logs, escalations, attachments, predictions (ON DELETE CASCADE)
        db.query(Task).filter(or_(Task.assigner_id.in_(ids), Task.assignee_id.in_(ids))).delete(synchronize_session=False)
        for table, col in [("productivity_metrics", "user_id"), ("ai_summaries", "user_id"),
                           ("calendar_sync", "user_id"), ("google_oauth_tokens", "user_id"),
                           ("task_status_log", "changed_by"), ("task_attachments", "user_id"),
                           ("task_updates", "author_id")]:
            db.execute(text(f"DELETE FROM {table} WHERE {col} IN :ids").bindparams(bindparam("ids", expanding=True)), {"ids": ids})
        db.query(User).filter(User.id.in_(ids)).update({"reports_to": None}, synchronize_session=False)
        db.query(User).filter(User.id.in_(ids)).delete(synchronize_session=False)
        db.commit()
        return len(ids)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def write_ground_truth(people, records, path="synthetic_ground_truth.json"):
    done = [r for r in records if r["completed_at"] is not None]
    data = {
        "seed": SEED, "end_date": str(END_DATE), "days": DAYS, "tasks": len(records),
        "password_for_all_synthetic_users": PASSWORD,
        "overall_late_rate": round(sum(r["completed_at"] > r["deadline"] for r in done) / len(done), 4),
        "people": [{"email": p.email, "role": p.role, "department": p.dept, "reliability_type": p.kind,
                    "personal_log_odds_late": round(p.base, 3), "declining_recently": p.declining,
                    "improving_recently": p.improving} for p in people],
        "note": "This file is the answer key for the data: use it to check that anomaly detection finds the planted people.",
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


def main():
    global SEED, N_TASKS
    ap = argparse.ArgumentParser(description="Generate synthetic institution data")
    ap.add_argument("--dry-run", action="store_true", help="build and report, but write nothing")
    ap.add_argument("--reset", action="store_true", help="delete earlier synthetic data first")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--tasks", type=int, default=N_TASKS)
    args = ap.parse_args()
    SEED, N_TASKS = args.seed, args.tasks

    rng = random.Random(SEED)
    director, principal, hods, staff = build_people(rng)
    for i, p in enumerate([director, principal] + hods + staff):
        p.id = i + 1                                   # temporary ids so the weights can be keyed; replaced on insert
    records = build_tasks(rng, director, principal, hods, staff, N_TASKS)
    people = [director, principal] + hods + staff

    report(records, people)
    problems = sanity_check(records)
    print("\nSANITY CHECKS:", "all passed" if not problems else f"{len(problems)} PROBLEM(S)")
    for p in problems[:10]:
        print("  -", p)
    if problems:
        sys.exit(1)
    if args.dry_run:
        print("\nDry run: nothing was written to the database.")
        return

    from app.database import SessionLocal
    db = SessionLocal()
    existing = len(synthetic_user_ids(db))
    db.close()
    if existing and not args.reset:
        print(f"\nSynthetic data already exists ({existing} users). Run again with --reset to replace it.")
        sys.exit(1)
    if existing:
        print(f"\nRemoving {reset_db()} earlier synthetic users and their tasks ...")
    u, t, l, e = write_to_db(records, director, principal, hods, staff)
    path = write_ground_truth(people, records)
    print(f"\nWritten: {u} users, {t} tasks, {l} status-log rows, {e} escalations.")
    print(f"Answer key saved to {path}")
    print(f"Log in as any synthetic user, e.g. hod.cs@{DOMAIN} / director@{DOMAIN}, password: {PASSWORD}")


if __name__ == "__main__":
    main()
