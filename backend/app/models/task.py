import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow() -> datetime:
    """Naive UTC 'now' - every timestamp in the system uses this, so they compare cleanly."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Task(Base):
    """Mirrors the `tasks` table in schema.sql (timestamps are naive UTC)."""
    __tablename__ = "tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(20), nullable=True)      # TEACHING, ADMIN, RESEARCH, GRADING, COMPLIANCE, OTHER
    priority = Column(String(10), nullable=False)     # LOW, MEDIUM, HIGH
    estimated_hours = Column(Numeric(5, 2), nullable=True)
    deadline = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    assigned_at = Column(DateTime, default=utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)    # set when the assignee submits
    assigner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    assignee_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    status = Column(String(20), nullable=False, default="ASSIGNED")

    assigner = relationship("User", foreign_keys=[assigner_id])
    assignee = relationship("User", foreign_keys=[assignee_id])
    history = relationship(
        "TaskStatusLog", back_populates="task",
        order_by="TaskStatusLog.changed_at", cascade="all, delete-orphan",
    )


class TaskStatusLog(Base):
    """Mirrors `task_status_log`: one row per status change = the audit trail."""
    __tablename__ = "task_status_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    old_status = Column(String(20), nullable=True)
    new_status = Column(String(20), nullable=False)
    changed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    changed_at = Column(DateTime, default=utcnow, nullable=False)

    task = relationship("Task", back_populates="history")
    user = relationship("User", foreign_keys=[changed_by])
