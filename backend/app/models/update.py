import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import deferred, relationship
from app.database import Base
from app.models.task import utcnow


class TaskUpdate(Base):
    """Mirrors `task_updates`: a progress note posted by the assignee."""
    __tablename__ = "task_updates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    note = Column(Text, nullable=False, default="")
    progress_percent = Column(SmallInteger, nullable=True)
    link = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    author = relationship("User", foreign_keys=[author_id])
    attachments = relationship(
        "TaskAttachment", back_populates="update",
        order_by="TaskAttachment.uploaded_at", cascade="all, delete-orphan",
    )


class TaskAttachment(Base):
    """Mirrors `task_proof_files`: a proof file. The bytes are only loaded when someone downloads it."""
    __tablename__ = "task_proof_files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    update_id = Column(UUID(as_uuid=True), ForeignKey("task_updates.id", ondelete="CASCADE"), nullable=False)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    data = deferred(Column(LargeBinary, nullable=False))
    uploaded_at = Column(DateTime, default=utcnow, nullable=False)

    update = relationship("TaskUpdate", back_populates="attachments")
