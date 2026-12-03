"""Module 4 endpoints: metrics, performance tables and AI summaries."""
import threading
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models import User
from app.routers.tasks import subtree_ids
from app.schemas.insights import SummaryOut
from app.services import metrics_service as ms
from app.services import summary_service as ss
from app.services.auth_service import get_current_user, require_role

router = APIRouter(prefix="/insights", tags=["AI Insights"])

_running: set = set()                # (user_id, days) pairs being generated right now
_lock = threading.Lock()


def scope_ids(db: Session, me: User) -> List:
    """Whose numbers this person may see: themselves for staff, their whole team for managers."""
    if me.role == "STAFF":
        return [me.id]
    if me.role == "SUPERADMIN":
        return [r[0] for r in db.execute(text("SELECT id FROM users WHERE is_active")).all()]
    return subtree_ids(db, me.id)


@router.get("/overview")
def overview(days: int = Query(30, ge=7, le=180), db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    """Headline numbers for my scope, this period against the one before, plus a department table for managers."""
    ids = scope_ids(db, me)
    out = {"scope": ss.scope_for(me), **ms.scope_metrics(db, ids if me.role != "STAFF" else [me.id], days)}
    out["departments"] = ms.departments_table(db, ids, days) if me.role in ("DIRECTOR", "PRINCIPAL", "SUPERADMIN") else []
    return out


@router.get("/people")
def people(days: int = Query(30, ge=7, le=180), db: Session = Depends(get_db),
           me: User = Depends(require_role("DIRECTOR", "PRINCIPAL", "HOD", "SUPERADMIN"))):
    """Performance table for everyone I manage, weakest first."""
    return ms.people_table(db, scope_ids(db, me), days)


@router.get("/me")
def my_numbers(days: int = Query(30, ge=7, le=180), db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    rows = ms.people_table(db, [me.id], days)
    return rows[0] if rows else {}


def _out(row, refreshing: bool) -> SummaryOut:
    return SummaryOut(id=str(row.id), text=row.summary_text, source=row.source, model_name=row.model_name,
                      generated_at=row.generated_at, period_start=row.period_start, period_end=row.period_end,
                      days=row.period_days, scope=row.scope_type, check_note=row.check_note, refreshing=refreshing)


def _background_generate(user_id, days: int):
    """Runs after the response is sent, with its own DB session (the request's one is already closed)."""
    key = (str(user_id), days)
    with _lock:
        if key in _running:
            return
        _running.add(key)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            ss.generate_summary(db, user, scope_ids(db, user), days)
    except Exception:
        db.rollback()
    finally:
        db.close()
        with _lock:
            _running.discard(key)


@router.get("/summary", response_model=SummaryOut)
def summary(background: BackgroundTasks, days: int = Query(30, ge=7, le=180), db: Session = Depends(get_db),
            me: User = Depends(get_current_user)):
    """The latest summary for my scope. It answers immediately: a stored one, or plain facts if there is
    none yet. If the stored one is old, a fresh AI version is written in the background; ask again shortly."""
    row = ss.latest_summary(db, me, days)
    key = (str(me.id), days)
    if row is not None and ss.is_fresh(row):
        return _out(row, key in _running)
    if row is None:
        row = ss.generate_summary(db, me, scope_ids(db, me), days, use_llm=False)
    background.add_task(_background_generate, me.id, days)
    return _out(row, True)


@router.post("/summary/refresh", response_model=SummaryOut)
def refresh(background: BackgroundTasks, days: int = Query(30, ge=7, le=180), db: Session = Depends(get_db),
            me: User = Depends(get_current_user)):
    """Ask for a new AI summary now. Returns the current one straight away; poll GET /insights/summary."""
    row = ss.latest_summary(db, me, days) or ss.generate_summary(db, me, scope_ids(db, me), days, use_llm=False)
    background.add_task(_background_generate, me.id, days)
    return _out(row, True)
