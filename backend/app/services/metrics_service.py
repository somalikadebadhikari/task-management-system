"""Productivity metrics, the weighted score and the rule-based flags (Module 4, step 1).

Everything here is plain arithmetic on the tasks table. The AI summary, the risk model and the
anomaly detector all read these numbers, so they are defined in ONE place.

DEFINITIONS (a "period" is a date window; a task belongs to the period its DEADLINE falls in)
  due task        deadline inside the period AND deadline <= as_of  (work whose outcome is already known)
  on time         completed_at <= deadline
  late            completed after the deadline, or still not completed although the deadline has passed
  completion rate tasks completed / due tasks
  on-time rate    on-time tasks / due tasks            (overdue-and-open counts as late)
  avg delay       mean hours past the deadline over tasks that finished late
  workload        tasks open (not yet submitted) at as_of, whatever their deadline
  escalation rate due tasks that were escalated / due tasks

PRODUCTIVITY SCORE (0-100)
  positive = 0.40 * on_time + 0.30 * priority_weighted_on_time + 0.30 * completion
  penalty  = 0.50 * min(escalation_rate / 0.30, 1) + 0.50 * min(avg_delay_hours / 72, 1)
  score    = 100 * (positive - 0.20 * penalty), clipped to 0..100
  priority_weighted_on_time counts a HIGH task 3x, MEDIUM 2x, LOW 1x, so missing an important
  task hurts more than missing a minor one. The weights are constants below: change them there.
"""
import os
from datetime import date, datetime, time, timedelta
from typing import Dict, Iterable, List, Optional

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.task import utcnow

# ---- tunable constants -------------------------------------------------------------------------
W_ON_TIME, W_PRIORITY, W_COMPLETION = 0.40, 0.30, 0.30
PENALTY_WEIGHT = 0.20
ESC_RATE_CAP = 0.30          # an escalation rate at or above this gives the full escalation penalty
DELAY_CAP_HOURS = 72         # an average delay at or above this gives the full delay penalty
PRIORITY_WEIGHT = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}

# flags / matrix thresholds
TIMELY_ON_TIME = 0.75
LOW_ESCALATION = 0.10
HIGH_PERFORMER_ON_TIME = 0.90
AT_RISK_ON_TIME = 0.60
OVERLOAD_OPEN_TASKS = 8
MIN_TASKS_FOR_FLAG = 5       # with fewer due tasks the numbers are too thin to label anyone


def as_of_now() -> datetime:
    """'Now' for metrics. Set METRICS_AS_OF=2026-10-31 to freeze the clock at the end of the synthetic
    data (otherwise every open synthetic task would look overdue as real time moves on)."""
    pinned = os.getenv("METRICS_AS_OF", "").strip()
    if pinned:
        return datetime.combine(date.fromisoformat(pinned), time(23, 59))
    return utcnow()


def period_bounds(days: int, as_of: datetime, offset: int = 0):
    """(start, end) datetimes for the `days`-long window that ends `offset` days before as_of."""
    end = as_of - timedelta(days=offset)
    return end - timedelta(days=days), end


# ---- loading -----------------------------------------------------------------------------------
def load_tasks(db: Session, user_ids: Optional[Iterable] = None, since: Optional[datetime] = None,
               until: Optional[datetime] = None) -> pd.DataFrame:
    """Tasks (with a count of escalations each) as a DataFrame, optionally limited to some assignees
    and to a deadline window."""
    sql = """
        SELECT t.id::text AS id, t.assignee_id::text AS user_id, t.department_id::text AS department_id,
               t.priority, t.category, t.deadline, t.assigned_at, t.completed_at, t.status,
               COALESCE(e.n, 0) AS escalations
        FROM tasks t
        LEFT JOIN (SELECT task_id, COUNT(*) AS n FROM escalations GROUP BY task_id) e ON e.task_id = t.id
        WHERE 1=1"""
    params: Dict = {}
    if user_ids is not None:
        ids = [str(i) for i in user_ids]
        if not ids:
            return _empty_frame()
        sql += " AND t.assignee_id::text = ANY(:ids)"
        params["ids"] = ids
    if since is not None:
        sql += " AND t.deadline >= :since"
        params["since"] = since
    if until is not None:
        sql += " AND t.deadline < :until"
        params["until"] = until
    rows = db.execute(text(sql), params).mappings().all()
    if not rows:
        return _empty_frame()
    df = pd.DataFrame(rows)
    for c in ("deadline", "assigned_at", "completed_at"):
        df[c] = pd.to_datetime(df[c])
    return df


