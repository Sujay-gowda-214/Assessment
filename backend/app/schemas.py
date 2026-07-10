"""Pydantic request/response schemas."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# HCP
# ---------------------------------------------------------------------------


class HCPBase(BaseModel):
    name: str
    specialty: str = ""
    institution: str = ""
    location: str = ""
    email: str = ""
    phone: str = ""
    segment: str = "B"
    notes: str = ""


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Interaction
# ---------------------------------------------------------------------------


class SampleItem(BaseModel):
    product: str
    quantity: int = 0


class InteractionCreate(BaseModel):
    """Payload from the structured Log Interaction form.

    If `use_ai` is true and structured fields are left blank, the backend runs
    the LLM extraction over `raw_notes` to populate summary / topics / etc.
    """

    hcp_id: int
    interaction_type: str = "VISIT"
    interaction_date: date | None = None
    raw_notes: str = ""

    summary: str | None = None
    key_topics: list[str] | None = None
    products_discussed: list[str] | None = None
    samples_distributed: list[SampleItem] | None = None
    sentiment: str | None = None
    outcome: str | None = None
    follow_up_needed: bool | None = None
    follow_up_date: date | None = None

    use_ai: bool = True


class InteractionUpdate(BaseModel):
    interaction_type: str | None = None
    interaction_date: date | None = None
    raw_notes: str | None = None
    summary: str | None = None
    key_topics: list[str] | None = None
    products_discussed: list[str] | None = None
    samples_distributed: list[SampleItem] | None = None
    sentiment: str | None = None
    outcome: str | None = None
    follow_up_needed: bool | None = None
    follow_up_date: date | None = None


class InteractionOut(BaseModel):
    id: int
    hcp_id: int
    hcp_name: str | None = None
    interaction_type: str
    interaction_date: date | None = None
    raw_notes: str = ""
    summary: str = ""
    key_topics: list = Field(default_factory=list)
    products_discussed: list = Field(default_factory=list)
    samples_distributed: list = Field(default_factory=list)
    sentiment: str = "NEUTRAL"
    outcome: str = ""
    follow_up_needed: bool = False
    follow_up_date: date | None = None
    created_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Follow-up
# ---------------------------------------------------------------------------


class FollowUpOut(BaseModel):
    id: int
    hcp_id: int
    interaction_id: int | None = None
    task: str
    due_date: date | None = None
    status: str
    model_config = ConfigDict(from_attributes=True)


class FollowUpUpdate(BaseModel):
    """Partial update for a follow-up (e.g. marking it done)."""

    task: str | None = None
    due_date: date | None = None
    status: str | None = None


# ---------------------------------------------------------------------------
# Agent chat
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"


class ToolInvocation(BaseModel):
    name: str
    args: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    reply: str
    thread_id: str
    tool_calls: list[ToolInvocation] = Field(default_factory=list)
