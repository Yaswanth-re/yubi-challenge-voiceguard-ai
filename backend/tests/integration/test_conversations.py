import pytest
from datetime import datetime, timezone


@pytest.mark.asyncio
async def test_ingest_event(client, auth_headers):
    response = await client.post("/api/v1/conversations/events", headers=auth_headers, json={
        "event_id": "evt_test_001",
        "conversation_id": "conv_test_001",
        "agent_id": "test_agent_1",
        "agent_version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "speaker": "assistant",
        "transcript": "Hello, I am an AI assistant. How can I help you today?",
        "metadata": {"channel": "voice", "language": "en"},
    })
    assert response.status_code == 202
    data = response.json()
    assert data["status"] in ("accepted", "duplicate")
    assert data["event_id"] == "evt_test_001"


@pytest.mark.asyncio
async def test_duplicate_event_idempotency(client, auth_headers):
    """INVARIANT 1: Duplicate event IDs must not create duplicate events."""
    event = {
        "event_id": "evt_idempotent_001",
        "conversation_id": "conv_idempotent_001",
        "agent_id": "test_agent_idem",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "speaker": "user",
        "transcript": "Test message",
    }
    # First ingest
    r1 = await client.post("/api/v1/conversations/events", headers=auth_headers, json=event)
    # Second ingest same event
    r2 = await client.post("/api/v1/conversations/events", headers=auth_headers, json=event)
    assert r1.status_code == 202
    assert r2.status_code == 202
    assert r2.json()["status"] == "duplicate"


@pytest.mark.asyncio
async def test_batch_ingest(client, auth_headers):
    events = [
        {"event_id": f"evt_batch_{i:03d}", "conversation_id": "conv_batch_001",
         "agent_id": "batch_agent", "timestamp": datetime.now(timezone.utc).isoformat(),
         "speaker": "assistant" if i % 2 == 0 else "user",
         "transcript": f"Turn {i} message."}
        for i in range(5)
    ]
    response = await client.post("/api/v1/conversations/batch", headers=auth_headers, json={"events": events})
    assert response.status_code == 202
    assert response.json()["total"] == 5


@pytest.mark.asyncio
async def test_list_conversations(client, auth_headers):
    response = await client.get("/api/v1/conversations", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_input_validation_missing_field(client, auth_headers):
    response = await client.post("/api/v1/conversations/events", headers=auth_headers, json={
        "event_id": "evt_invalid",
        # Missing required fields
    })
    assert response.status_code == 422
