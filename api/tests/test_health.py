# Tests for health.py: the model call against a fake HTTP server, and the whole report on Postgres.
from collections.abc import Mapping

import httpx2
import pytest
from anthropic import Anthropic
from fastapi.testclient import TestClient

from api import health, settings
from api.main import app

MESSAGE = {
    "id": "msg_1",
    "type": "message",
    "role": "assistant",
    "model": "m",
    "content": [{"type": "text", "text": "ok"}],
    "stop_reason": "end_turn",
    "stop_sequence": None,
    "usage": {"input_tokens": 1, "output_tokens": 1},
}


def model_client(status: int, body: Mapping[str, object]) -> Anthropic:
    # The Anthropic SDK is built on httpx2, so the fake server is too.
    transport = httpx2.MockTransport(lambda request: httpx2.Response(status, json=body))
    http_client = httpx2.Client(transport=transport)
    return Anthropic(api_key="test", http_client=http_client, max_retries=0)


def test_llm_status_is_ok_when_the_model_answers() -> None:
    assert health.llm_status(model_client(200, MESSAGE)) == "ok"


def test_llm_status_says_what_went_wrong() -> None:
    error = {"type": "error", "error": {"type": "authentication_error", "message": "bad key"}}
    status = health.llm_status(model_client(401, error))
    assert status.startswith("error:")
    assert "bad key" in status


@pytest.mark.usefixtures("database")
def test_check_is_ok_on_postgres_without_calling_the_model() -> None:
    report = health.check(now=0.0)
    assert report == {
        "ok": True,
        "model": settings.MODEL,
        "db": "ok",
        "sql_runner": "ok",
        "llm": "replay",
    }


@pytest.mark.usefixtures("database")
def test_a_good_deep_check_is_kept_for_the_cache_window() -> None:
    health.check(now=100.0)
    assert health._deep_cache["at"] == 100.0
    health.check(now=100.0 + settings.HEALTH_DEEP_CACHE_S - 1)
    assert health._deep_cache["at"] == 100.0
    health.check(now=100.0 + settings.HEALTH_DEEP_CACHE_S + 1)
    assert health._deep_cache["at"] == 100.0 + settings.HEALTH_DEEP_CACHE_S + 1


@pytest.mark.usefixtures("database")
def test_the_health_route_is_open_and_says_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True
