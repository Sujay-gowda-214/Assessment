"""LLM-powered summarization + entity extraction.

This is the "AI" that turns a rep's messy free-text notes into a structured
interaction record. It is reused by BOTH the LangGraph `log_interaction` tool
(chat mode) and the REST `POST /api/interactions` endpoint (form mode), so the
structured form and the conversational agent share one intelligence layer.
"""
from pydantic import BaseModel, Field

from ..config import settings
from .llm import get_chat_llm
from .prompts import EXTRACTION_INSTRUCTION


class SampleDrop(BaseModel):
    product: str = Field(description="Product/brand name that was sampled")
    quantity: int = Field(default=0, description="Number of samples left, if stated")


class ExtractedInteraction(BaseModel):
    """Schema the LLM is forced to fill via structured output."""

    summary: str = Field(description="2-3 sentence professional summary, third person")
    key_topics: list[str] = Field(default_factory=list, description="Key topics discussed")
    products_discussed: list[str] = Field(default_factory=list)
    samples_distributed: list[SampleDrop] = Field(default_factory=list)
    sentiment: str = Field(default="NEUTRAL", description="POSITIVE, NEUTRAL, or NEGATIVE")
    outcome: str = Field(default="", description="Concrete commercial next step / result")
    follow_up_needed: bool = Field(default=False)
    suggested_interaction_type: str = Field(
        default="VISIT", description="VISIT, CALL, EMAIL, VIRTUAL, or CONFERENCE"
    )


def extract_interaction(raw_notes: str) -> ExtractedInteraction:
    """Run the LLM over `raw_notes` and return a structured record.

    Falls back to a minimal record (never crashes the caller) if the model has
    trouble producing valid structured output.
    """
    notes = (raw_notes or "").strip()
    if not notes:
        return ExtractedInteraction(summary="")

    llm = get_chat_llm(model=settings.groq_extraction_model, temperature=0)
    structured_llm = llm.with_structured_output(ExtractedInteraction)
    try:
        result = structured_llm.invoke(EXTRACTION_INSTRUCTION.format(notes=notes))
        # Normalise enum-ish fields
        result.sentiment = (result.sentiment or "NEUTRAL").upper()
        result.suggested_interaction_type = (
            result.suggested_interaction_type or "VISIT"
        ).upper()
        return result
    except Exception:
        # Graceful degradation: keep the raw notes as the summary.
        preview = notes if len(notes) <= 240 else notes[:237] + "..."
        return ExtractedInteraction(summary=preview)
