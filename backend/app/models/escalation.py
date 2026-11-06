import uuid
from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.task import utcnow


class Escalation(Base):
    """Mirrors the `escalations` table in schema.sql.
    One row = 'this overdue task was pushed up to this person at this time'."""
    __tablename__ = "escalations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    escalated_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    delay_days = Column(Integer, nullable=False)
    escalated_at = Column(DateTime, default=utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    resolution_note = Column(Text, nullable=True)

    task = relationship("Task")
    target = relationship("User", foreign_keys=[escalated_to])
