import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class NotificationOut(BaseModel):
    type: str                      # ESCALATION, OVERDUE or REMINDER
    message: str
    task_id: uuid.UUID
    task_title: str
    deadline: datetime
    escalation_id: Optional[uuid.UUID] = None
    created_at: Optional[datetime] = None


class EscalationOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    task_title: str
    assignee_name: str
    escalated_to: uuid.UUID
    escalated_to_name: str
    delay_days: int
    escalated_at: datetime
    resolved_at: Optional[datetime]
    resolution_note: Optional[str]


class RunResult(BaseModel):
    created: int
    escalations: List[EscalationOut]
