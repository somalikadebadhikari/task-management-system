import uuid
from datetime import timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session, joinedload, selectinload

from app.database import get_db
from app.models import Department, Escalation, Task, TaskStatusLog, TaskUpdate, User
from app.models.task import utcnow
from app.schemas.task import (
    AttachmentOut, EscalationBrief, GroupRow, StatusLogOut, StatusUpdate, TaskCreate, TaskDetail, TaskOut,
    TaskSummary, UpdateOut,
)
from app.services.auth_service import get_current_user, require_role

router = APIRouter(prefix="/tasks", tags=["Tasks"])

# ----------------------------------------------------------------------
# Lifecycle rules.  For each current status: which next statuses are
# allowed, and WHO may make the change.
#   "assignee"  -> the person the task was given to
#   "reviewer"  -> the assigner, or anyone above the assignee in the chain
# ----------------------------------------------------------------------
TRANSITIONS = {
    "ASSIGNED":    {"IN_PROGRESS": "assignee"},
    "IN_PROGRESS": {"SUBMITTED": "assignee"},
    "SUBMITTED":   {"VERIFIED": "reviewer", "IN_PROGRESS": "reviewer"},  # reviewer can send it back
    "VERIFIED":    {"CLOSED": "reviewer"},
    "CLOSED":      {},
}
OPEN_STATUSES = ("ASSIGNED", "IN_PROGRESS")


# ----------------------------------------------------------------------
# Hierarchy helpers - these follow the users.reports_to chain
# ----------------------------------------------------------------------
def subtree_ids(db: Session, user_id: uuid.UUID) -> List[uuid.UUID]:
    """Everyone who reports to this user, directly or indirectly."""
    found: List[uuid.UUID] = []
    frontier = [user_id]
    while frontier:
        rows = db.query(User.id).filter(User.reports_to.in_(frontier)).all()
        frontier = [r[0] for r in rows if r[0] not in found and r[0] != user_id]
        found.extend(frontier)
    return found


def is_above(db: Session, boss_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """True if boss_id appears somewhere above user_id in the reports_to chain."""
    current = db.query(User).filter(User.id == user_id).first()
    for _ in range(10):                      # depth guard against bad data / loops
        if current is None or current.reports_to is None:
            return False
        if current.reports_to == boss_id:
            return True
        current = db.query(User).filter(User.id == current.reports_to).first()
    return False


def can_view(db: Session, user: User, task: Task) -> bool:
    return user.id in (task.assigner_id, task.assignee_id) or is_above(db, user.id, task.assignee_id)


def can_review(db: Session, user: User, task: Task) -> bool:
    return user.id == task.assigner_id or is_above(db, user.id, task.assignee_id)


# ----------------------------------------------------------------------
# Output helpers
# ----------------------------------------------------------------------
def to_out(task: Task) -> dict:
    return {
        "id": task.id, "title": task.title, "description": task.description,
        "category": task.category, "priority": task.priority,
        "estimated_hours": task.estimated_hours, "deadline": task.deadline,
        "created_at": task.created_at, "assigned_at": task.assigned_at,
        "completed_at": task.completed_at, "status": task.status,
        "assigner_id": task.assigner_id, "assigner_name": task.assigner.name,
        "assignee_id": task.assignee_id, "assignee_name": task.assignee.name,
        "department_id": task.department_id,
        "department_name": task.assignee.department.name if task.assignee.department else None,
        "overdue": task.deadline < utcnow() and task.status in OPEN_STATUSES,
    }


def update_out(u: TaskUpdate) -> UpdateOut:
    return UpdateOut(
        id=u.id, author_id=u.author_id, author_name=u.author.name, note=u.note,
        progress_percent=u.progress_percent, link=u.link, created_at=u.created_at,
        attachments=[AttachmentOut(id=a.id, filename=a.filename, content_type=a.content_type, size_bytes=a.size_bytes)
                     for a in u.attachments],
    )


def allowed_next_for(db: Session, user: User, task: Task) -> List[str]:
    """The next statuses this particular user is allowed to move the task to (drives the buttons in the UI)."""
    out = []
    for nxt, who in TRANSITIONS.get(task.status, {}).items():
        if who == "assignee" and user.id == task.assignee_id:
            out.append(nxt)
        elif who == "reviewer" and can_review(db, user, task):
            out.append(nxt)
    return out


def get_task_or_404(db: Session, user: User, task_id: uuid.UUID) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    # same message whether it is missing or not visible, so IDs cannot be probed
    if task is None or not can_view(db, user, task):
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------
@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    me: User = Depends(require_role("DIRECTOR", "PRINCIPAL", "HOD")),
):
    """Create a task and assign it to someone below you in the hierarchy.
    Send the deadline in UTC, e.g. 2026-11-05T10:00:00."""
    assignee = db.query(User).filter(User.id == payload.assignee_id, User.is_active.is_(True)).first()
    if assignee is None:
        raise HTTPException(status_code=404, detail="Assignee not found")
    if assignee.id not in subtree_ids(db, me.id):
        raise HTTPException(
            status_code=403,
            detail="You can only assign tasks to people who report to you (directly or indirectly).",
        )

    deadline = payload.deadline
    if deadline.tzinfo is not None:                       # normalise to naive UTC
        deadline = deadline.astimezone(timezone.utc).replace(tzinfo=None)
    if deadline <= utcnow():
        raise HTTPException(status_code=400, detail="Deadline must be in the future (UTC).")

    task = Task(
        title=payload.title, description=payload.description,
        category=payload.category, priority=payload.priority,
        estimated_hours=payload.estimated_hours, deadline=deadline,
        assigner_id=me.id, assignee_id=assignee.id,
        department_id=assignee.department_id, status="ASSIGNED",
    )
    db.add(task)
    db.flush()                                            # gets task.id before the log row
    db.add(TaskStatusLog(task_id=task.id, old_status=None, new_status="ASSIGNED", changed_by=me.id))
    db.commit()
    db.refresh(task)
    return to_out(task)


