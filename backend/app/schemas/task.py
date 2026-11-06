import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Priority = Literal["LOW", "MEDIUM", "HIGH"]
Category = Literal["TEACHING", "ADMIN", "RESEARCH", "GRADING", "COMPLIANCE", "OTHER"]
Status = Literal["ASSIGNED", "IN_PROGRESS", "SUBMITTED", "VERIFIED", "CLOSED"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: Optional[str] = None
    category: Optional[Category] = None          # auto-categorisation will fill this later
    priority: Priority = "MEDIUM"
    estimated_hours: Optional[Decimal] = None
    deadline: datetime
    assignee_id: uuid.UUID


class StatusUpdate(BaseModel):
    new_status: Status


class StatusLogOut(BaseModel):
    old_status: Optional[str]
    new_status: str
    changed_by: uuid.UUID
    changed_by_name: str
    changed_at: datetime


class TaskOut(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str]
    category: Optional[str]
    priority: str
    estimated_hours: Optional[Decimal]
    deadline: datetime
    created_at: datetime
    assigned_at: datetime
    completed_at: Optional[datetime]
    status: str
    assigner_id: uuid.UUID
    assigner_name: str
    assignee_id: uuid.UUID
    assignee_name: str
    department_id: Optional[uuid.UUID]
    overdue: bool


class TaskDetail(TaskOut):
    history: List[StatusLogOut]
