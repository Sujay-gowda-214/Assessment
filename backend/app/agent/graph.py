"""The LangGraph agent.

We build the ReAct loop EXPLICITLY as a StateGraph (rather than using the
`create_react_agent` prebuilt) so the control flow is visible and demonstrates
how LangGraph orchestrates an LLM + tools:

        ┌─────────┐  tool_calls?   ┌───────┐
  START →│  agent  │───── yes ────→│ tools │
        └─────────┘               └───────┘
             ▲                         │
             └───────── loop ──────────┘
             │
            no tool_calls → END

The `agent` node is the LLM (bound to our tools); the `tools` node executes any
tool calls; a conditional edge loops back until the LLM answers with plain text.
An in-memory checkpointer gives each chat `thread_id` its own conversation memory.
"""
from datetime import date
from functools import lru_cache

from langchain_core.messages import HumanMessage, SystemMessage, trim_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from ..config import settings
from .llm import get_chat_llm
from .prompts import AGENT_SYSTEM_PROMPT
from .tools import ALL_TOOLS

# Cap how much conversation history is replayed to the LLM each turn. The
# checkpointer accumulates every message for a thread_id forever; without a
# bound, token cost climbs each turn until it overflows the context window.
# `start_on="human"` keeps AI/tool-call groups intact so we never orphan a
# tool result from the assistant turn that requested it.
MAX_HISTORY_MESSAGES = 20


def _bounded_history(messages: list):
    """Return the last ~MAX_HISTORY_MESSAGES messages, safe to send to the LLM.

    `trim_messages(start_on="human")` avoids orphaning a ToolMessage from its
    AIMessage, but it returns [] when the window contains no HumanMessage — e.g.
    a single turn that fires >=MAX_HISTORY_MESSAGES tool calls pushes that turn's
    only human message out of the window. Sending just the system prompt in that
    case would drop the user's request and the tool results mid-loop (and can
    spin to the recursion limit). So if trimming empties the window, fall back to
    the whole current turn: everything from the most recent HumanMessage on.
    """
    trimmed = trim_messages(
        messages,
        strategy="last",
        token_counter=len,  # count messages, not tokens
        max_tokens=MAX_HISTORY_MESSAGES,
        start_on="human",
        include_system=False,
    )
    if trimmed:
        return trimmed
    for i in range(len(messages) - 1, -1, -1):
        if isinstance(messages[i], HumanMessage):
            return messages[i:]
    return messages


def _build_graph():
    llm = get_chat_llm(model=settings.groq_model, temperature=0.1)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    tool_node = ToolNode(ALL_TOOLS)

    def agent_node(state: MessagesState) -> dict:
        """Call the LLM with the system prompt + a bounded window of history."""
        system = SystemMessage(content=AGENT_SYSTEM_PROMPT.format(today=date.today().isoformat()))
        history = _bounded_history(state["messages"])
        response = llm_with_tools.invoke([system, *history])
        return {"messages": [response]}

    def should_continue(state: MessagesState) -> str:
        """Route to the tools node if the LLM requested any tool calls."""
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", None) else END

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=MemorySaver())


@lru_cache(maxsize=1)
def get_agent():
    """Compiled agent graph (built once, lazily — needs a Groq API key)."""
    return _build_graph()
