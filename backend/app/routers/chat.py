"""Agent chat endpoint — the CONVERSATIONAL side of the Log Interaction screen.

A single POST drives the compiled LangGraph agent. The agent decides which
tools to call; we return its final natural-language reply plus the list of tools
it invoked this turn (so the UI can show "🔧 log_interaction" chips).
"""
from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage

from ..agent.graph import get_agent
from ..agent.llm import LLMNotConfigured
from ..schemas import ChatRequest, ChatResponse, ToolInvocation

router = APIRouter(prefix="/api", tags=["agent"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        agent = get_agent()
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content=req.message)]},
            config={"configurable": {"thread_id": req.thread_id}},
        )
    except Exception as exc:  # surface model/tool errors cleanly to the UI
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}")

    messages = result["messages"]

    # Final assistant reply = last AI message that is not a tool-call request.
    reply = ""
    for m in reversed(messages):
        if getattr(m, "type", "") == "ai" and not getattr(m, "tool_calls", None):
            reply = m.content
            break
    if not reply and messages:
        reply = getattr(messages[-1], "content", "")

    # Collect tool calls issued during THIS turn (walk back to our user message).
    tool_calls: list[ToolInvocation] = []
    for m in reversed(messages):
        if getattr(m, "type", "") == "human" and m.content == req.message:
            break
        for tc in getattr(m, "tool_calls", None) or []:
            tool_calls.append(ToolInvocation(name=tc["name"], args=tc.get("args", {})))
    tool_calls.reverse()

    return ChatResponse(
        reply=reply or "…",
        thread_id=req.thread_id,
        tool_calls=tool_calls,
    )
