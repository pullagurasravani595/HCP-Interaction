"""
LangGraph AI Agent for the HCP Log Interaction screen.

--- Mental model if you're coming from plain Express/Node ---
Normally in Express you write: `if (message.includes("log")) { ... }`.
Here, instead, we hand the LLM a list of Python functions ("tools") with
descriptions, and let the LLM decide which one(s) to call and with what
arguments, based on the free-text the rep typed (e.g. "Met Dr. Sharma,
discussed OncoBoost efficacy, mostly positive, send the Phase III PDF").

LangGraph wires this into a small state machine (a "graph"):

    START -> [agent node: LLM decides] -> [tools node: run the Python fn]
                     ^                              |
                     |__________ loop back __________|
                                  |
                                 END  (once LLM has no more tool calls)

This is exactly the graph the brief is asking you to describe in your
README/video ("the role of the LangGraph agent in managing HCP interactions").
"""
import os
import json
import re
from typing import Annotated, TypedDict, List

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from sqlalchemy.orm import Session
from datetime import datetime

from . import models

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "gemma2-9b-it")


# ---------------------------------------------------------------------------
# 1. TOOLS - the 5 required "sales-related activity" tools.
#    Each tool needs a DB session to actually read/write data. We use a small
#    module-level variable set per-request (see get_agent_executor) rather
#    than a global, so each request is isolated.
# ---------------------------------------------------------------------------

_db_session: Session | None = None  # bound per-request, see run_agent()


def _require_db() -> Session:
    if _db_session is None:
        raise RuntimeError("DB session not bound - call bind_db() first")
    return _db_session


@tool
def log_interaction(
    hcp_name: str,
    topics_discussed: str,
    sentiment: str = "Neutral",
    materials_shared: str = "",
    samples_distributed: str = "",
    outcomes: str = "",
    follow_up_actions: str = "",
) -> str:
    """Create a new logged HCP interaction record. Use this when the rep
    describes a meeting/call that has NOT been logged yet. Extract structured
    fields (sentiment, materials, outcomes) from their free-text description
    yourself before calling this tool. sentiment must be one of
    Positive, Neutral, Negative."""
    db = _require_db()

    hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
    if not hcp:
        hcp = models.HCP(name=hcp_name)
        db.add(hcp)
        db.commit()
        db.refresh(hcp)

    interaction = models.Interaction(
        hcp_id=hcp.id,
        topics_discussed=topics_discussed,
        sentiment=sentiment if sentiment in ("Positive", "Neutral", "Negative") else "Neutral",
        materials_shared=materials_shared,
        samples_distributed=samples_distributed,
        outcomes=outcomes,
        follow_up_actions=follow_up_actions,
        interaction_time=datetime.utcnow(),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return json.dumps({
        "status": "logged",
        "interaction_id": interaction.id,
        "hcp": hcp.name,
    })


@tool
def edit_interaction(interaction_id: str, field: str, new_value: str) -> str:
    """Modify a single field of an already-logged interaction. Use this when
    the rep says something like 'actually change the sentiment to positive'
    or 'add that I also left samples'. field must be one of: topics_discussed,
    sentiment, materials_shared, samples_distributed, outcomes,
    follow_up_actions."""
    db = _require_db()
    interaction = db.query(models.Interaction).get(interaction_id)
    if not interaction:
        return json.dumps({"status": "error", "message": "interaction not found"})

    allowed = {
        "topics_discussed", "sentiment", "materials_shared",
        "samples_distributed", "outcomes", "follow_up_actions",
    }
    if field not in allowed:
        return json.dumps({"status": "error", "message": f"field '{field}' not editable"})

    setattr(interaction, field, new_value)
    interaction.updated_at = datetime.utcnow()
    db.commit()
    return json.dumps({"status": "updated", "interaction_id": interaction_id, "field": field})


@tool
def update_form_draft(
    hcp_name_search: str = "",
    interaction_type: str = "",
    attendees: str = "",
    topics_discussed: str = "",
    materials_shared: str = "",
    samples_distributed: str = "",
    sentiment: str = "",
    outcomes: str = "",
    follow_up_actions: str = "",
) -> str:
    """Update fields on the visible draft form without saving to the CRM.
    Use this when the rep corrects or changes information already visible in
    the form, for example changing the HCP name, sentiment, materials, topics,
    outcomes, or follow-up actions."""
    patch = {
        "hcp_name_search": hcp_name_search,
        "interaction_type": interaction_type,
        "attendees": attendees,
        "topics_discussed": topics_discussed,
        "materials_shared": materials_shared,
        "samples_distributed": samples_distributed,
        "sentiment": sentiment,
        "outcomes": outcomes,
        "follow_up_actions": follow_up_actions,
    }
    clean_patch = {key: value for key, value in patch.items() if value}
    if clean_patch.get("sentiment") not in (None, "Positive", "Neutral", "Negative"):
        clean_patch["sentiment"] = clean_patch["sentiment"].title()
    return json.dumps({"status": "draft_updated", "form_patch": clean_patch})


@tool
def suggest_follow_ups(topics_discussed: str, sentiment: str) -> str:
    """Suggest 2-3 concrete next-step follow-up actions for the rep based on
    what was discussed and the HCP's sentiment (e.g. schedule a follow-up
    meeting, send a clinical study PDF, add to an advisory board list)."""
    # This tool intentionally does light rule-based scaffolding; the LLM will
    # still phrase/refine the final suggestions in its reply.
    suggestions = []
    if sentiment == "Positive":
        suggestions.append("Schedule a follow-up meeting within 2 weeks")
    if "study" in topics_discussed.lower() or "efficacy" in topics_discussed.lower():
        suggestions.append("Send the relevant Phase III clinical study PDF")
    if sentiment == "Negative":
        suggestions.append("Flag account for manager review before next visit")
    if not suggestions:
        suggestions.append("Send a thank-you note and relevant product one-pager")
    return json.dumps({"suggestions": suggestions})


@tool
def search_materials(query: str) -> str:
    """Search available marketing/medical materials (brochures, clinical
    studies, samples) by keyword, so the rep can attach the right one to the
    interaction."""
    db = _require_db()
    results = (
        db.query(models.Material)
        .filter(models.Material.name.ilike(f"%{query}%"))
        .limit(5)
        .all()
    )
    return json.dumps([{"id": m.id, "name": m.name, "category": m.category} for m in results])


@tool
def get_hcp_history(hcp_name: str) -> str:
    """Retrieve the last few logged interactions for a given HCP, so the rep
    or the agent has context (e.g. 'what did we discuss with Dr. Sharma last
    time?')."""
    db = _require_db()
    hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
    if not hcp:
        return json.dumps({"status": "not_found"})

    history = (
        db.query(models.Interaction)
        .filter(models.Interaction.hcp_id == hcp.id)
        .order_by(models.Interaction.interaction_time.desc())
        .limit(3)
        .all()
    )
    return json.dumps([
        {
            "date": i.interaction_time.isoformat() if i.interaction_time else None,
            "topics_discussed": i.topics_discussed,
            "sentiment": i.sentiment,
            "outcomes": i.outcomes,
        }
        for i in history
    ])


TOOLS = [
    log_interaction,
    edit_interaction,
    update_form_draft,
    suggest_follow_ups,
    search_materials,
    get_hcp_history,
]


# ---------------------------------------------------------------------------
# 2. GRAPH STATE + NODES
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


SYSTEM_PROMPT = """You are an AI assistant embedded in a pharma CRM's \
"Log HCP Interaction" screen. Field reps describe their meetings/calls with \
doctors (HCPs) in plain language, by typing or by voice-to-text. Your job is \
to turn that into a structured interaction log using your tools, and to help \
edit or look up past interactions when asked.

Rules:
- If the rep describes a NEW interaction that sounds unlogged, call log_interaction.
- If the rep corrects or changes fields that are already visible in the draft \
form, call update_form_draft. Do not ask them to log it first.
- If they ask to change something about an interaction already discussed in \
this conversation, call edit_interaction using the interaction_id you were \
given back by log_interaction.
- Use suggest_follow_ups after logging, to propose next steps.
- Use search_materials if they mention wanting to share/send something.
- Use get_hcp_history if they ask about past visits.
- Always infer sentiment (Positive/Neutral/Negative) from tone/wording if \
the rep doesn't state it explicitly.
- Keep replies short and confirm what you did in plain English.
"""


def _build_llm():
    return ChatGroq(
        model=GROQ_MODEL,
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.2,
    ).bind_tools(TOOLS)


def agent_node(state: AgentState):
    llm = _build_llm()
    messages = state["messages"]
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    response = llm.invoke(messages)
    return {"messages": [response]}


def should_continue(state: AgentState):
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return END


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(TOOLS))

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")  # loop back so the LLM can react to tool output

    return graph.compile()


