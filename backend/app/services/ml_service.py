"""Late-task risk model (Module 4, step 3).

QUESTION: when a task is handed out, how likely is it to finish AFTER its deadline?

NO PEEKING AT THE FUTURE. Every feature of a task is computed only from what was known at the moment
it was assigned: its own fields (priority, category, hours, time allowed), the assignee's open workload
at that moment, and the assignee's record on tasks that had ALREADY been completed by then.

HONEST EVALUATION
  * Time-based split: train on the earliest ~75% of tasks (by assignment date), test on the latest ~25%.
    A random split would let the model learn from tasks that happen after the ones it is tested on.
  * Only about a quarter of tasks are late, so a model that says "on time" every time is already ~74%
    accurate. Accuracy alone therefore proves little: report ROC-AUC, recall and precision as well, and
    always show the 'always on time' baseline next to the model.
  * The data is synthetic, so the score shows the pipeline works, not how well real lateness can be predicted.
"""
import json
import os
import threading
from datetime import datetime
from typing import Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import MlPrediction
from app.models.task import utcnow

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "ml_models")
MODEL_PATH = os.path.join(MODEL_DIR, "risk_model.joblib")
REPORT_PATH = os.path.join(MODEL_DIR, "risk_model_report.json")

CATEGORIES = ["TEACHING", "ADMIN", "RESEARCH", "GRADING", "COMPLIANCE", "OTHER"]
PRIORITY_NUM = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
PRIOR_RATE, PRIOR_STRENGTH = 0.75, 5          # a person with no history starts near the typical on-time rate
RECENT_WINDOW = 8
TEST_FRACTION = 0.25
HIGH_RISK, MEDIUM_RISK = 0.60, 0.35           # labels shown to managers (on the probability)

FEATURES = (["priority", "estimated_hours", "days_allowed", "hours_per_day", "open_load", "past_on_time",
             "recent_on_time", "history_n", "assigned_dow"] + [f"cat_{c}" for c in CATEGORIES])
LABELS = {
    "priority": "high priority", "estimated_hours": "many estimated hours", "days_allowed": "little time allowed",
    "hours_per_day": "tight hours per day", "open_load": "heavy current workload",
    "past_on_time": "weaker record of finishing on time", "recent_on_time": "recent late finishes",
    "history_n": "short history", "assigned_dow": "day of week assigned",
}


def _smooth(on_time: float, n: float) -> float:
    return (on_time + PRIOR_STRENGTH * PRIOR_RATE) / (n + PRIOR_STRENGTH)


def load_task_frame(db: Session) -> pd.DataFrame:
    rows = db.execute(text(
        "SELECT id::text AS id, assignee_id::text AS user_id, priority, category, estimated_hours, "
        "assigned_at, deadline, completed_at, status FROM tasks")).mappings().all()
    df = pd.DataFrame(rows)
    for c in ("assigned_at", "deadline", "completed_at"):
        df[c] = pd.to_datetime(df[c])
    df["estimated_hours"] = pd.to_numeric(df["estimated_hours"]).astype(float)
    df["late"] = (df["completed_at"] > df["deadline"]).astype(float).where(df["completed_at"].notna())
    return df


def person_state(hist: pd.DataFrame, at: datetime) -> Dict[str, float]:
    """What was knowable about one person at time `at`: open workload and record so far.
    `hist` = all of that person's tasks."""
    if len(hist):
        open_load = int(((hist["assigned_at"] < at) & (hist["completed_at"].isna() | (hist["completed_at"] > at))).sum())
        done = hist[hist["completed_at"] < at].sort_values("completed_at")
    else:
        open_load, done = 0, hist
    n = len(done)
    on_time = float((done["late"] == 0).sum()) if n else 0.0
    recent = done.tail(RECENT_WINDOW)
    return {"open_load": open_load, "past_on_time": _smooth(on_time, n), "history_n": n,
            "recent_on_time": _smooth(float((recent["late"] == 0).sum()), len(recent))}


def feature_row(task: dict, state: Dict[str, float], at: datetime) -> Dict[str, float]:
    days = max((task["deadline"] - task["assigned_at"]).total_seconds() / 86400, 0.05)
    hours = task["estimated_hours"] if task["estimated_hours"] == task["estimated_hours"] and task["estimated_hours"] else 2.0
    row = {"priority": PRIORITY_NUM.get(task["priority"], 1), "estimated_hours": hours, "days_allowed": days,
           "hours_per_day": hours / days, "assigned_dow": at.weekday(), **state}
    for c in CATEGORIES:
        row[f"cat_{c}"] = 1.0 if task.get("category") == c else 0.0
    return row


