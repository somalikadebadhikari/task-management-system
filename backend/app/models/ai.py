import uuid
from sqlalchemy import Column, String, Text, Date, DateTime, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base
from app.models.task import utcnow


class AiSummary(Base):
    """Mirrors `ai_summaries` (plus the columns added by migrations/004_ai_summaries_columns.sql)."""
    __tablename__ = "ai_summaries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    scope_type = Column(String(20), nullable=False)          # INSTITUTION, DEPARTMENT, PERSONAL
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    summary_text = Column(Text, nullable=False)
    generated_at = Column(DateTime, default=utcnow, nullable=False)
    source = Column(String(20), nullable=False, default="template")   # 'llm' or 'template'
    model_name = Column(String(60), nullable=True)
    period_days = Column(Integer, nullable=False, default=30)
    facts = Column(JSONB, nullable=True)
    check_note = Column(String(255), nullable=True)
