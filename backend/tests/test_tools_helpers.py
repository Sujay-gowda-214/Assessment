"""Unit tests for the agent tool helpers (pure logic, no LLM)."""
from datetime import date

from app.agent.tools import _parse_date, _resolve_hcp
from app.database import SessionLocal


def test_parse_date_accepts_multiple_formats():
    assert _parse_date("2026-07-10") == date(2026, 7, 10)
    assert _parse_date("10/07/2026") == date(2026, 7, 10)
    assert _parse_date("10-07-2026") == date(2026, 7, 10)


def test_parse_date_rejects_blank_and_garbage():
    assert _parse_date("") is None
    assert _parse_date("   ") is None
    assert _parse_date("not-a-date") is None


def test_resolve_hcp_matches_partial_first_and_surname():
    db = SessionLocal()
    try:
        assert _resolve_hcp(db, "Dr. Nair").name == "Dr. Meera Nair"      # honorific + surname
        assert _resolve_hcp(db, "meera").name == "Dr. Meera Nair"          # first name only
        assert _resolve_hcp(db, "iyer").name == "Dr. Rajesh Iyer"          # surname only
    finally:
        db.close()


def test_resolve_hcp_returns_none_when_no_match():
    db = SessionLocal()
    try:
        assert _resolve_hcp(db, "") is None
        assert _resolve_hcp(db, "Dr. Nonexistent Zzz") is None
    finally:
        db.close()
