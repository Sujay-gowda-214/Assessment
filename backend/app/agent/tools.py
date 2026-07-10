"""The tools the LangGraph agent can call.

Six sales-oriented tools (the assignment requires a minimum of five, two of
which must be Log Interaction and Edit Interaction):

  1. log_interaction     — capture a NEW interaction (LLM summary + extraction)   [REQUIRED]
  2. edit_interaction    — modify a field on an existing interaction              [REQUIRED]
  3. get_hcp_details     — look up an HCP profile + recent activity
  4. list_interactions   — review interaction history (filterable)
  5. schedule_followup   — create a follow-up reminder for an HCP
  6. get_sales_insights  — aggregate analytics for coaching / territory planning

Each tool opens its own short-lived DB session so it is safe to call from the
graph regardless of request context.
"""
import re
from collections import Counter
from datetime import date, datetime

from langchain_core.tools import tool
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from ..constants import DEFAULT_INTERACTION_TYPE, VALID_TYPES
from ..database import SessionLocal
from ..models import FollowUp, HCP, Interaction
from .extraction import extract_interaction


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
_HONORIFICS = {"dr", "dr.", "doctor", "prof", "prof.", "mr", "mr.", "ms", "ms.", "mrs", "mrs."}


def _resolve_hcp(db, hcp_name: str) -> HCP | None:
    """Best-effort case-insensitive match of an HCP by (partial) name.

    Handles partials like "Dr. Nair" → "Dr. Meera Nair": after an exact and a
    plain-substring attempt, it matches on individual name tokens (ignoring
    honorifics), so first-name-only, surname-only and out-of-order queries work.
    """
    name = (hcp_name or "").strip().lower()
    if not name:
        return None

    # 1) exact, then 2) contiguous substring
    exact = db.scalars(select(HCP).where(func.lower(HCP.name) == name)).first()
    if exact:
        return exact
    sub = db.scalars(select(HCP).where(func.lower(HCP.name).like(f"%{name}%"))).first()
    if sub:
        return sub

    # 3) token-based: all meaningful query tokens present in the HCP name
    tokens = [t for t in re.split(r"\s+", name) if t not in _HONORIFICS and len(t) > 1]
    if not tokens:
        return None
    candidates = db.scalars(select(HCP)).all()
    for h in candidates:
        hn = h.name.lower()
        if all(tok in hn for tok in tokens):
            return h
    # 4) fall back to a surname match (last token)
    surname = tokens[-1]
    for h in candidates:
        if surname in h.name.lower():
            return h
    return None


def _parse_date(value: str) -> date | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


