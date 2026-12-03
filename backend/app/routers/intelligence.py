"""Module 4 intelligence endpoints: late-risk predictions, anomalies, assignee suggestions, task-text parsing."""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import User
from app.routers.insights import scope_ids
from app.routers.tasks import subtree_ids
from app.services import anomaly_service, assist_service, ml_service
from app.services.auth_service import get_current_user, require_role

router = APIRouter(tags=["AI Intelligence"])
MANAGERS = ("DIRECTOR", "PRINCIPAL", "HOD")


# ---- late-task risk ----------------------------------------------------------------------------------
@router.get("/ml/risk")
def open_task_risk(limit: int = Query(20, ge=1, le=200), db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    """Open tasks in my scope, most likely to finish late first. Staff see their own tasks only."""
    scored = ml_service.score_open_tasks(db, scope_ids(db, me))
    return {"model_version": ml_service.get_model(db)["version"], "total_open": len(scored), "items": scored[:limit]}


@router.get("/ml/report")
def model_report(db: Session = Depends(get_db), me: User = Depends(require_role("DIRECTOR", "PRINCIPAL", "SUPERADMIN"))):
    """How well the risk model did on tasks it never saw, with the 'always on time' baseline beside it."""
    ml_service.get_model(db)
    return ml_service.load_report()


@router.post("/ml/retrain")
def retrain(db: Session = Depends(get_db), me: User = Depends(require_role("DIRECTOR", "SUPERADMIN"))):
    return ml_service.train(db)


# ---- anomalies ---------------------------------------------------------------------------------------
@router.get("/insights/anomalies")
def anomalies(days: int = Query(30, ge=14, le=90), db: Session = Depends(get_db),
              me: User = Depends(require_role("DIRECTOR", "PRINCIPAL", "HOD", "SUPERADMIN"))):
    ids = scope_ids(db, me)
    out = anomaly_service.detect(db, ids, days, include_departments=me.role in ("DIRECTOR", "PRINCIPAL", "SUPERADMIN"))
    out["people"] = [p for p in out["people"] if p["status"] != "NORMAL"]       # only the unusual ones leave the server
    out["departments"] = [d for d in out["departments"] if d["status"] != "NORMAL"]
    return out


# ---- task-entry helpers ------------------------------------------------------------------------------
def _team(db: Session, me: User):
    ids = subtree_ids(db, me.id)
    if not ids:
        return []
    rows = (db.query(User).options(joinedload(User.department)).filter(User.id.in_(ids), User.is_active.is_(True)).order_by(User.name).all())
    return [{"id": str(u.id), "name": u.name, "role": u.role, "department": u.department.name if u.department else None} for u in rows]


class ParseIn(BaseModel):
    text: str = Field(min_length=3, max_length=500)


class CategorizeIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default="", max_length=2000)


@router.post("/assist/parse")
def parse_text(body: ParseIn, db: Session = Depends(get_db), me: User = Depends(require_role(*MANAGERS))):
    """Free text to form fields. Nothing is created: the person reviews the result in the New task form."""
    return assist_service.parse_task_text(body.text, _team(db, me))


@router.post("/assist/categorize")
def categorize(body: CategorizeIn, me: User = Depends(require_role(*MANAGERS))):
    return assist_service.categorize(body.title, body.description or "")


@router.get("/assist/suggest-assignee")
def suggest_assignee(deadline: datetime, priority: str = Query("MEDIUM", pattern="^(LOW|MEDIUM|HIGH)$"),
                     category: Optional[str] = Query(None, pattern="^(TEACHING|ADMIN|RESEARCH|GRADING|COMPLIANCE|OTHER)$"),
                     estimated_hours: Optional[float] = Query(None, ge=0, le=500), limit: int = Query(5, ge=1, le=20),
                     db: Session = Depends(get_db), me: User = Depends(require_role(*MANAGERS))):
    """Who on my team is least likely to be late with a task like this."""
    team = _team(db, me)
    if not team:
        return []
    return assist_service.suggest_assignees(db, team, category, priority, deadline.replace(tzinfo=None), estimated_hours, limit=limit)