def _empty_frame() -> pd.DataFrame:
    cols = ["id", "user_id", "department_id", "priority", "category", "deadline", "assigned_at",
            "completed_at", "status", "escalations"]
    return pd.DataFrame({c: pd.Series(dtype="object") for c in cols})


# ---- the metrics -------------------------------------------------------------------------------
def compute_metrics(tasks: pd.DataFrame, start: datetime, end: datetime, as_of: datetime) -> dict:
    """Metrics for ONE group of tasks (a person, a department or the whole institution) over one period."""
    open_now = tasks[tasks["completed_at"].isna()] if len(tasks) else tasks
    workload = int(len(open_now))

    if len(tasks):
        due = tasks[(tasks["deadline"] >= start) & (tasks["deadline"] < end) & (tasks["deadline"] <= as_of)]
    else:
        due = tasks
    n = int(len(due))
    if n == 0:
        return {"due_tasks": 0, "completed": 0, "completion_rate": None, "on_time_rate": None,
                "priority_weighted_on_time": None, "avg_delay_hours": None, "late_tasks": 0,
                "overdue_open": 0, "escalated_tasks": 0, "escalation_rate": None, "workload": workload,
                "score": None}

    done = due["completed_at"].notna()
    on_time = done & (due["completed_at"] <= due["deadline"])
    late = ~on_time
    late_done = done & late
    delay_hours = (due.loc[late_done, "completed_at"] - due.loc[late_done, "deadline"]).dt.total_seconds() / 3600
    avg_delay = float(delay_hours.mean()) if len(delay_hours) else 0.0

    w = due["priority"].map(PRIORITY_WEIGHT).fillna(1)
    pw_on_time = float((w * on_time).sum() / w.sum())
    esc_tasks = int((due["escalations"] > 0).sum())

    m = {
        "due_tasks": n,
        "completed": int(done.sum()),
        "completion_rate": float(done.mean()),
        "on_time_rate": float(on_time.mean()),
        "priority_weighted_on_time": pw_on_time,
        "avg_delay_hours": avg_delay,
        "late_tasks": int(late.sum()),
        "overdue_open": int((~done).sum()),
        "escalated_tasks": esc_tasks,
        "escalation_rate": esc_tasks / n,
        "workload": workload,
    }
    m["score"] = productivity_score(m)
    return m


def productivity_score(m: dict) -> Optional[float]:
    if m.get("on_time_rate") is None:
        return None
    positive = (W_ON_TIME * m["on_time_rate"] + W_PRIORITY * m["priority_weighted_on_time"]
                + W_COMPLETION * m["completion_rate"])
    penalty = (0.5 * min(m["escalation_rate"] / ESC_RATE_CAP, 1)
               + 0.5 * min(m["avg_delay_hours"] / DELAY_CAP_HOURS, 1))
    return round(max(0.0, min(100.0, 100 * (positive - PENALTY_WEIGHT * penalty))), 1)


# ---- labels ------------------------------------------------------------------------------------
def quadrant(m: dict) -> Optional[str]:
    """Timeliness x Escalation matrix (FR4.3).

    The brief says Completion x Escalation, but in practice almost every task is eventually completed
    (100% on the synthetic data), so a completion axis cannot separate anyone. Timeliness (on-time rate)
    carries the real signal, so it is used on that axis instead."""
    if m.get("on_time_rate") is None or m["due_tasks"] < MIN_TASKS_FOR_FLAG:
        return None
    timely = m["on_time_rate"] >= TIMELY_ON_TIME
    low_e = m["escalation_rate"] <= LOW_ESCALATION
    if timely and low_e:
        return "RELIABLE"
    if timely and not low_e:
        return "WATCH"               # mostly on time, but needed chasing more than usual
    if not timely and low_e:
        return "SLOW"                # often late, yet rarely escalated
    return "AT_RISK"                 # often late AND escalated


def flags(m: dict, previous: Optional[dict] = None) -> List[str]:
    """Plain-language flags a manager can act on. Every flag is a visible rule, never a black box."""
    out: List[str] = []
    if m.get("on_time_rate") is not None and m["due_tasks"] >= MIN_TASKS_FOR_FLAG:
        if m["on_time_rate"] >= HIGH_PERFORMER_ON_TIME and m["escalation_rate"] <= LOW_ESCALATION:
            out.append("HIGH_PERFORMER")
        if m["on_time_rate"] < AT_RISK_ON_TIME:
            out.append("AT_RISK")
    if m.get("workload", 0) >= OVERLOAD_OPEN_TASKS:
        out.append("OVERLOADED")
    if previous and previous.get("on_time_rate") is not None and m.get("on_time_rate") is not None \
            and m["due_tasks"] >= MIN_TASKS_FOR_FLAG and previous["due_tasks"] >= MIN_TASKS_FOR_FLAG:
        drop = previous["on_time_rate"] - m["on_time_rate"]
        if drop >= 0.20:
            out.append("DECLINING")
        elif drop <= -0.20:
            out.append("IMPROVING")
    return out


