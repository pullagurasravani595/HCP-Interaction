# AI-First CRM – HCP Module: Log Interaction Screen

An AI-first "Log HCP Interaction" screen for pharma field reps. Reps can log a
visit either through a structured form, or by describing it in plain
language to an AI assistant, which uses a **LangGraph agent** backed by
**Groq (gemma2-9b-it)** to extract structured data and take actions.

## Architecture

```
frontend/   React + Redux Toolkit (Vite)   — the Log Interaction screen (form + chat)
backend/    FastAPI + SQLAlchemy + LangGraph + Groq
```

```
 ┌────────────────────────┐        ┌──────────────────────────────┐
 │  React UI (Redux)      │  REST  │  FastAPI                     │
 │  - structured form     │ <----> │  /interactions  (CRUD)       │
 │  - AI chat panel       │        │  /agent/chat    (LangGraph)  │
 └────────────────────────┘        └──────────────┬───────────────┘
                                                   │
                                         ┌─────────▼─────────┐
                                         │   LangGraph Agent  │
                                         │  (Groq gemma2-9b)  │
                                         │  ─ agent node       │
                                         │  ─ tools node       │
                                         └─────────┬─────────┘
                                                   │
                                     ┌─────────────┼─────────────┐
                                     ▼             ▼             ▼
                              log_interaction  edit_interaction  ...3 more tools
                                     │
                                     ▼
                             Postgres / MySQL (SQLAlchemy models)
```

### Role of the LangGraph agent

The agent sits between the free-text chat input and the database. Instead of
regex/keyword matching, the rep's message is handed to the LLM along with a
list of Python "tools" (functions) and their descriptions. The LLM decides
**which tool(s) to call and with what arguments** (e.g. extracting HCP name,
sentiment, and materials from "Met Dr. Sharma, discussed OncoBoost efficacy,
positive, shared the brochure"). LangGraph wires this into a loop: the agent
node calls the LLM → if it requests a tool call, the tools node executes the
Python function against the DB → the result is fed back to the agent node →
the LLM either calls another tool or produces a final natural-language reply.

### The 5 tools

| Tool | Purpose |
|---|---|
| `log_interaction` | Creates a new interaction record. The LLM extracts `topics_discussed`, `sentiment`, `materials_shared`, etc. from the rep's free text before calling it. |
| `edit_interaction` | Updates a single field of an already-logged interaction (e.g. "actually mark that as negative"). |
| `suggest_follow_ups` | Rule-assisted + LLM-phrased suggestions for next steps, based on topics and sentiment. |
| `search_materials` | Looks up marketing/clinical materials by keyword so the rep can reference/attach the right one. |
| `get_hcp_history` | Retrieves the last few logged interactions for a given HCP for context. |

## Tech stack (as required by the brief)

- **Frontend:** React + Redux Toolkit
- **Backend:** Python, FastAPI
- **AI agent framework:** LangGraph
- **LLM:** Groq `gemma2-9b-it` (agent reasoning/tool-calling); `llama-3.3-70b-versatile` noted as a fallback for longer-context cases
- **Database:** SQLAlchemy ORM — works against Postgres or MySQL (`DATABASE_URL` in `.env`); defaults to SQLite for zero-setup local dev
- **Font:** Google Inter

## Running it locally

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: add your GROQ_API_KEY (free at https://console.groq.com/keys)
# and DATABASE_URL if you're using Postgres/MySQL instead of the SQLite default

uvicorn app.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs` (FastAPI auto-generates
this — a good screen to show in your demo video).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:3000`.

## Notes / assumptions

- SQLite is used as the zero-setup default so this repo runs immediately;
  switching to Postgres/MySQL is a one-line change to `DATABASE_URL` since
  everything goes through SQLAlchemy.
- HCP resolution is done by fuzzy name match (`ILIKE`) for the demo; a
  production version would use the `hcp_id` selected from the autocomplete
  in the structured form.
- This is a scaffold meant to demonstrate the required architecture end to
  end (all 5 tools were tested directly against the DB layer). Polish items
  like auth, streaming responses, and voice-note transcription are left as
  clearly-marked extension points.
