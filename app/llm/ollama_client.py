
import httpx


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen3:8b"
REQUEST_TIMEOUT = 120


def chat(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """
    Send a conversation to the local Ollama model.

    Args:
        messages: Conversation history.
        tools: Optional tool definitions.

    Returns:
        Ollama API response as a dictionary.

    Raises:
        RuntimeError: If communication with Ollama fails
                      or its response is invalid.
    """

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "think": False,
    }

    if tools:
        payload["tools"] = tools

    try:
        response = httpx.post(
            OLLAMA_URL,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

    except httpx.TimeoutException as exc:
        raise RuntimeError(
            "Ollama request timed out. Please try again."
        ) from exc

    except httpx.ConnectError as exc:
        raise RuntimeError(
            "Ollama is not running or cannot be reached. "
            "Start the Ollama service and try again."
        ) from exc

    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"Could not communicate with Ollama: {exc}"
        ) from exc

    try:
        data = response.json()

    except ValueError as exc:
        raise RuntimeError(
            "Ollama returned an invalid JSON response."
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(
            "Ollama returned an unexpected response format."
        )

    return data
