import uuid
from sqlalchemy import Column, String, Boolean, Date, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    users = relationship("User", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    # Matches the CHECK constraint in schema.sql
    role = Column(String(20), nullable=False)  # SUPERADMIN, DIRECTOR, PRINCIPAL, HOD, STAFF

    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    reports_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    date_joined = Column(Date, server_default=func.current_date())
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    department = relationship("Department", back_populates="users")
    # self-referencing relationship: this user's superior
    superior = relationship("User", remote_side=[id], backref="direct_reports")
