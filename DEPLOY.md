# Deploying to Vercel (+ Neon Postgres)

This app is deployed as **two Vercel projects from this one repo** — the React
frontend and the FastAPI (serverless) backend — plus a **Neon** PostgreSQL
database (Vercel does not host Postgres itself).

```
 Vercel project "…-frontend"  ──HTTPS──▶  Vercel project "…-backend"  ──▶  Neon Postgres
 (React/Vite static)                       (FastAPI Python functions)        (managed cloud DB)
```

> Everything in the repo is already configured for this (`backend/api/index.py`,
> `backend/vercel.json`, wildcard CORS, slimmed dependencies). The steps below are
> all done in your **Neon** and **Vercel** dashboards.

---

## Step 1 — Create the database (Neon, free)

1. Sign up at **https://neon.tech** and create a project (pick a region near you).
2. Copy the **pooled** connection string (the host contains `-pooler` — important
   for serverless). It looks like:
   ```
   postgresql://user:password@ep-xxx-pooler.region.aws.neon.tech/neondb?sslmode=require
   ```
3. **Seed it once** from your machine (creates the tables + sample data):
   ```bash
   cd backend && source .venv/bin/activate
   DATABASE_URL="postgresql://user:password@ep-xxx-pooler.../neondb?sslmode=require" python -m app.seed
   ```
   You should see `Seeded 6 HCPs and 2 demo interactions.`

> SQLAlchemy uses the `psycopg2` driver for `postgresql://` URLs automatically, so
> Neon's string works as-is. If Neon gives you a `postgres://` URL, change the
> scheme to `postgresql://`.

---

## Step 2 — Deploy the backend

1. Go to **vercel.com → Add New → Project** and import **`Darshu32/ai-crm-hcp`**.
2. Set **Root Directory** to **`backend`**.
3. Framework Preset: **Other** (Vercel auto-detects Python from `requirements.txt`
   + the `api/` folder).
4. Add **Environment Variables**:
   | Key | Value |
   | --- | --- |
   | `GROQ_API_KEY` | your Groq key |
   | `GROQ_MODEL` | `llama-3.3-70b-versatile` |
   | `GROQ_EXTRACTION_MODEL` | `llama-3.3-70b-versatile` |
   | `DATABASE_URL` | your Neon pooled URL from Step 1 |
   | `CORS_ORIGINS` | `*` (tighten later — see Step 4) |
5. **Deploy**. When it's done, note the URL, e.g.
   `https://ai-crm-hcp-backend.vercel.app`, and check
   `https://…-backend.vercel.app/api/health` → should return `{"status":"ok",...,"llm_enabled":true}`.

---

## Step 3 — Deploy the frontend

1. **Add New → Project** and import the **same repo again**.
2. Set **Root Directory** to **`frontend`**.
3. Framework Preset: **Vite** (auto-detected).
4. Add **Environment Variable**:
   | Key | Value |
   | --- | --- |
   | `VITE_API_BASE` | your backend URL from Step 2 (no trailing slash) |
5. **Deploy**, then open the frontend URL — the app is live. 🎉

> Vite bakes `VITE_API_BASE` in at **build** time. If you change it later, trigger
> a redeploy.

---

## Step 4 — (Optional) Lock down CORS

Once you know the frontend URL, set the backend's `CORS_ORIGINS` env var to that
exact origin (e.g. `https://ai-crm-hcp-frontend.vercel.app`) and redeploy the
backend, so it no longer allows any origin.

---

## Notes & caveats (serverless)

- **Chat memory:** the LangGraph agent's conversation memory is in-process, so it
  resets on cold starts. Tools and data are unaffected — Postgres is the source of
  truth — so logging/editing/insights all work; only multi-turn context is
  best-effort.
- **Cold starts:** the first request after idle is slower while the LangChain
  stack imports.
- **Connections:** always use Neon's **pooled** connection string on serverless.
- **Function duration:** `vercel.json` sets `maxDuration: 60`. If your plan
  rejects it, lower it to `10`.
- Prefer an always-on backend? Deploy `backend/` to **Render/Railway** instead and
  point `VITE_API_BASE` there — the code is identical, no serverless caveats.
