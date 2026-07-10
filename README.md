# AI-First CRM — HCP Module · *Log Interaction Screen*

An AI-first Customer Relationship Management module for **pharmaceutical field
representatives**. It lets a rep log an interaction with a **Healthcare
Professional (HCP)** in two ways on a single screen:

1. **Structured form** — classic fields, but *AI-first*: free-text notes are
   auto-summarised and mined for topics, products, sentiment, samples and
   follow-up need.
2. **Conversational chat** — a **LangGraph agent** ("Rep Copilot") that drives
   the same actions through natural language using a set of tools.

Both modes share one intelligence layer (Groq LLM) and one PostgreSQL database.

> **Stack (as required by the assignment):** React + Redux · Python + FastAPI ·
> **LangGraph** agent · **Groq** LLM · PostgreSQL · Google **Inter** font.

---

## ✨ Features

- **Dual-mode "Log Interaction" screen** — toggle between a structured form and a
  chat agent without leaving the page.
- **LangGraph ReAct agent** built as an **explicit `StateGraph`** (agent ↔ tools
  loop) with per-conversation memory (checkpointer + `thread_id`).
- **6 agent tools** (assignment requires ≥5, incl. Log & Edit) — see table below.
- **LLM summarization + entity extraction** via structured output (Pydantic
  schema) — turns messy notes into a clean, structured record.
- **HCP directory**, **interaction history**, inline **edit/delete**, sentiment &
  segment badges, follow-up flags.
- **Graceful degradation** — the app boots and the form works even before you add
  a Groq key; only the AI features ask for one.

---

## 🧱 Tech Stack

| Layer | Choice |
| --- | --- |
| Frontend | **React 18** + **Redux Toolkit** (Vite) |
| Styling | Hand-rolled design system, **Google Inter** font |
| Backend | **Python 3.11** + **FastAPI** |
| AI framework | **LangGraph** (explicit `StateGraph`) + LangChain |
| LLM provider | **Groq** — `llama-3.3-70b-versatile` |
| Database | **PostgreSQL** (SQLAlchemy 2.0 ORM; MySQL-compatible) |

### ⚠️ A note on the LLM model (please read)

