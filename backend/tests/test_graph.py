"""Tests for the agent's bounded-history window (no LLM/network involved)."""
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agent.graph import MAX_HISTORY_MESSAGES, _bounded_history


def test_normal_multiturn_history_is_capped_and_starts_on_human():
    """Many short turns -> trimmed to the window, never starting mid-tool-group."""
    msgs = []
    for t in range(30):
        msgs.append(HumanMessage(content=f"q{t}"))
        msgs.append(AIMessage(content=f"a{t}"))

    out = _bounded_history(msgs)

    assert 0 < len(out) <= MAX_HISTORY_MESSAGES
    assert out[0].type == "human"  # never orphan a reply/tool from its turn


def test_single_turn_with_many_tool_calls_keeps_the_current_turn():
    """A single turn firing >MAX_HISTORY_MESSAGES tool calls must NOT empty the
    window (which would drop the user's request + tool results mid-loop)."""
    msgs = [HumanMessage(content="do a big multi-step task")]
    for i in range(MAX_HISTORY_MESSAGES + 10):  # far more than the window
        msgs.append(AIMessage(content="", tool_calls=[{"name": "t", "args": {}, "id": str(i)}]))
        msgs.append(ToolMessage(content="ok", tool_call_id=str(i)))

    out = _bounded_history(msgs)

    assert out, "history must never be empty — the model needs the user's request"
    assert out[0].type == "human"  # starts on the human turn -> no orphaned ToolMessage
    assert out[0].content == "do a big multi-step task"
