from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import User
from app.routers.tasks import subtree_ids
from app.schemas.users import Profile, TeamMember
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=Profile)
def my_profile(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    """Who you are, with the names the screens need (department and the person you report to)."""
    boss = db.query(User).filter(User.id == me.reports_to).first() if me.reports_to else None
    return Profile(
        id=me.id, name=me.name, email=me.email, role=me.role, department_id=me.department_id,
        department_name=me.department.name if me.department else None,
        reports_to=me.reports_to, reports_to_name=boss.name if boss else None,
        team_size=len(subtree_ids(db, me.id)), date_joined=me.date_joined,
    )


@router.get("/team", response_model=List[TeamMember])
def my_team(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    """Everyone who reports to you, directly or indirectly: the people you are allowed to assign tasks to."""
    ids = subtree_ids(db, me.id)
    if not ids:
        return []
    rows = (db.query(User).options(joinedload(User.department))
            .filter(User.id.in_(ids), User.is_active.is_(True)).order_by(User.name).all())
    return [TeamMember(id=u.id, name=u.name, email=u.email, role=u.role,
                       department=u.department.name if u.department else None, reports_to=u.reports_to)
            for u in rows]
