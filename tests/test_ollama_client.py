
from unittest.mock import Mock

import httpx
import pytest

from app.llm.ollama_client import chat


def test_successful_ollama_response(monkeypatch):
    expected_data = {
        "message": {
            "role": "assistant",
            "content": "You have an RTX 5070.",
        }
    }

    mock_response = Mock()
    mock_response.json.return_value = expected_data

    monkeypatch.setattr(
        "app.llm.ollama_client.httpx.post",
        lambda *args, **kwargs: mock_response,
    )

    result = chat(
        messages=[{"role": "user", "content": "What GPU do I have?"}]
    )

    assert result == expected_data
    mock_response.raise_for_status.assert_called_once()


def test_ollama_connection_error(monkeypatch):
    def mock_post(*args, **kwargs):
        raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(
        "app.llm.ollama_client.httpx.post",
        mock_post,
    )

    with pytest.raises(RuntimeError, match="Ollama is not running"):
        chat(messages=[])


def test_ollama_timeout(monkeypatch):
    def mock_post(*args, **kwargs):
        raise httpx.TimeoutException("Request timed out")

    monkeypatch.setattr(
        "app.llm.ollama_client.httpx.post",
        mock_post,
    )

    with pytest.raises(RuntimeError, match="request timed out"):
        chat(messages=[])


def test_ollama_http_error(monkeypatch):
    mock_response = Mock()

    mock_response.raise_for_status.side_effect = (
        httpx.HTTPStatusError(
            "Internal Server Error",
            request=httpx.Request("POST", "http://localhost:11434/api/chat"),
            response=httpx.Response(500),
        )
    )

    monkeypatch.setattr(
        "app.llm.ollama_client.httpx.post",
        lambda *args, **kwargs: mock_response,
    )

    with pytest.raises(RuntimeError, match="Could not communicate with Ollama"):
        chat(messages=[])


def test_invalid_json_response(monkeypatch):
    mock_response = Mock()
    mock_response.json.side_effect = ValueError("Invalid JSON")

    monkeypatch.setattr(
        "app.llm.ollama_client.httpx.post",
        lambda *args, **kwargs: mock_response,
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        chat(messages=[])


def test_unexpected_response_format(monkeypatch):
    mock_response = Mock()
    mock_response.json.return_value = ["unexpected", "response"]

    monkeypatch.setattr(
        "app.llm.ollama_client.httpx.post",
        lambda *args, **kwargs: mock_response,
    )

    with pytest.raises(RuntimeError, match="unexpected response format"):
        chat(messages=[])
