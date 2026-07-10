"""Tests for the extraction fallback and the shared-constants invariant."""
from app.agent import extraction


def test_empty_notes_short_circuit():
    """Blank notes never call the LLM and return an empty summary."""
    result = extraction.extract_interaction("   ")
    assert result.summary == ""


def test_extraction_degrades_gracefully_on_llm_error(monkeypatch):
    """A Groq outage/rate-limit must degrade (raw notes -> summary), not crash."""

    class _Boom:
        def with_structured_output(self, *a, **k):
            return self

        def invoke(self, *a, **k):
            raise RuntimeError("groq is down")

    monkeypatch.setattr(extraction, "get_chat_llm", lambda *a, **k: _Boom())

    result = extraction.extract_interaction("Met Dr. Nair, discussed Cardiozen, left 5 samples.")
    assert result.summary.startswith("Met Dr. Nair")  # raw notes preserved
    assert result.sentiment == "NEUTRAL"
    assert result.key_topics == []


def test_enum_constants_are_single_source_of_truth():
    """tools + routers must reference the SAME constants object (no drift)."""
    from app import constants
    from app.agent import tools
    from app.routers import interactions

    assert tools.VALID_TYPES is constants.VALID_TYPES
    assert interactions.VALID_TYPES is constants.VALID_TYPES
