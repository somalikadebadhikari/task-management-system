from typing import List

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Escalation, Task, User
from app.models.task import utcnow
from app.routers.tasks import subtree_ids
from app.schemas.alerts import EscalationOut, NotificationOut, RunResult
from app.services.auth_service import get_current_user, require_role
from app.services.escalation_service import OPEN_STATUSES, reminder_window, run_escalation_check

router = APIRouter(tags=["Reminders & Escalation"])

ORDER = {"ESCALATION": 0, "OVERDUE": 1, "REMINDER": 2}


def _esc_out(e: Escalation) -> EscalationOut:
    return EscalationOut(
        id=e.id, task_id=e.task_id, task_title=e.task.title, assignee_name=e.task.assignee.name,
        escalated_to=e.escalated_to, escalated_to_name=e.target.name, delay_days=e.delay_days,
        escalated_at=e.escalated_at, resolved_at=e.resolved_at, resolution_note=e.resolution_note,
    )


def _time_left(delta) -> str:
    minutes = int(delta.total_seconds() // 60)
    if minutes < 60:
        return f"{max(minutes, 1)} min"
    return f"{round(minutes / 60, 1)} h"


@router.get("/notifications", response_model=List[NotificationOut])
def notifications(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    """What this user should be told right now. The front end polls this and shows it as pop-ups.
    Computed from current data each time, so it is never out of date."""
    now = utcnow()
    items: List[NotificationOut] = []

    # 1) your own open tasks: due soon, or already overdue
    mine = db.query(Task).filter(Task.assignee_id == me.id, Task.status.in_(OPEN_STATUSES)).all()
    for t in mine:
        if t.deadline < now:
            items.append(NotificationOut(
                type="OVERDUE", task_id=t.id, task_title=t.title, deadline=t.deadline,
                message=f"'{t.title}' is overdue by {_time_left(now - t.deadline)}. Please update its status."))
        elif t.deadline - now <= reminder_window():
            items.append(NotificationOut(
                type="REMINDER", task_id=t.id, task_title=t.title, deadline=t.deadline,
                message=f"'{t.title}' is due in {_time_left(t.deadline - now)}."))

    # 2) tasks of people below you that were escalated to you and are still unresolved
    pending = db.query(Escalation).filter(Escalation.escalated_to == me.id, Escalation.resolved_at.is_(None)).all()
    for e in pending:
        items.append(NotificationOut(
            type="ESCALATION", task_id=e.task_id, task_title=e.task.title, deadline=e.task.deadline,
            escalation_id=e.id, created_at=e.escalated_at,
            message=f"Escalated to you: '{e.task.title}' assigned to {e.task.assignee.name} "
                    f"is {e.delay_days} day(s) overdue with no update."))

    items.sort(key=lambda n: (ORDER[n.type], n.deadline))
    return items


@router.get("/escalations", response_model=List[EscalationOut])
def list_escalations(
    response: Response,
    limit: int = Query(50, ge=1, le=200, description="How many to return (max 200)"),
    offset: int = Query(0, ge=0, description="How many to skip, for the next page"),
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    """Escalation history you are allowed to see: sent to you, about people below you, or about tasks you assigned.
    Newest first, a page at a time. The header X-Total-Count says how many there are in all."""
    people = subtree_ids(db, me.id) + [me.id]
    q = (
        db.query(Escalation).join(Task, Escalation.task_id == Task.id)
        .filter(or_(Escalation.escalated_to == me.id, Task.assignee_id.in_(people), Task.assigner_id == me.id))
    )
    response.headers["X-Total-Count"] = str(q.count())
    rows = (
        q.options(joinedload(Escalation.target), joinedload(Escalation.task).joinedload(Task.assignee))
        .order_by(Escalation.escalated_at.desc()).limit(limit).offset(offset).all()
    )
    return [_esc_out(e) for e in rows]


@router.post("/escalations/run", response_model=RunResult)
def run_now(db: Session = Depends(get_db), me: User = Depends(require_role("SUPERADMIN", "DIRECTOR"))):
    """Run the escalation check immediately instead of waiting for the scheduler (useful for demos)."""
    made = run_escalation_check(db)
    return RunResult(created=len(made), escalations=[_esc_out(e) for e in made])
