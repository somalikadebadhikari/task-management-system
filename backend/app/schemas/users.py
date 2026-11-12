import uuid
from datetime import date
from typing import Optional

from pydantic import BaseModel


class Profile(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: str
    department_id: Optional[uuid.UUID]
    department_name: Optional[str]
    reports_to: Optional[uuid.UUID]
    reports_to_name: Optional[str]
    team_size: int                      # everyone below you in the hierarchy
    date_joined: date


class TeamMember(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: str
    department: Optional[str]
    reports_to: Optional[uuid.UUID]