def training_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """One row per COMPLETED task, features as of its assignment time."""
    by_user = {u: g for u, g in df.groupby("user_id")}
    rows = []
    for _, t in df[df["completed_at"].notna()].iterrows():
        td = t.to_dict()
        state = person_state(by_user[t["user_id"]], t["assigned_at"])
        rows.append({"id": t["id"], "assigned_at": t["assigned_at"], "late": t["late"],
                     **feature_row(td, state, t["assigned_at"])})
    return pd.DataFrame(rows).sort_values("assigned_at").reset_index(drop=True)


def _metrics(y, proba, threshold) -> dict:
    pred = (proba >= threshold).astype(int)
    return {"accuracy": round(accuracy_score(y, pred), 4), "precision": round(precision_score(y, pred, zero_division=0), 4),
            "recall": round(recall_score(y, pred, zero_division=0), 4), "f1": round(f1_score(y, pred, zero_division=0), 4),
            "roc_auc": round(roc_auc_score(y, proba), 4), "threshold": round(float(threshold), 3)}


def _pick_threshold(y, proba) -> float:
    """The cut-off that maximises F1 on the VALIDATION data (never on the test data)."""
    best, best_t = -1.0, 0.5
    for t in np.arange(0.15, 0.75, 0.01):
        f = f1_score(y, (proba >= t).astype(int), zero_division=0)
        if f > best:
            best, best_t = f, float(t)
    return best_t


def train(db: Session, seed: int = 42) -> dict:
    df = load_task_frame(db)
    X = training_matrix(df)
    n = len(X)
    i_test, i_val = int(n * (1 - TEST_FRACTION)), int(n * (1 - TEST_FRACTION) * 0.8)
    tr, va, te = X.iloc[:i_val], X.iloc[i_val:i_test], X.iloc[i_test:]
    candidates = {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced")),
        "random_forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=10, class_weight="balanced_subsample",
                                                random_state=seed, n_jobs=-1),
    }
    report = {"trained_at": utcnow().isoformat(timespec="seconds"), "rows": {"train": len(tr), "validation": len(va), "test": len(te)},
              "late_rate": {"train": round(float(tr["late"].mean()), 4), "test": round(float(te["late"].mean()), 4)},
              "baseline_always_on_time": {"accuracy": round(1 - float(te["late"].mean()), 4)},
              "split": "time-based: earliest 60% train, next 15% validation (threshold choice), latest 25% test",
              "models": {}}
    fitted = {}
    for name, mdl in candidates.items():
        mdl.fit(tr[FEATURES], tr["late"])
        thr = _pick_threshold(va["late"], mdl.predict_proba(va[FEATURES])[:, 1])
        report["models"][name] = _metrics(te["late"], mdl.predict_proba(te[FEATURES])[:, 1], thr)
        fitted[name] = (mdl, thr)
    chosen = max(report["models"], key=lambda k: report["models"][k]["roc_auc"])
    report["chosen"] = chosen
    # do the risk labels mean anything? late rate among TEST tasks in each label (model fitted on train only)
    p_te = fitted[chosen][0].predict_proba(te[FEATURES])[:, 1]
    buckets = {}
    for lab in ("LOW", "MEDIUM", "HIGH"):
        mask = np.array([risk_label(x) == lab for x in p_te])
        buckets[lab] = {"tasks": int(mask.sum()), "late_rate": round(float(te["late"].values[mask].mean()), 3) if mask.any() else None}
    report["test_late_rate_by_risk_label"] = buckets
    # refit the chosen model on train+validation for use; the threshold stays as chosen on validation
    mdl, thr = fitted[chosen]
    final = candidates[chosen].fit(pd.concat([tr, va])[FEATURES], pd.concat([tr, va])["late"])
    if chosen == "logistic_regression":
        coefs = final.named_steps["logisticregression"].coef_[0]
        report["logistic_coefficients_standardised"] = {f: round(float(c), 3) for f, c in zip(FEATURES, coefs)}
    full = pd.concat([tr, va])
    clip = {f: (float(full[f].quantile(0.01)), float(full[f].quantile(0.99))) for f in FEATURES if not f.startswith("cat_")}
    report["input_ranges_used_for_clipping"] = {f: [round(a, 2), round(b, 2)] for f, (a, b) in clip.items() if f in ("days_allowed", "estimated_hours", "open_load", "hours_per_day")}
    version = f"{chosen}-{utcnow():%Y%m%d%H%M}"
    report["model_version"] = version
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump({"model": final, "threshold": thr, "version": version, "name": chosen, "features": FEATURES, "clip": clip}, MODEL_PATH)
    json.dump(report, open(REPORT_PATH, "w"), indent=2)
    _cache.clear()
    return report


