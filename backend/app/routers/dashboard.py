from fastapi import APIRouter, Depends
from app.models import User
from app.services.auth_service import require_role, get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboards"])


@router.get("/director")
def director_dashboard(user: User = Depends(require_role("DIRECTOR"))):
    return {"message": f"Welcome, Director {user.name}", "scope": "institution-wide"}


@router.get("/principal")
def principal_dashboard(user: User = Depends(require_role("PRINCIPAL"))):
    return {"message": f"Welcome, Principal {user.name}", "scope": "institution-level rollup"}


@router.get("/hod")
def hod_dashboard(user: User = Depends(require_role("HOD"))):
    return {"message": f"Welcome, HoD {user.name}", "scope": "department task board"}


@router.get("/staff")
def staff_dashboard(user: User = Depends(require_role("STAFF"))):
    return {"message": f"Welcome, {user.name}", "scope": "personal task list"}


@router.get("/whoami")
def whoami(user: User = Depends(get_current_user)):
    """Any logged-in user can call this -- useful for the frontend to decide which
    dashboard route to redirect to right after login."""
    return {"id": str(user.id), "name": user.name, "role": user.role}
