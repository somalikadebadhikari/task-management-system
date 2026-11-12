"""Progress updates and proof files.

The person a task is given to can post updates while the task is open: a note, an optional
percentage, an optional link (e.g. a shared drive folder) and up to MAX_FILES proof files.
Anyone who can see the task can read the updates and download the files.
Files are kept in the database (task_proof_files.data) so they survive redeploys on hosts
whose disk is wiped on restart."""
import os
import uuid
from typing import List, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session, undefer

from app.database import get_db
from app.models import TaskAttachment, TaskStatusLog, TaskUpdate, User
from app.models.task import utcnow
from app.routers.tasks import OPEN_STATUSES, get_task_or_404, update_out
from app.schemas.task import UpdateOut
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/tasks", tags=["Progress and proof"])

MAX_FILES = 5
MAX_BYTES = 5 * 1024 * 1024          # 5 MB per file
# The type we send back is decided by the extension, never by what the browser claimed on upload.
ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt": "text/plain", ".csv": "text/csv",
}


def _clean_name(raw: str) -> str:
    name = os.path.basename((raw or "").replace("\\", "/")).strip()
    return name[-255:] if len(name) > 255 else name


@router.post("/{task_id}/updates", response_model=UpdateOut, status_code=status.HTTP_201_CREATED)
def post_update(
    task_id: uuid.UUID,
    note: str = Form(""),
    progress_percent: Optional[int] = Form(None, ge=0, le=100),
    link: Optional[str] = Form(None),
    files: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    """Post a progress update on a task given to you. Send as multipart/form-data.
    If the task has not been started yet, posting an update starts it (moves it to IN_PROGRESS)."""
    task = get_task_or_404(db, me, task_id)
    if me.id != task.assignee_id:
        raise HTTPException(status_code=403, detail="Only the person this task is given to can post progress.")
    if task.status not in OPEN_STATUSES:
        raise HTTPException(status_code=400, detail="This task has been submitted, so progress can no longer be added. "
                                                    "If it is sent back for rework you can post again.")

    note = (note or "").strip()
    link = (link or "").strip() or None
    if link and (len(link) > 500 or not link.lower().startswith(("http://", "https://"))):
        raise HTTPException(status_code=422, detail="The link must start with http:// or https:// and be under 500 characters.")

    files = [f for f in files if f.filename]          # browsers send an empty part when no file is chosen
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"You can attach up to {MAX_FILES} files at a time.")
    if not note and not files and not link:
        raise HTTPException(status_code=400, detail="Write a note, add a link, or attach proof.")

    stored = []
    for f in files:
        name = _clean_name(f.filename)
        ext = os.path.splitext(name)[1].lower()
        if ext not in ALLOWED_TYPES:
            raise HTTPException(status_code=400, detail=f"{name}: this type of file is not accepted. "
                                                        "Use PDF, an image, Word, Excel, PowerPoint, text or CSV.")
        data = f.file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(status_code=413, detail=f"{name} is larger than {MAX_BYTES // (1024 * 1024)} MB.")
        if not data:
            raise HTTPException(status_code=400, detail=f"{name} is empty.")
        stored.append((name, ALLOWED_TYPES[ext], data))

    now = utcnow()
    upd = TaskUpdate(task_id=task.id, author_id=me.id, note=note, progress_percent=progress_percent,
                     link=link, created_at=now)
    for name, ctype, data in stored:
        upd.attachments.append(TaskAttachment(task_id=task.id, filename=name, content_type=ctype,
                                              size_bytes=len(data), data=data, uploaded_at=now))
    db.add(upd)

    if task.status == "ASSIGNED":                      # reporting progress means work has started
        task.status = "IN_PROGRESS"
        db.add(TaskStatusLog(task_id=task.id, old_status="ASSIGNED", new_status="IN_PROGRESS",
                             changed_by=me.id, changed_at=now))
    db.commit()
    db.refresh(upd)
    return update_out(upd)


@router.get("/{task_id}/attachments/{attachment_id}")
def download_attachment(
    task_id: uuid.UUID,
    attachment_id: uuid.UUID,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    """Download a proof file. Anyone who can see the task can download its files."""
    task = get_task_or_404(db, me, task_id)
    att = (db.query(TaskAttachment).options(undefer(TaskAttachment.data))
           .filter(TaskAttachment.id == attachment_id, TaskAttachment.task_id == task.id).first())
    if att is None:
        raise HTTPException(status_code=404, detail="File not found")
    return Response(
        content=att.data,
        media_type=att.content_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(att.filename)}",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
