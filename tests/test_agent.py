
import pytest

from app.llm import agent


def test_empty_question_rejected():
    with pytest.raises(ValueError):
        agent.ask_hardwaremind("")


def test_whitespace_question_rejected():
    with pytest.raises(ValueError):
        agent.ask_hardwaremind("   ")


def test_general_question_without_tool_call(monkeypatch):
    def fake_chat(messages, tools):
        return {
            "message": {
                "role": "assistant",
                "content": "A GPU processes graphics and parallel computations.",
            }
        }

    monkeypatch.setattr(agent, "chat", fake_chat)

    result = agent.ask_hardwaremind("What is a GPU?")

    assert "GPU" in result


def test_hardware_tool_execution(monkeypatch):
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": "call_123",
                        "function": {
                            "name": "get_cpu_info",
                            "arguments": {},
                        },
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Your CPU is an AMD Ryzen 7 5800X.",
            }
        },
    ]

    def fake_chat(messages, tools):
        return responses.pop(0)

    def fake_execute(tool_name):
        assert tool_name == "get_cpu_info"

        return {
            "success": True,
            "data": {
                "model": "AMD Ryzen 7 5800X",
                "cores": 8,
                "threads": 16,
            },
        }

    monkeypatch.setattr(agent, "chat", fake_chat)
    monkeypatch.setattr(agent, "execute_hardware_tool", fake_execute)

    result = agent.ask_hardwaremind("What CPU do I have?")

    assert "AMD Ryzen 7 5800X" in result


def test_unknown_tool_rejected(monkeypatch):
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "execute_shell_command",
                            "arguments": {},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "The requested tool is not allowed.",
            }
        },
    ]

    def fake_chat(messages, tools):
        return responses.pop(0)

    def fake_execute(tool_name):
        pytest.fail("An unapproved tool must never execute.")

    monkeypatch.setattr(agent, "chat", fake_chat)
    monkeypatch.setattr(agent, "execute_hardware_tool", fake_execute)

    result = agent.ask_hardwaremind("Run a shell command.")

    assert "not allowed" in result


def test_tool_arguments_rejected(monkeypatch):
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "get_cpu_info",
                            "arguments": {"command": "whoami"},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Invalid tool arguments.",
            }
        },
    ]

    def fake_chat(messages, tools):
        return responses.pop(0)

    def fake_execute(tool_name):
        pytest.fail("Tool with unexpected arguments must not execute.")

    monkeypatch.setattr(agent, "chat", fake_chat)
    monkeypatch.setattr(agent, "execute_hardware_tool", fake_execute)

    result = agent.ask_hardwaremind("Get CPU information.")

    assert "Invalid tool arguments" in result


def test_invalid_ollama_response_rejected(monkeypatch):
    monkeypatch.setattr(agent, "chat", lambda messages, tools: None)

    with pytest.raises(RuntimeError, match="Invalid response"):
        agent.ask_hardwaremind("What CPU do I have?")


def test_malformed_assistant_message_rejected(monkeypatch):
    monkeypatch.setattr(
        agent,
        "chat",
        lambda messages, tools: {"message": None},
    )

    with pytest.raises(RuntimeError, match="valid message"):
        agent.ask_hardwaremind("What CPU do I have?")


def test_malformed_tool_call_rejected(monkeypatch):
    monkeypatch.setattr(
        agent,
        "chat",
        lambda messages, tools: {
            "message": {
                "role": "assistant",
                "tool_calls": ["invalid"],
            }
        },
    )

    with pytest.raises(RuntimeError, match="Malformed tool call"):
        agent.ask_hardwaremind("What CPU do I have?")


def test_tool_call_limit_enforced(monkeypatch):
    tool_calls = [
        {
            "function": {
                "name": "get_cpu_info",
                "arguments": {},
            }
        }
        for _ in range(agent.MAX_TOOL_CALLS + 1)
    ]

    monkeypatch.setattr(
        agent,
        "chat",
        lambda messages, tools: {
            "message": {
                "role": "assistant",
                "tool_calls": tool_calls,
            }
        },
    )

    execution_count = 0

    def fake_execute(tool_name):
        nonlocal execution_count
        execution_count += 1

        return {"success": True, "data": {}}

    monkeypatch.setattr(agent, "execute_hardware_tool", fake_execute)

    result = agent.ask_hardwaremind("Give me all hardware information.")

    assert execution_count == agent.MAX_TOOL_CALLS
    assert "tool-call limit" in result