_cache: Dict = {}
_lock = threading.Lock()


def get_model(db: Optional[Session] = None) -> dict:
    """The saved model; trains one the first time if none exists yet."""
    with _lock:
        if "m" not in _cache:
            if not os.path.exists(MODEL_PATH):
                if db is None:
                    raise RuntimeError("No trained risk model yet. Run: python train_risk_model.py")
                train(db)
            _cache["m"] = joblib.load(MODEL_PATH)
        return _cache["m"]


def clipped(bundle: dict, X: pd.DataFrame) -> pd.DataFrame:
    """Limit each input to the range seen in training. A linear model asked about a value far outside that range
    (say a deadline 45 days away when training tasks had 3 to 30) extrapolates to nonsense such as '1% risk'."""
    X = X[FEATURES].copy()
    for f, (lo, hi) in bundle.get("clip", {}).items():
        X[f] = X[f].clip(lo, hi)
    return X


def predict_risk(bundle: dict, rows: List[Dict[str, float]]) -> np.ndarray:
    return bundle["model"].predict_proba(clipped(bundle, pd.DataFrame(rows)))[:, 1]


def risk_label(p: float) -> str:
    return "HIGH" if p >= HIGH_RISK else "MEDIUM" if p >= MEDIUM_RISK else "LOW"


def explain(bundle: dict, row: Dict[str, float], k: int = 2) -> List[str]:
    """Top reasons pushing this task's risk up, from the logistic model's standardised coefficients."""
    if bundle["name"] != "logistic_regression":
        return []
    pipe = bundle["model"]
    scaler, lr = pipe.named_steps["standardscaler"], pipe.named_steps["logisticregression"]
    row = clipped(bundle, pd.DataFrame([row])).iloc[0]
    x = (np.array([[row[f] for f in FEATURES]]) - scaler.mean_) / scaler.scale_
    contrib = x[0] * lr.coef_[0]
    order = np.argsort(-contrib)
    return [LABELS[FEATURES[i]] for i in order if FEATURES[i] in LABELS and contrib[i] > 0.15][:k]


def score_open_tasks(db: Session, user_ids: Optional[List] = None, as_of: Optional[datetime] = None, save: bool = True) -> List[dict]:
    """Risk for every task not yet submitted. Dynamic features (workload, record) are taken as of `as_of`."""
    from app.services.metrics_service import as_of_now
    as_of = as_of or as_of_now()
    bundle = get_model(db)
    df = load_task_frame(db)
    by_user = {u: g for u, g in df.groupby("user_id")}
    open_ = df[df["completed_at"].isna()]
    if user_ids is not None:
        keep = {str(u) for u in user_ids}
        open_ = open_[open_["user_id"].isin(keep)]
    if open_.empty:
        return []
    names = {r[0]: (r[1], r[2]) for r in db.execute(text(
        "SELECT t.id::text, t.title, u.name FROM tasks t JOIN users u ON u.id = t.assignee_id")).all()}
    rows, meta = [], []
    for _, t in open_.iterrows():
        state = person_state(by_user[t["user_id"]], as_of)
        rows.append(feature_row(t.to_dict(), state, t["assigned_at"]))
        meta.append(t)
    proba = predict_risk(bundle, rows)
    out = []
    for t, r, p in zip(meta, rows, proba):
        out.append({"task_id": t["id"], "title": names[t["id"]][0], "assignee": names[t["id"]][1],
                    "deadline": t["deadline"].isoformat(), "priority": t["priority"], "status": t["status"],
                    "risk": round(float(p), 4), "level": risk_label(float(p)), "reasons": explain(bundle, r)})
    if save:
        ids = [o["task_id"] for o in out]
        db.query(MlPrediction).filter(MlPrediction.task_id.in_(ids), MlPrediction.model_version == bundle["version"]).delete(synchronize_session=False)
        db.add_all([MlPrediction(task_id=o["task_id"], risk_score=o["risk"], model_version=bundle["version"]) for o in out])
        db.commit()
    out.sort(key=lambda o: -o["risk"])
    return out


def load_report() -> Optional[dict]:
    return json.load(open(REPORT_PATH)) if os.path.exists(REPORT_PATH) else None
