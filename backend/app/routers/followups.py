"""Follow-up endpoints.

Follow-ups are created by the agent's ``schedule_followup`` tool. This router
exposes them over REST so the UI can actually surface what was scheduled —
previously they were write-only, visible only as a count inside sales insights.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..constants import VALID_FOLLOWUP_STATUSES
from ..database import get_db
from ..models import FollowUp
from ..schemas import FollowUpOut, FollowUpUpdate

router = APIRouter(prefix="/api/followups", tags=["followups"])


@router.get("", response_model=list[FollowUpOut])
def list_followups(
    hcp_id: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    """List follow-ups (most recent first), optionally filtered by HCP or status."""
    stmt = select(FollowUp).order_by(FollowUp.id.desc())
    if hcp_id:
        stmt = stmt.where(FollowUp.hcp_id == hcp_id)
    if status:
        stmt = stmt.where(FollowUp.status == status.strip().upper())
    return db.scalars(stmt).all()


@router.patch("/{followup_id}", response_model=FollowUpOut)
def update_followup(
    followup_id: int, payload: FollowUpUpdate, db: Session = Depends(get_db)
):
    """Update a follow-up — e.g. mark it done (status='DONE')."""
    fu = db.get(FollowUp, followup_id)
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")

    updates = payload.model_dump(exclude_unset=True)
    if updates.get("status"):
        normalized = updates["status"].strip().upper()
        if normalized not in VALID_FOLLOWUP_STATUSES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status '{updates['status']}'. Use one of: "
                + ", ".join(sorted(VALID_FOLLOWUP_STATUSES)),
            )
        updates["status"] = normalized

    for key, value in updates.items():
        setattr(fu, key, value)
    db.commit()
    db.refresh(fu)
    return fu
