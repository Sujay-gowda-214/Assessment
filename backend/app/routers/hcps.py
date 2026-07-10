"""HCP endpoints — used to populate the form's HCP selector."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import HCP
from ..schemas import HCPCreate, HCPOut

router = APIRouter(prefix="/api/hcps", tags=["hcps"])


@router.get("", response_model=list[HCPOut])
def list_hcps(db: Session = Depends(get_db)):
    return db.scalars(select(HCP).order_by(HCP.name)).all()


@router.post("", response_model=HCPOut, status_code=201)
def create_hcp(payload: HCPCreate, db: Session = Depends(get_db)):
    hcp = HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


@router.get("/{hcp_id}", response_model=HCPOut)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = db.get(HCP, hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp
