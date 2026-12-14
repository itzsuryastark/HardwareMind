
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
                "name": "get_memory_info",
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


# ---- session memory, retry and caching ----

def _tool_call(name):
    return {"function": {"name": name, "arguments": {}}}


def test_session_keeps_context_between_questions(monkeypatch):
    seen = []

    def fake_chat(messages, tools):
        seen.append([m.get("content") for m in messages])
        return {"message": {"role": "assistant", "content": "Done."}}

    monkeypatch.setattr(agent, "chat", fake_chat)

    session = agent.HardwareMindSession()
    session.ask("How much RAM do I have?")
    session.ask("And what about the GPU?")

    assert "How much RAM do I have?" in seen[1]
    assert "And what about the GPU?" in seen[1]


def test_incomplete_reply_is_nudged_to_use_tools(monkeypatch):
    responses = [
        {"message": {"role": "assistant",
                     "content": "I'll begin by retrieving your CPU information. Please wait..."}},
        {"message": {"role": "assistant", "tool_calls": [_tool_call("get_cpu_info")]}},
        {"message": {"role": "assistant", "content": "You have an AMD Ryzen 7 5800X."}},
    ]
    sent = []

    def fake_chat(messages, tools):
        sent.append(list(messages))
        return responses.pop(0)

    monkeypatch.setattr(agent, "chat", fake_chat)
    monkeypatch.setattr(
        agent, "execute_hardware_tool",
        lambda name: {"success": True, "data": {"model": "AMD Ryzen 7 5800X"}},
    )

    result = agent.ask_hardwaremind("What AI/ML workloads can I run?")

    assert "Ryzen 7 5800X" in result
    assert sent[1][-1] == {"role": "user", "content": agent.NUDGE_MESSAGE}


def test_nudges_are_limited(monkeypatch):
    calls = 0

    def fake_chat(messages, tools):
        nonlocal calls
        calls += 1
        return {"message": {"role": "assistant", "content": "Let me check that..."}}

    monkeypatch.setattr(agent, "chat", fake_chat)

    result = agent.ask_hardwaremind("Anything?")

    assert calls == agent.MAX_NUDGES + 1
    assert "Let me check" in result


def test_looks_incomplete():
    assert agent.looks_incomplete("Now, let me check the storage usage…")
    assert agent.looks_incomplete("")
    assert not agent.looks_incomplete("You have 32 GiB of RAM, 24 GiB available.")


def test_static_tools_are_cached_but_live_tools_are_not(monkeypatch):
    runs = []

    def fake_execute(name):
        runs.append(name)
        return {"success": True, "data": {}}

    script = [
        {"message": {"role": "assistant",
                     "tool_calls": [_tool_call("get_cpu_info"), _tool_call("get_gpu_info")]}},
        {"message": {"role": "assistant", "content": "First answer."}},
        {"message": {"role": "assistant",
                     "tool_calls": [_tool_call("get_cpu_info"), _tool_call("get_gpu_info")]}},
        {"message": {"role": "assistant", "content": "Second answer."}},
    ]

    monkeypatch.setattr(agent, "chat", lambda messages, tools: script.pop(0))
    monkeypatch.setattr(agent, "execute_hardware_tool", fake_execute)

    session = agent.HardwareMindSession()
    session.ask("CPU and GPU?")
    session.ask("Again please.")

    assert runs == ["get_cpu_info", "get_gpu_info", "get_gpu_info"]


def test_limit_leaves_history_valid(monkeypatch):
    calls = [_tool_call("get_memory_info") for _ in range(agent.MAX_TOOL_CALLS + 1)]
    monkeypatch.setattr(
        agent, "chat",
        lambda messages, tools: {"message": {"role": "assistant", "tool_calls": calls}},
    )
    monkeypatch.setattr(
        agent, "execute_hardware_tool", lambda n: {"success": True, "data": {}}
    )

    session = agent.HardwareMindSession()
    session.ask("Everything.")

    tool_msgs = [m for m in session.messages if m.get("role") == "tool"]
    assert len(tool_msgs) == agent.MAX_TOOL_CALLS + 1


def test_let_me_know_is_not_incomplete():
    assert not agent.looks_incomplete("You have 32 GiB of RAM. Let me know if you need more!")


def test_permission_claim_without_slots_tool_is_nudged(monkeypatch):
    script = [
        {"message": {"role": "assistant", "content": "That needs root permission."}},
        {"message": {"role": "assistant", "tool_calls": [_tool_call("get_memory_slots")]}},
        {"message": {"role": "assistant", "content": "You have 2 sticks installed."}},
    ]
    monkeypatch.setattr(agent, "chat", lambda messages, tools: script.pop(0))
    monkeypatch.setattr(
        agent, "execute_hardware_tool", lambda n: {"success": True, "data": {}}
    )

    assert agent.ask_hardwaremind("How many RAM sticks?") == "You have 2 sticks installed."


def test_prompt_does_not_claim_missing_root():
    assert "not running as root" not in agent.build_system_prompt()