_compiled_graph = build_graph()


def bind_db(db: Session):
    global _db_session
    _db_session = db


def run_agent(user_message: str, db: Session, current_form: dict | None = None) -> dict:
    """Entry point called by the FastAPI route. Binds the DB session for the
    tools, then streams the conversation through the compiled graph once."""
    bind_db(db)
    from langchain_core.messages import HumanMessage

    current_form = current_form or {}
    form_context = (
        "Current visible draft form values as JSON. Use these values when the "
        "rep says to change, correct, replace, or update something:\n"
        f"{json.dumps(current_form)}"
    )

    result = _compiled_graph.invoke({
        "messages": [
            HumanMessage(content=form_context),
            HumanMessage(content=user_message),
        ]
    })

    final_message = result["messages"][-1]
    reply = final_message.content
    tool_calls_made = [
        {"tool": m.name, "output": m.content}
        for m in result["messages"]
        if getattr(m, "type", "") == "tool"
    ]
    form_patch = None

    for message in result["messages"]:
        for tool_call in getattr(message, "tool_calls", []) or []:
            args = tool_call.get("args") or {}
            if tool_call.get("name") == "log_interaction":
                form_patch = {
                    "hcp_name_search": args.get("hcp_name", ""),
                    "topics_discussed": args.get("topics_discussed", ""),
                    "materials_shared": args.get("materials_shared", ""),
                    "samples_distributed": args.get("samples_distributed", ""),
                    "sentiment": args.get("sentiment", "Neutral"),
                    "outcomes": args.get("outcomes", ""),
                    "follow_up_actions": args.get("follow_up_actions", ""),
                    "raw_note": user_message,
                }
            elif tool_call.get("name") == "update_form_draft":
                form_patch = {key: value for key, value in args.items() if value}
                if "sentiment" in form_patch:
                    form_patch["sentiment"] = form_patch["sentiment"].title()

    if form_patch is None and isinstance(reply, str):
        inline_update = re.search(
            r"<function:update_form_draft>\s*(\{.*?\})\s*</function>",
            reply,
            re.DOTALL,
        )
        if inline_update:
            try:
                args = json.loads(inline_update.group(1))
                form_patch = {key: value for key, value in args.items() if value}
                if "sentiment" in form_patch:
                    form_patch["sentiment"] = form_patch["sentiment"].title()

                changed_fields = ", ".join(form_patch.keys())
                reply = f"I updated the draft form: {changed_fields}."
            except json.JSONDecodeError:
                pass

    return {
        "reply": reply,
        "tool_calls": tool_calls_made,
        "form_patch": form_patch,
    }