The assignment specified **`gemma2-9b-it`**. Groq **decommissioned that model in
August 2025** ([deprecations](https://console.groq.com/docs/deprecations)), so it
is no longer reachable through their API. The assignment itself says you *"may
also consider `llama-3.3-70b-versatile`"* — so that is the default here. It is a
current production model with **reliable native tool-calling**, which the agent
depends on. The model is a **single environment variable** (`GROQ_MODEL`), so it
can be switched in one line if `gemma2-9b-it` is ever re-enabled.

---

## 🏗️ Architecture

```
┌──────────────────────────┐        REST + /api/chat        ┌───────────────────────────┐
│   React + Redux (Vite)    │  ─────────────────────────▶   │        FastAPI             │
│                           │                                │                            │
│  Log Interaction Screen   │                                │  /api/hcps                 │
│   ├─ Structured Form  ────┼──▶ POST /api/interactions ────▶│  /api/interactions (CRUD)  │
│   └─ Chat (Rep Copilot) ──┼──▶ POST /api/chat ────────────▶│  /api/chat  ─┐             │
│  History · Edit · Delete  │                                │              │             │
└──────────────────────────┘                                └──────────────┼─────────────┘
                                                                            ▼
                                                        ┌───────────────────────────────┐
                                                        │        LangGraph Agent         │
                                                        │                                │
                                                        │   START → (agent) ──tool_calls?│
                                                        │            ▲        │ yes       │
                                                        │            │        ▼           │
                                                        │            └──── (tools)         │
                                                        │            no │                  │
                                                        │               ▼ END              │
                                                        │   6 tools · Groq LLM · memory    │
                                                        └───────────────┬────────────────┘
                                                                        ▼
                                                        ┌───────────────────────────────┐
                                                        │   PostgreSQL (SQLAlchemy)      │
                                                        │   hcps · interactions · followups │
                                                        └───────────────────────────────┘
```

**The agent is an explicit ReAct `StateGraph`** (not the `create_react_agent`
one-liner), so the control flow is visible:

- **`agent` node** — the Groq LLM bound to the 6 tools.
- **`tools` node** — a `ToolNode` that executes any requested tool calls.
- **conditional edge** — if the LLM emitted `tool_calls`, go to `tools`, else END.
- **`tools → agent`** — loop back so the LLM can use tool results, until it
  produces a final natural-language answer.

Both the chat tool `log_interaction` and the REST `POST /api/interactions`
endpoint call the **same** `extract_interaction()` function, so the form and the
agent produce identical, consistent records.

---

## 🤖 The LangGraph Tools (≥5 required)

| # | Tool | Purpose |
| --- | --- | --- |
| 1 | **`log_interaction`** *(required)* | Create a new interaction; runs the LLM to summarise notes and extract topics, products, samples, sentiment & follow-up. |
| 2 | **`edit_interaction`** *(required)* | Update a single field on an existing interaction (summary, type, sentiment, follow-up, …). |
| 3 | `get_hcp_details` | Look up an HCP profile + a snapshot of recent activity. |
| 4 | `list_interactions` | Review recent interactions, filterable by HCP and/or type. |
| 5 | `schedule_followup` | Create a follow-up task/reminder for an HCP. |
| 6 | `get_sales_insights` | Aggregate analytics — sentiment mix, top products, pending follow-ups. |

---

## 📁 Project Structure

```
ai-crm-hcp/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + CORS + startup
│   │   ├── config.py          # settings from .env
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   ├── models.py          # HCP, Interaction, FollowUp
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── seed.py            # sample HCPs + demo interactions
│   │   ├── routers/
│   │   │   ├── hcps.py
│   │   │   ├── interactions.py # REST CRUD (form mode)
│   │   │   └── chat.py         # agent endpoint (chat mode)
│   │   └── agent/
│   │       ├── graph.py        # the LangGraph StateGraph
│   │       ├── tools.py        # the 6 tools
│   │       ├── extraction.py   # LLM summary + entity extraction
│   │       ├── llm.py          # Groq (ChatGroq) init
│   │       └── prompts.py      # system + extraction prompts
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── app/store.js            # Redux store
    │   ├── features/               # Redux Toolkit slices
    │   │   ├── hcps/ · interactions/ · chat/ · meta/
    │   ├── components/             # Sidebar, StructuredForm, ChatPanel, …
    │   ├── api/client.js
    │   └── index.css               # design system (Inter)
    └── package.json
```

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.11+**, **Node 18+**, **PostgreSQL 14+** running locally
- A free **Groq API key** → https://console.groq.com/keys

### 1) Database
```bash
createdb hcp_crm          # create the database (Postgres must be running)
```

### 2) Backend
```bash
cd backend
python3.11 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env       # then edit .env:
#   - paste your GROQ_API_KEY
#   - set DATABASE_URL to your Postgres (e.g. postgresql+psycopg2://<user>@localhost:5432/hcp_crm)

python -m app.seed         # seed 6 sample HCPs + 2 demo interactions
uvicorn app.main:app --reload --port 8000
```
Backend is now on **http://127.0.0.1:8000** (docs at `/docs`).

### 3) Frontend
```bash
cd frontend
npm install
cp .env.example .env        # VITE_API_BASE defaults to http://127.0.0.1:8000
npm run dev
```
Open **http://localhost:5173**.

---

## ☁️ Deploy (Vercel + Neon)

Deploys as two Vercel projects from this repo (frontend + serverless backend) with
a managed **Neon** PostgreSQL database. Full walkthrough in **[DEPLOY.md](DEPLOY.md)**.
The repo is already configured for it (`backend/api/index.py`, `backend/vercel.json`,
wildcard CORS, slimmed dependencies).

---

## 🧪 Try It

**Form mode** — pick an HCP, type notes like:
> *"Met Dr. Nair at Apollo, walked through Cardiozen phase-III data, left 5 sample
> packs. She was impressed by the 24% CV risk reduction and wants an MSL follow-up."*

Leave **AI summarization ON** and submit → the record comes back with an
auto-generated summary, topic chips, product list, sentiment and a follow-up flag.

**Chat mode** — switch to **AI Chat** and type the same thing, or:
- *"Show recent interactions for Dr. Iyer"* → `list_interactions`
- *"Schedule a follow-up with Dr. Nair next Monday to share the dosing card"* → `schedule_followup`
- *"Give me sales insights across all HCPs"* → `get_sales_insights`
- *"Change the sentiment on interaction 3 to positive"* → `edit_interaction`

Tool calls the agent makes are shown as `🔧 tool_name` chips under its replies.

**Quick API check (agent) once your key is set:**
```bash
curl -s -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Log a call with Dr. Iyer about Glucobalance pricing","thread_id":"demo"}'
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/health` | Health + whether the LLM is configured |
| GET | `/api/hcps` | List HCPs |
| GET | `/api/interactions?hcp_id=` | List interactions (optionally by HCP) |
| POST | `/api/interactions` | Create (AI-enriches when `use_ai` is true) |
| PUT | `/api/interactions/{id}` | Update an interaction |
| DELETE | `/api/interactions/{id}` | Delete an interaction |
| POST | `/api/chat` | Talk to the LangGraph agent |

---

## 🗄️ Data Model

- **HCP** — name, specialty, institution, location, contact, **segment (A/B/C)**.
- **Interaction** — type, date, `raw_notes`, LLM `summary`, `key_topics[]`,
  `products_discussed[]`, `samples_distributed[]`, `sentiment`, `outcome`,
  `follow_up_needed`.
- **FollowUp** — task, due date, status, linked to an HCP (and optionally an
  interaction).

---

## 📝 Notes & Assumptions
- Single-rep demo (no auth) — interactions are attributed to a `field_rep`.
- Product/brand names (Cardiozen, Glucobalance, …) are fictional demo data.
- The agent's conversation memory is in-process (resets on server restart), keyed
  by `thread_id`; swap the `MemorySaver` checkpointer for a persistent one to keep
  history across restarts.
- To use **MySQL** instead of Postgres: `pip install pymysql` and set
  `DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/hcp_crm`.