def trend(current: dict, previous: dict) -> dict:
    """Code decides the direction, so the AI never has to."""
    c, p = current.get("on_time_rate"), previous.get("on_time_rate")
    if c is None or p is None:
        return {"direction": "unknown", "from": p, "to": c, "change_points": None}
    delta = round((c - p) * 100)
    direction = "up" if delta >= 3 else "down" if delta <= -3 else "flat"
    return {"direction": direction, "from": p, "to": c, "change_points": delta}


# ---- per-person / per-department tables --------------------------------------------------------
def people_table(db: Session, user_ids: List, days: int = 30, as_of: Optional[datetime] = None) -> List[dict]:
    """One row per person: this period, the period before it, trend, quadrant and flags."""
    as_of = as_of or as_of_now()
    cur_s, cur_e = period_bounds(days, as_of)
    prev_s, prev_e = period_bounds(days, as_of, offset=days)
    df = load_tasks(db, user_ids)
    users = {str(r["id"]): r for r in db.execute(text(
        "SELECT u.id, u.name, u.email, u.role, d.name AS department FROM users u "
        "LEFT JOIN departments d ON d.id = u.department_id WHERE u.id::text = ANY(:ids)"),
        {"ids": [str(i) for i in user_ids]}).mappings().all()}
    rows = []
    for uid, info in users.items():
        mine = df[df["user_id"] == uid] if len(df) else df
        cur = compute_metrics(mine, cur_s, cur_e, as_of)
        prev = compute_metrics(mine, prev_s, prev_e, as_of)
        rows.append({"user_id": uid, "name": info["name"], "email": info["email"], "role": info["role"],
                     "department": info["department"], "current": cur, "previous": prev,
                     "trend": trend(cur, prev), "quadrant": quadrant(cur), "flags": flags(cur, prev)})
    rows.sort(key=lambda r: (r["current"]["score"] is None, r["current"]["score"] if r["current"]["score"] is not None else 0))
    return rows


def departments_table(db: Session, user_ids: List, days: int = 30, as_of: Optional[datetime] = None) -> List[dict]:
    """Department roll-ups, computed from the underlying tasks (NOT by averaging people's averages)."""
    as_of = as_of or as_of_now()
    cur_s, cur_e = period_bounds(days, as_of)
    prev_s, prev_e = period_bounds(days, as_of, offset=days)
    df = load_tasks(db, user_ids)
    names = {str(r[0]): r[1] for r in db.execute(text("SELECT id, name FROM departments")).all()}
    out = []
    if not len(df):
        return out
    # Tasks given to people outside any department (e.g. the Principal) must not vanish from the roll-up
    df = df.assign(department_id=df["department_id"].fillna("none"))
    names["none"] = "No department (institution level)"
    for dep_id, grp in df.groupby("department_id"):
        cur = compute_metrics(grp, cur_s, cur_e, as_of)
        prev = compute_metrics(grp, prev_s, prev_e, as_of)
        out.append({"department_id": dep_id, "department": names.get(dep_id, "Unassigned"),
                    "current": cur, "previous": prev, "trend": trend(cur, prev),
                    "quadrant": quadrant(cur), "flags": flags(cur, prev)})
    out.sort(key=lambda r: (r["current"]["score"] is None, -(r["current"]["score"] or 0)))
    return out


def scope_metrics(db: Session, user_ids: List, days: int = 30, as_of: Optional[datetime] = None) -> dict:
    """Metrics for everyone in `user_ids` taken together (the headline numbers)."""
    as_of = as_of or as_of_now()
    cur_s, cur_e = period_bounds(days, as_of)
    prev_s, prev_e = period_bounds(days, as_of, offset=days)
    df = load_tasks(db, user_ids)
    cur = compute_metrics(df, cur_s, cur_e, as_of)
    prev = compute_metrics(df, prev_s, prev_e, as_of)
    return {"current": cur, "previous": prev, "trend": trend(cur, prev),
            "period": {"start": cur_s.date().isoformat(), "end": cur_e.date().isoformat(), "days": days}}