@router.get("", response_model=List[TaskOut])
def list_tasks(
    response: Response,
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200, description="How many tasks to return (max 200)"),
    offset: int = Query(0, ge=0, description="How many tasks to skip, for the next page"),
    mine: bool = Query(False, description="Only tasks given to you"),
    team: bool = Query(False, description="Only tasks given to people below you"),
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    """Tasks you can see: ones you assigned, ones given to you, and ones given to anyone below you.
    With mine=true, only the tasks given to you. With team=true, only the tasks given to people below you.
    Returned a page at a time (default 50). The header X-Total-Count says how many there are in all.
    Open tasks come first, soonest deadline first; finished tasks follow, newest first."""
    if mine:
        q = db.query(Task).filter(Task.assignee_id == me.id)
    elif team:
        q = db.query(Task).filter(Task.assignee_id.in_(subtree_ids(db, me.id)))
    else:
        visible_people = subtree_ids(db, me.id) + [me.id]
        q = db.query(Task).filter(or_(Task.assigner_id == me.id, Task.assignee_id.in_(visible_people)))
    if status_filter:
        q = q.filter(Task.status == status_filter.upper())
    response.headers["X-Total-Count"] = str(q.count())
    is_open = Task.status.in_(OPEN_STATUSES)
    rows = (
        q.options(joinedload(Task.assigner), joinedload(Task.assignee).joinedload(User.department))
        .order_by(case((is_open, 0), else_=1),
                  case((is_open, Task.deadline), else_=None).asc().nulls_last(),
                  Task.deadline.desc())
        .limit(limit).offset(offset).all()
    )
    return [to_out(t) for t in rows]


@router.get("/summary", response_model=TaskSummary)
def summary(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    """Counts for the dashboard, over the tasks you can see. Directors and Principals also get a breakdown
    by department; Heads of Department get one by team member."""
    people = subtree_ids(db, me.id) + [me.id]
    visible = or_(Task.assigner_id == me.id, Task.assignee_id.in_(people))
    now = utcnow()
    is_open = Task.status.in_(OPEN_STATUSES)

    by_status = {st: n for st, n in db.query(Task.status, func.count()).filter(visible).group_by(Task.status).all()}
    n_open = db.query(func.count()).select_from(Task).filter(visible, is_open).scalar()
    overdue = db.query(func.count()).select_from(Task).filter(visible, is_open, Task.deadline < now).scalar()
    due_soon = (db.query(func.count()).select_from(Task)
                .filter(visible, is_open, Task.deadline >= now, Task.deadline <= now + timedelta(days=7)).scalar())
    open_esc = (db.query(func.count(Escalation.id)).join(Task, Escalation.task_id == Task.id)
                .filter(or_(Escalation.escalated_to == me.id, Task.assignee_id.in_(people), Task.assigner_id == me.id),
                        Escalation.resolved_at.is_(None)).scalar())

    group_by, groups = None, []
    if me.role in ("DIRECTOR", "PRINCIPAL", "HOD"):
        label_col = Department.name if me.role != "HOD" else User.name
        group_by = "department" if me.role != "HOD" else "person"
        q = (db.query(label_col, func.count(case((is_open, 1))), func.count(case((is_open & (Task.deadline < now), 1))),
                      func.count(case((~is_open, 1))))
             .select_from(Task).join(User, Task.assignee_id == User.id)
             .outerjoin(Department, User.department_id == Department.id)
             .filter(visible).group_by(label_col))
        for label, o, od, d in q.all():
            groups.append(GroupRow(label=label or "Leadership", open=o, overdue=od, done=d))
        groups.sort(key=lambda g: (-g.overdue, -g.open, g.label))

    return TaskSummary(total=sum(by_status.values()), by_status=by_status, open=n_open, overdue=overdue,
                       due_soon=due_soon, open_escalations=open_esc, group_by=group_by, groups=groups)


@router.get("/{task_id}", response_model=TaskDetail)
def task_detail(task_id: uuid.UUID, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    task = get_task_or_404(db, me, task_id)
    out = to_out(task)
    out["history"] = [
        StatusLogOut(
            old_status=h.old_status, new_status=h.new_status, changed_by=h.changed_by,
            changed_by_name=h.user.name, changed_at=h.changed_at,
        )
        for h in task.history
    ]
    escs = db.query(Escalation).filter(Escalation.task_id == task.id).order_by(Escalation.escalated_at).all()
    out["escalations"] = [
        EscalationBrief(id=e.id, escalated_to=e.escalated_to, escalated_to_name=e.target.name,
                        escalated_to_role=e.target.role, delay_days=e.delay_days,
                        escalated_at=e.escalated_at, resolved_at=e.resolved_at)
        for e in escs
    ]
    out["allowed_next"] = allowed_next_for(db, me, task)
    ups = (db.query(TaskUpdate)
           .options(joinedload(TaskUpdate.author), selectinload(TaskUpdate.attachments))
           .filter(TaskUpdate.task_id == task.id).order_by(TaskUpdate.created_at).all())
    out["updates"] = [update_out(u) for u in ups]
    out["progress_percent"] = next((u.progress_percent for u in reversed(ups) if u.progress_percent is not None), None)
    out["can_post_update"] = me.id == task.assignee_id and task.status in OPEN_STATUSES
    return out


@router.patch("/{task_id}/status", response_model=TaskOut)
def change_status(
    task_id: uuid.UUID,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    task = get_task_or_404(db, me, task_id)
    old, new = task.status, payload.new_status

    allowed = TRANSITIONS.get(old, {})
    if new not in allowed:
        options = ", ".join(allowed) or "none (task is finished)"
        raise HTTPException(status_code=400, detail=f"Cannot move from {old} to {new}. Allowed next: {options}.")

    who = allowed[new]
    if who == "assignee" and me.id != task.assignee_id:
        raise HTTPException(status_code=403, detail="Only the assignee can make this change.")
    if who == "reviewer" and not can_review(db, me, task):
        raise HTTPException(status_code=403, detail="Only the assigner or someone above the assignee can make this change.")

    now = utcnow()
    task.status = new
    if new == "SUBMITTED":
        task.completed_at = now          # the moment the assignee says "done" - used for on-time analysis
    elif old == "SUBMITTED" and new == "IN_PROGRESS":
        task.completed_at = None         # sent back for rework
    db.add(TaskStatusLog(task_id=task.id, old_status=old, new_status=new, changed_by=me.id, changed_at=now))
    if new not in OPEN_STATUSES:         # the task is no longer waiting on the assignee, so close any escalations
        db.query(Escalation).filter(Escalation.task_id == task.id, Escalation.resolved_at.is_(None)).update(
            {"resolved_at": now, "resolution_note": f"Task moved to {new}"})
    db.commit()
    db.refresh(task)
    return to_out(task)
