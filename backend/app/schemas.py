"""
Pydantic schemas = the request/response "shape" contracts. Think of these like
the validation you'd hand-roll with a library such as Joi/Zod in Express,
except FastAPI wires them in automatically and generates OpenAPI docs from them.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class InteractionBase(BaseModel):
    hcp_id: str
    interaction_type: str = "Meeting"
    interaction_time: Optional[datetime] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = "Neutral"
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    raw_note: Optional[str] = None


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    """All fields optional - a PATCH-style partial update."""
    interaction_type: Optional[str] = None
    interaction_time: Optional[datetime] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    raw_note: Optional[str] = None


class InteractionOut(InteractionBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """What the chat panel on the right of the screen sends."""
    message: str
    hcp_id: Optional[str] = None   # pre-selected HCP if the rep picked one in the form
    thread_id: Optional[str] = "default-session"
    current_form: Optional[dict] = None


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list = []
    interaction: Optional[InteractionOut] = None
    form_patch: Optional[dict] = None
