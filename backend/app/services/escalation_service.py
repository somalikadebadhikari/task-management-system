"""The accountability rules. Everything that decides 'should this task be escalated?' is here.

THE RULES
  1. Only OPEN tasks (ASSIGNED / IN_PROGRESS) can be escalated.
  2. A task is escalated once it is more than ESCALATE_AFTER past the later of
       (its deadline, its last status change)          <- "no update since the deadline"
  3. Level 1 goes to the assignee's superior (users.reports_to).
  4. If that escalation is still unresolved after another ESCALATE_AFTER,
     it moves one level further up (the superior's superior), and so on.
  5. It stops at the top of the chain.  Nobody gets the same escalation twice.
  6. When the task is submitted (no longer open) its escalations are resolved
     (done in routers/tasks.py).

Both thresholds come from environment variables so they can be tuned without code changes:
  REMINDER_HOURS          default 24     (how early the 'due soon' reminder appears)
  ESCALATE_AFTER_MINUTES  default 1440   (1 day)
"""
import os
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Escalation, Task, TaskStatusLog, User
from app.models.task import utcnow

OPEN_STATUSES = ("ASSIGNED", "IN_PROGRESS")


def reminder_window() -> timedelta:
    return timedelta(hours=float(os.getenv("REMINDER_HOURS", "24")))


def escalate_after() -> timedelta:
    return timedelta(minutes=float(os.getenv("ESCALATE_AFTER_MINUTES", "1440")))


def _last_activity(db: Session, task: Task) -> datetime:
    """The later of the deadline and the last status change."""
    last = db.query(func.max(TaskStatusLog.changed_at)).filter(TaskStatusLog.task_id == task.id).scalar()
    return max(task.deadline, last) if last else task.deadline


def run_escalation_check(db: Session, now: Optional[datetime] = None) -> List[Escalation]:
    """Look at every open task and create any escalations that are due.
    Safe to run repeatedly: it never creates the same escalation twice.
    `now` can be passed in so tests can simulate the passage of time."""
    now = now or utcnow()
    threshold = escalate_after()
    created: List[Escalation] = []

    # cheap first filter: only tasks that are at least `threshold` past their deadline
    candidates = db.query(Task).filter(Task.status.in_(OPEN_STATUSES), Task.deadline < now - threshold).all()

    for task in candidates:
        latest_open = (
            db.query(Escalation)
            .filter(Escalation.task_id == task.id, Escalation.resolved_at.is_(None))
            .order_by(Escalation.escalated_at.desc())
            .first()
        )

        if latest_open is None:
            # level 1: nothing escalated yet
            if now < _last_activity(db, task) + threshold:
                continue
            assignee = db.query(User).filter(User.id == task.assignee_id).first()
            target_id = assignee.reports_to if assignee else None
        else:
            # next level: the previous escalation has been ignored for another threshold
            if now < latest_open.escalated_at + threshold:
                continue
            previous = db.query(User).filter(User.id == latest_open.escalated_to).first()
            target_id = previous.reports_to if previous else None

        if target_id is None:
            continue                                    # top of the chain: nobody left to tell

        already = (
            db.query(Escalation)
            .filter(Escalation.task_id == task.id, Escalation.escalated_to == target_id,
                    Escalation.resolved_at.is_(None))
            .first()
        )
        if already:
            continue

        esc = Escalation(
            task_id=task.id,
            escalated_to=target_id,
            delay_days=max(0, (now - task.deadline).days),
            escalated_at=now,
        )
        db.add(esc)
        created.append(esc)

    db.commit()
    for e in created:
        db.refresh(e)
    return created
