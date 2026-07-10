"""Interaction endpoints — the REST side of the "Log Interaction" screen.

This powers the STRUCTURED FORM mode. It is still "AI-first": when the rep
submits free-text notes with `use_ai` enabled and no manual summary, the same
LLM extraction used by the chat agent enriches the record.
"""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..agent.extraction import extract_interaction
from ..agent.llm import LLMNotConfigured
from ..constants import DEFAULT_INTERACTION_TYPE, DEFAULT_SENTIMENT, VALID_TYPES
from ..database import get_db
from ..models import HCP, Interaction
from ..schemas import InteractionCreate, InteractionOut, InteractionUpdate

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


def _to_out(row: Interaction) -> InteractionOut:
    return InteractionOut(
        id=row.id,
        hcp_id=row.hcp_id,
        hcp_name=row.hcp.name if row.hcp else None,
        interaction_type=row.interaction_type,
        interaction_date=row.interaction_date,
        raw_notes=row.raw_notes or "",
        summary=row.summary or "",
        key_topics=row.key_topics or [],
        products_discussed=row.products_discussed or [],
        samples_distributed=row.samples_distributed or [],
        sentiment=row.sentiment or "NEUTRAL",
        outcome=row.outcome or "",
        follow_up_needed=bool(row.follow_up_needed),
        follow_up_date=row.follow_up_date,
        created_at=row.created_at,
    )


def _safe_extract(raw_notes: str):
    try:
        return extract_interaction(raw_notes)
    except LLMNotConfigured:
        raise HTTPException(
            status_code=400,
            detail="AI enrichment requested but GROQ_API_KEY is not set. "
            "Turn off 'Use AI' or add a key to backend/.env.",
        )


@router.get("", response_model=list[InteractionOut])
def list_interactions(hcp_id: int | None = None, db: Session = Depends(get_db)):
    stmt = (
        select(Interaction)
        .options(selectinload(Interaction.hcp))  # avoid N+1 when _to_out reads row.hcp.name
        .order_by(Interaction.id.desc())
    )
    if hcp_id:
        stmt = stmt.where(Interaction.hcp_id == hcp_id)
    return [_to_out(r) for r in db.scalars(stmt).all()]


@router.get("/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    row = db.get(Interaction, interaction_id)
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return _to_out(row)


@router.post("", response_model=InteractionOut, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    hcp = db.get(HCP, payload.hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    # Start from whatever the form supplied.
    fields = {
        "interaction_type": (payload.interaction_type or DEFAULT_INTERACTION_TYPE).upper(),
        "summary": (payload.summary or "").strip(),
        "key_topics": payload.key_topics or [],
        "products_discussed": payload.products_discussed or [],
        "samples_distributed": [s.model_dump() for s in (payload.samples_distributed or [])],
        "sentiment": (payload.sentiment or DEFAULT_SENTIMENT).upper(),
        "outcome": payload.outcome or "",
        "follow_up_needed": bool(payload.follow_up_needed),
    }

    # AI-first enrichment: only fill blanks the rep left empty.
    if payload.use_ai and payload.raw_notes.strip() and not fields["summary"]:
        ex = _safe_extract(payload.raw_notes)
        fields["summary"] = ex.summary
        fields["key_topics"] = fields["key_topics"] or ex.key_topics
        fields["products_discussed"] = fields["products_discussed"] or ex.products_discussed
        if not fields["samples_distributed"]:
            fields["samples_distributed"] = [s.model_dump() for s in ex.samples_distributed]
        if payload.sentiment is None:
            fields["sentiment"] = ex.sentiment
        if not fields["outcome"]:
            fields["outcome"] = ex.outcome
        if payload.follow_up_needed is None:
            fields["follow_up_needed"] = ex.follow_up_needed
        if fields["interaction_type"] == DEFAULT_INTERACTION_TYPE and ex.suggested_interaction_type in VALID_TYPES:
            fields["interaction_type"] = ex.suggested_interaction_type

    row = Interaction(
        hcp_id=payload.hcp_id,
        interaction_date=payload.interaction_date or date.today(),
        raw_notes=payload.raw_notes,
        **fields,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_out(row)


@router.put("/{interaction_id}", response_model=InteractionOut)
def update_interaction(
    interaction_id: int, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    row = db.get(Interaction, interaction_id)
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key in {"interaction_type", "sentiment"} and isinstance(value, str):
            value = value.upper()
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return _to_out(row)


@router.delete("/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    row = db.get(Interaction, interaction_id)
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")
    db.delete(row)
    db.commit()
