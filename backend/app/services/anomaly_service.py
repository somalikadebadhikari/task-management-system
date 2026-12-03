"""Anomaly detection (Module 4, step 4): who is behaving differently from their OWN normal?

METHOD (a one-sided z-test on the on-time rate, against the person's own baseline)
  current window   tasks due in the last `days` days (default 30)
  baseline         tasks due in the `baseline_days` (default 120) before that window
  expected rate    baseline on-time rate + the institution-wide change between baseline and current.
                   The second part matters: in a busy exam period EVERYONE slows down, and that is not
                   an anomaly in any one person. Only movement beyond the institution's is flagged.
  z                (current rate - expected rate) / sqrt(expected * (1 - expected) / n_current)
  DROP  if z <= -Z_FLAG   RISE if z >= +Z_FLAG        (Z_FLAG = 2.5, chosen in advance, not tuned)
A person needs at least MIN_CURRENT tasks in the window and MIN_BASELINE in the baseline, otherwise
there is too little evidence and nobody is flagged.
"""
import math
from datetime import datetime, timedelta
from typing import List, Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.services import metrics_service as ms

Z_FLAG = 2.5
MIN_CURRENT = 5
MIN_BASELINE = 15
RATE_CLIP = (0.05, 0.95)


def _counts(df: pd.DataFrame, start: datetime, end: datetime, as_of: datetime):
    if not len(df):
        return 0, 0
    d = df[(df["deadline"] >= start) & (df["deadline"] < end) & (df["deadline"] <= as_of)]
    ok = d["completed_at"].notna() & (d["completed_at"] <= d["deadline"])
    return int(len(d)), int(ok.sum())


def _assess(group: pd.DataFrame, win, base, inst_shift: float, as_of: datetime) -> Optional[dict]:
    n_c, k_c = _counts(group, win[0], win[1], as_of)
    n_b, k_b = _counts(group, base[0], base[1], as_of)
    if n_c < MIN_CURRENT or n_b < MIN_BASELINE:
        return None
    p_c, p_b = k_c / n_c, k_b / n_b
    expected = min(max(p_b + inst_shift, RATE_CLIP[0]), RATE_CLIP[1])
    z = (p_c - expected) / math.sqrt(expected * (1 - expected) / n_c)
    status = "DROP" if z <= -Z_FLAG else "RISE" if z >= Z_FLAG else "NORMAL"
    return {"current_rate": round(p_c, 3), "current_tasks": n_c, "baseline_rate": round(p_b, 3), "baseline_tasks": n_b,
            "institution_shift_points": round(inst_shift * 100), "expected_rate": round(expected, 3),
            "z": round(z, 2), "status": status}


def _sentence(name: str, a: dict) -> str:
    s = (f"{name}: on-time rate {round(a['current_rate'] * 100)}% over {a['current_tasks']} tasks, against "
         f"{round(a['baseline_rate'] * 100)}% over {a['baseline_tasks']} tasks before")
    sh = a["institution_shift_points"]
    if abs(sh) >= 3:
        s += f"; the institution as a whole moved {sh:+d} points"
    return s + "."


def detect(db: Session, user_ids: List, days: int = 30, baseline_days: int = 120, as_of: Optional[datetime] = None,
           include_departments: bool = False, universe_ids: Optional[List] = None) -> dict:
    """Flags for the people in `user_ids`. `universe_ids` (default: all users) defines 'the institution'."""
    as_of = as_of or ms.as_of_now()
    win = (as_of - timedelta(days=days), as_of)
    base = (win[0] - timedelta(days=baseline_days), win[0])
    everyone = ms.load_tasks(db, universe_ids)
    n_c, k_c = _counts(everyone, *win, as_of)
    n_b, k_b = _counts(everyone, *base, as_of)
    inst_shift = (k_c / n_c - k_b / n_b) if n_c and n_b else 0.0

    names = {r[0]: r[1] for r in db.execute(ms.text("SELECT id::text, name FROM users")).all()}
    dep_names = {r[0]: r[1] for r in db.execute(ms.text("SELECT id::text, name FROM departments")).all()}
    want = {str(u) for u in user_ids}
    people = []
    for uid, g in everyone.groupby("user_id") if len(everyone) else []:
        if uid not in want:
            continue
        a = _assess(g, win, base, inst_shift, as_of)
        if a:
            people.append({"user_id": uid, "name": names.get(uid, "?"), **a, "message": _sentence(names.get(uid, "?"), a)})
    deps = []
    if include_departments and len(everyone):
        scope = everyone[everyone["user_id"].isin(want)]
        for did, g in scope.groupby(scope["department_id"].fillna("none")):
            if did == "none":
                continue
            a = _assess(g, win, base, inst_shift, as_of)
            if a:
                deps.append({"department_id": did, "name": dep_names.get(did, "?"), **a,
                             "message": _sentence(dep_names.get(did, "?") + " department", a)})
    order = {"DROP": 0, "RISE": 1, "NORMAL": 2}
    people.sort(key=lambda r: (order[r["status"]], r["z"]))
    deps.sort(key=lambda r: (order[r["status"]], r["z"]))
    return {"period": {"start": win[0].date().isoformat(), "end": win[1].date().isoformat(), "days": days, "baseline_days": baseline_days},
            "institution_shift_points": round(inst_shift * 100), "z_threshold": Z_FLAG,
            "people": people, "departments": deps, "people_assessed": len(people)}
