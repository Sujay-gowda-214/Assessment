"""End-to-end API tests via TestClient (no Groq key required)."""


def test_health_reports_llm_disabled_in_tests(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["llm_enabled"] is False


def test_list_hcps(client):
    r = client.get("/api/hcps")
    assert r.status_code == 200
    assert len(r.json()) >= 2


def test_create_update_delete_interaction(client):
    hid = client.get("/api/hcps").json()[0]["id"]

    # create without AI (manual summary supplied, use_ai off)
    r = client.post(
        "/api/interactions",
        json={
            "hcp_id": hid,
            "interaction_type": "call",  # lowercase -> should be normalised
            "raw_notes": "Quick note",
            "summary": "Manual summary",
            "use_ai": False,
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["interaction_type"] == "CALL"
    assert body["hcp_name"]  # eager-loaded relationship name present
    iid = body["id"]

    # update sentiment (lowercase -> normalised to upper)
    r2 = client.put(f"/api/interactions/{iid}", json={"sentiment": "positive"})
    assert r2.status_code == 200
    assert r2.json()["sentiment"] == "POSITIVE"

    # delete
    assert client.delete(f"/api/interactions/{iid}").status_code == 204
    # gone
    assert client.get(f"/api/interactions/{iid}").status_code == 404


def test_create_interaction_unknown_hcp_404(client):
    r = client.post(
        "/api/interactions",
        json={"hcp_id": 999999, "raw_notes": "x", "summary": "s", "use_ai": False},
    )
    assert r.status_code == 404


def test_ai_requested_without_key_returns_helpful_400(client):
    """use_ai on + notes + no manual summary, but no key -> actionable 400."""
    hid = client.get("/api/hcps").json()[0]["id"]
    r = client.post(
        "/api/interactions",
        json={"hcp_id": hid, "raw_notes": "Met the doctor about pricing", "use_ai": True},
    )
    assert r.status_code == 400
    assert "GROQ_API_KEY" in r.json()["detail"]


def test_followups_endpoint_returns_list(client):
    r = client.get("/api/followups")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_mark_followup_done(client):
    from app.database import SessionLocal
    from app.models import FollowUp

    hid = client.get("/api/hcps").json()[0]["id"]
    db = SessionLocal()
    try:
        fu = FollowUp(hcp_id=hid, task="Send pricing sheet", status="PENDING")
        db.add(fu)
        db.commit()
        db.refresh(fu)
        fid = fu.id
    finally:
        db.close()

    # mark done (lowercase -> normalised)
    r = client.patch(f"/api/followups/{fid}", json={"status": "done"})
    assert r.status_code == 200
    assert r.json()["status"] == "DONE"

    # it no longer appears among PENDING
    pending = client.get("/api/followups?status=PENDING").json()
    assert all(f["id"] != fid for f in pending)

    # invalid status rejected, unknown id -> 404
    assert client.patch(f"/api/followups/{fid}", json={"status": "BOGUS"}).status_code == 400
    assert client.patch("/api/followups/999999", json={"status": "DONE"}).status_code == 404
