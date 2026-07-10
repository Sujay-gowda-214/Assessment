"""SQLAlchemy ORM models for the HCP CRM.

Three tables model the domain of a pharmaceutical field representative:
  - HCP          : the Healthcare Professional the rep engages with
  - Interaction  : a single logged engagement (visit / call / email ...)
  - FollowUp     : a scheduled task/reminder tied to an HCP
"""
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class HCP(Base):
    """A Healthcare Professional (doctor / pharmacist / specialist)."""

    __tablename__ = "hcps"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), index=True)
    specialty: Mapped[str] = mapped_column(String(100), default="")
    institution: Mapped[str] = mapped_column(String(200), default="")
    location: Mapped[str] = mapped_column(String(120), default="")
    email: Mapped[str] = mapped_column(String(150), default="")
    phone: Mapped[str] = mapped_column(String(50), default="")
    # Sales prioritisation tier: A (high value) / B / C
    segment: Mapped[str] = mapped_column(String(10), default="B")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    interactions: Mapped[list["Interaction"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan", order_by="Interaction.id.desc()"
    )
    followups: Mapped[list["FollowUp"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    """A single logged engagement with an HCP.

    Free-text `raw_notes` are enriched by the LLM into `summary`, `key_topics`,
    `products_discussed`, `sentiment`, etc. (see agent/extraction.py).
    """

    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id"), index=True)

    interaction_type: Mapped[str] = mapped_column(String(30), default="VISIT")  # VISIT/CALL/EMAIL/VIRTUAL/CONFERENCE
    interaction_date: Mapped[date] = mapped_column(Date, default=date.today)

    raw_notes: Mapped[str] = mapped_column(Text, default="")          # original rep input
    summary: Mapped[str] = mapped_column(Text, default="")            # LLM summary
    key_topics: Mapped[list] = mapped_column(JSON, default=list)      # LLM entity extraction
    products_discussed: Mapped[list] = mapped_column(JSON, default=list)
    samples_distributed: Mapped[list] = mapped_column(JSON, default=list)  # [{product, quantity}]
    sentiment: Mapped[str] = mapped_column(String(20), default="NEUTRAL")  # POSITIVE/NEUTRAL/NEGATIVE
    outcome: Mapped[str] = mapped_column(Text, default="")

    follow_up_needed: Mapped[bool] = mapped_column(Boolean, default=False)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    created_by: Mapped[str] = mapped_column(String(80), default="field_rep")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    hcp: Mapped["HCP"] = relationship(back_populates="interactions")


class FollowUp(Base):
    """A scheduled follow-up task/reminder for an HCP."""

    __tablename__ = "followups"

    id: Mapped[int] = mapped_column(primary_key=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id"), index=True)
    interaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("interactions.id"), nullable=True
    )
    task: Mapped[str] = mapped_column(Text)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING")  # PENDING/DONE
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    hcp: Mapped["HCP"] = relationship(back_populates="followups")
