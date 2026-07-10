"""FastAPI application entrypoint."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import chat, followups, hcps, interactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (id-empotent).
    init_db()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

# CORS: set CORS_ORIGINS="*" in production to allow any origin (no cookies are
# used, so credentials are disabled in that mode — required by the CORS spec).
_origins = settings.cors_origin_list
_allow_all = "*" in _origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if _allow_all else _origins,
    allow_credentials=not _allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["meta"])
def health() -> dict:
    """Liveness probe + surfaces whether the LLM is configured."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "llm_enabled": settings.llm_enabled,
        "model": settings.groq_model,
    }


app.include_router(hcps.router)
app.include_router(interactions.router)
app.include_router(followups.router)
app.include_router(chat.router)
