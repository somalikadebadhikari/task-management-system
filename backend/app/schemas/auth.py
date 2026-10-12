import uuid
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str  # SUPERADMIN, DIRECTOR, PRINCIPAL, HOD, STAFF
    department_id: Optional[uuid.UUID] = None
    reports_to: Optional[uuid.UUID] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: str
    department_id: Optional[uuid.UUID]
    reports_to: Optional[uuid.UUID]
    date_joined: date

    class Config:
        from_attributes = True  # allows returning SQLAlchemy objects directly


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
