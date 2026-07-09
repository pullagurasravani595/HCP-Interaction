"""
FastAPI entry point.

Run with:  uvicorn app.main:app --reload --port 8000
(same idea as `nodemon server.js`, just for Python)
"""
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import models, schemas
from .database import engine, get_db
from .agent import run_agent

models.Base.metadata.create_all(bind=engine)  # like Mongoose auto-creating collections

app = FastAPI(title="AI-First CRM - HCP Module API")

# Allow the React dev server (localhost:3000 / 5173) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your frontend's origin in production
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {"status": "ok", "service": "hcp-crm-backend"}


# ---------------------------------------------------------------------------
# Structured-form endpoints (the left-hand side of the Log Interaction screen)
# ---------------------------------------------------------------------------

@app.post("/hcps", response_model=dict)
def create_hcp(name: str, specialty: str = "", hospital: str = "", db: Session = Depends(get_db)):
    hcp = models.HCP(name=name, specialty=specialty, hospital=hospital)
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return {"id": hcp.id, "name": hcp.name}


@app.get("/hcps")
def list_hcps(db: Session = Depends(get_db)):
    hcps = db.query(models.HCP).all()
    return [{"id": h.id, "name": h.name, "specialty": h.specialty} for h in hcps]


@app.post("/interactions", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """Direct create from the structured form (no LLM involved) - this is
    what runs when the rep fills in the form fields manually instead of
    chatting with the AI assistant."""
    interaction = models.Interaction(**payload.model_dump())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@app.patch("/interactions/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: str, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    interaction = db.query(models.Interaction).get(interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(interaction, field, value)

    db.commit()
    db.refresh(interaction)
    return interaction


@app.get("/interactions/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.query(models.Interaction).get(interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@app.get("/hcps/{hcp_id}/interactions", response_model=list[schemas.InteractionOut])
def list_interactions_for_hcp(hcp_id: str, db: Session = Depends(get_db)):
    return (
        db.query(models.Interaction)
        .filter(models.Interaction.hcp_id == hcp_id)
        .order_by(models.Interaction.interaction_time.desc())
        .all()
    )


# ---------------------------------------------------------------------------
# Conversational endpoint (the AI Assistant chat panel, right-hand side)
# ---------------------------------------------------------------------------

@app.post("/agent/chat", response_model=schemas.ChatResponse)
def chat_with_agent(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    """This is the LangGraph entry point - the rep types/speaks a free-text
    description and the agent decides which of the 5 tools to invoke."""
    result = run_agent(payload.message, db, payload.current_form)
    return schemas.ChatResponse(
        reply=result["reply"],
        tool_calls=result["tool_calls"],
        form_patch=result.get("form_patch"),
    )
