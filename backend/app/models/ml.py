import uuid
from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
from app.models.task import utcnow


class MlPrediction(Base):
    """Mirrors `ml_predictions`: one late-risk score per task per model version."""
    __tablename__ = "ml_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    risk_score = Column(Numeric(5, 4), nullable=False)       # probability 0..1 that the task finishes late
    model_version = Column(String(50), nullable=False)
    predicted_at = Column(DateTime, default=utcnow, nullable=False)
