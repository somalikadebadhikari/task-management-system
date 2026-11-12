import uuid
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Literal, Optional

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
    department_name: Optional[str] = None
    overdue: bool


class EscalationBrief(BaseModel):
    id: uuid.UUID
    escalated_to: uuid.UUID
    escalated_to_name: str
    escalated_to_role: str
    delay_days: int
    escalated_at: datetime
    resolved_at: Optional[datetime]


class AttachmentOut(BaseModel):
    id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int


class UpdateOut(BaseModel):
    id: uuid.UUID
    author_id: uuid.UUID
    author_name: str
    note: str
    progress_percent: Optional[int]
    link: Optional[str]
    created_at: datetime
    attachments: List[AttachmentOut] = []


class TaskDetail(TaskOut):
    history: List[StatusLogOut]
    escalations: List[EscalationBrief] = []
    allowed_next: List[str] = []          # the statuses THIS viewer may move the task to right now
    updates: List[UpdateOut] = []         # progress notes and proof, oldest first
    progress_percent: Optional[int] = None   # the latest percentage the assignee reported
    can_post_update: bool = False         # true for the assignee while the task is open


class GroupRow(BaseModel):
    label: str
    open: int
    overdue: int
    done: int


class TaskSummary(BaseModel):
    total: int
    by_status: Dict[str, int]
    open: int
    overdue: int
    due_soon: int                         # open and due within the next 7 days
    open_escalations: int
    group_by: Optional[str]               # "department", "person" or None
    groups: List[GroupRow]