# --------------------------------------------------------------------------- #
# 1. LOG INTERACTION  (required)
# --------------------------------------------------------------------------- #
@tool
def log_interaction(
    hcp_name: str,
    notes: str,
    interaction_type: str = "VISIT",
    interaction_date: str = "",
) -> str:
    """Log a NEW interaction with a Healthcare Professional (HCP).

    Runs an LLM over `notes` to auto-generate a summary and extract key topics,
    products discussed, samples distributed, sentiment and follow-up need.

    Args:
        hcp_name: Name of the HCP, e.g. "Dr. Meera Nair" (partial names match).
        notes: The rep's free-text description of what happened.
        interaction_type: VISIT, CALL, EMAIL, VIRTUAL or CONFERENCE.
        interaction_date: ISO date YYYY-MM-DD; defaults to today when empty.
    """
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_name)
        if not hcp:
            return (
                f"No HCP found matching '{hcp_name}'. Please confirm the name — "
                "you can also ask me to list known HCPs."
            )

        extracted = extract_interaction(notes)
        itype = (interaction_type or "").upper()
        if itype not in VALID_TYPES:
            itype = (
                extracted.suggested_interaction_type
                if extracted.suggested_interaction_type in VALID_TYPES
                else DEFAULT_INTERACTION_TYPE
            )

        row = Interaction(
            hcp_id=hcp.id,
            interaction_type=itype,
            interaction_date=_parse_date(interaction_date) or date.today(),
            raw_notes=notes,
            summary=extracted.summary,
            key_topics=extracted.key_topics,
            products_discussed=extracted.products_discussed,
            samples_distributed=[s.model_dump() for s in extracted.samples_distributed],
            sentiment=extracted.sentiment,
            outcome=extracted.outcome,
            follow_up_needed=extracted.follow_up_needed,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

        topics = ", ".join(row.key_topics) or "—"
        products = ", ".join(row.products_discussed) or "—"
        return (
            f"✅ Logged interaction #{row.id} with {hcp.name} ({hcp.specialty}) "
            f"on {row.interaction_date} [{row.interaction_type}].\n"
            f"• Summary: {row.summary}\n"
            f"• Topics: {topics}\n"
            f"• Products: {products}\n"
            f"• Sentiment: {row.sentiment}"
            + ("\n• ⚑ Follow-up recommended." if row.follow_up_needed else "")
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# 2. EDIT INTERACTION  (required)
# --------------------------------------------------------------------------- #
@tool
def edit_interaction(interaction_id: int, field: str, value: str) -> str:
    """Edit / correct a single field on an existing interaction.

    Args:
        interaction_id: Numeric id of the interaction to modify.
        field: One of: summary, interaction_type, sentiment, outcome,
               products_discussed, key_topics, follow_up_needed,
               follow_up_date, interaction_date.
        value: New value. For list fields (products_discussed, key_topics) pass a
               comma-separated string. For follow_up_needed pass true/false. For
               date fields use YYYY-MM-DD.
    """
    db = SessionLocal()
    try:
        row = db.get(Interaction, interaction_id)
        if not row:
            return f"No interaction found with id {interaction_id}."

        field = (field or "").strip().lower()
        allowed = {
            "summary", "interaction_type", "sentiment", "outcome",
            "products_discussed", "key_topics", "follow_up_needed",
            "follow_up_date", "interaction_date",
        }
        if field not in allowed:
            return f"Cannot edit '{field}'. Editable fields: {', '.join(sorted(allowed))}."

        if field in {"products_discussed", "key_topics"}:
            new_val = [v.strip() for v in value.split(",") if v.strip()]
        elif field == "follow_up_needed":
            new_val = value.strip().lower() in {"true", "yes", "1", "y"}
        elif field in {"follow_up_date", "interaction_date"}:
            parsed = _parse_date(value)
            if parsed is None and value.strip():
                return f"Could not parse date '{value}'. Use YYYY-MM-DD."
            new_val = parsed
        elif field in {"interaction_type", "sentiment"}:
            new_val = value.strip().upper()
        else:
            new_val = value.strip()

        setattr(row, field, new_val)
        db.commit()
        db.refresh(row)
        return f"✏️ Updated interaction #{row.id}: {field} → {getattr(row, field)!r}."
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# 3. GET HCP DETAILS
# --------------------------------------------------------------------------- #
@tool
def get_hcp_details(hcp_name: str) -> str:
    """Look up an HCP's profile and a snapshot of their recent interactions.

    Args:
        hcp_name: Name (partial allowed) of the Healthcare Professional.
    """
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_name)
        if not hcp:
            return f"No HCP found matching '{hcp_name}'."

        recent = db.scalars(
            select(Interaction)
            .where(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.interaction_date.desc(), Interaction.id.desc())
            .limit(3)
        ).all()

        # Count with a COUNT query rather than len(hcp.interactions), which would
        # load every interaction row into memory just to size the list.
        total = db.scalar(
            select(func.count()).select_from(Interaction).where(Interaction.hcp_id == hcp.id)
        ) or 0

        lines = [
            f"👤 {hcp.name} — {hcp.specialty or 'Unknown specialty'} (Segment {hcp.segment})",
            f"   {hcp.institution or '—'}, {hcp.location or '—'}",
            f"   {hcp.email or '—'} | {hcp.phone or '—'}",
            f"   Total interactions on record: {total}",
        ]
        if recent:
            lines.append("   Recent:")
            for r in recent:
                lines.append(
                    f"     #{r.id} {r.interaction_date} [{r.interaction_type}] "
                    f"{r.sentiment} — {r.summary[:90]}"
                )
        else:
            lines.append("   No interactions logged yet.")
        return "\n".join(lines)
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# 4. LIST INTERACTIONS
# --------------------------------------------------------------------------- #
@tool
def list_interactions(hcp_name: str = "", limit: int = 5, interaction_type: str = "") -> str:
    """List recent interactions, optionally filtered by HCP name and/or type.

    Args:
        hcp_name: If given, only this HCP's interactions (partial match).
        limit: Max rows to return (default 5).
        interaction_type: Optional filter — VISIT, CALL, EMAIL, VIRTUAL, CONFERENCE.
    """
    db = SessionLocal()
    try:
        stmt = (
            select(Interaction)
            .options(selectinload(Interaction.hcp))  # eager-load for r.hcp.name below
            .order_by(Interaction.interaction_date.desc(), Interaction.id.desc())
        )
        if hcp_name.strip():
            hcp = _resolve_hcp(db, hcp_name)
            if not hcp:
                return f"No HCP found matching '{hcp_name}'."
            stmt = stmt.where(Interaction.hcp_id == hcp.id)
        if interaction_type.strip():
            stmt = stmt.where(Interaction.interaction_type == interaction_type.strip().upper())

        rows = db.scalars(stmt.limit(max(1, min(limit, 25)))).all()
        if not rows:
            return "No interactions found for that query."

        out = [f"Found {len(rows)} interaction(s):"]
        for r in rows:
            out.append(
                f"  #{r.id} • {r.hcp.name} • {r.interaction_date} [{r.interaction_type}] "
                f"• {r.sentiment} • {r.summary[:80]}"
            )
        return "\n".join(out)
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# 5. SCHEDULE FOLLOW-UP
# --------------------------------------------------------------------------- #
@tool
def schedule_followup(hcp_name: str, task: str, due_date: str = "") -> str:
    """Create a follow-up task / reminder for an HCP.

    Args:
        hcp_name: HCP the follow-up is for (partial match).
        task: What needs to be done, e.g. "Share phase-III efficacy data".
        due_date: When it's due (YYYY-MM-DD). Optional.
    """
    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, hcp_name)
        if not hcp:
            return f"No HCP found matching '{hcp_name}'."

        fu = FollowUp(
            hcp_id=hcp.id,
            task=task.strip(),
            due_date=_parse_date(due_date),
            status="PENDING",
        )
        db.add(fu)
        db.commit()
        db.refresh(fu)
        when = f" (due {fu.due_date})" if fu.due_date else ""
        return f"📌 Follow-up #{fu.id} created for {hcp.name}{when}: {fu.task}"
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# 6. GET SALES INSIGHTS
# --------------------------------------------------------------------------- #
@tool
def get_sales_insights(hcp_name: str = "") -> str:
    """Aggregate sales analytics — sentiment mix, most-discussed products,
    interaction-type breakdown and pending follow-ups. Global by default, or
    scoped to a single HCP.

    Args:
        hcp_name: Optional — scope insights to one HCP (partial match).
    """
    db = SessionLocal()
    try:
        stmt = select(Interaction)
        scope = "across all HCPs"
        hcp = None
        if hcp_name.strip():
            hcp = _resolve_hcp(db, hcp_name)
            if not hcp:
                return f"No HCP found matching '{hcp_name}'."
            stmt = stmt.where(Interaction.hcp_id == hcp.id)
            scope = f"for {hcp.name}"

        rows = db.scalars(stmt).all()
        if not rows:
            return f"No interactions on record {scope}."

        by_type = Counter(r.interaction_type for r in rows)
        by_sentiment = Counter(r.sentiment for r in rows)
        products = Counter(p for r in rows for p in (r.products_discussed or []))

        fu_stmt = select(func.count()).select_from(FollowUp).where(FollowUp.status == "PENDING")
        if hcp:
            fu_stmt = fu_stmt.where(FollowUp.hcp_id == hcp.id)
        pending = db.scalar(fu_stmt) or 0

        def _fmt(counter: Counter) -> str:
            return ", ".join(f"{k} {v}" for k, v in counter.most_common()) or "—"

        top_products = ", ".join(f"{p} ({n})" for p, n in products.most_common(3)) or "—"
        return (
            f"📊 Insights {scope} — {len(rows)} interaction(s):\n"
            f"• By type: {_fmt(by_type)}\n"
            f"• Sentiment: {_fmt(by_sentiment)}\n"
            f"• Top products: {top_products}\n"
            f"• Pending follow-ups: {pending}"
        )
    finally:
        db.close()


# All tools the agent can use.
ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    get_hcp_details,
    list_interactions,
    schedule_followup,
    get_sales_insights,
]
