import asyncio
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, AsyncSessionLocal
from app.routes import health, webhooks, integrations, tasks, messages, audio, conversations
from app.utils.logger import setup_logging

# Windows: prevent ProactorEventLoop conflicts with async drivers
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

logger = setup_logging("app.main")

DM_POLL_INTERVAL = 120  # seconds — how often to sync user DMs


async def _dm_poll_loop():
    """
    Background loop: poll person-to-person DMs using the user token every
    DM_POLL_INTERVAL seconds.  Only runs when SLACK_USER_TOKEN is set.
    Runs as a plain asyncio task — no extra dependencies needed.
    """
    if not settings.SLACK_USER_TOKEN:
        logger.info("SLACK_USER_TOKEN not set — DM auto-poll disabled")
        return

    from app.services import slack_history_service

    logger.info("DM auto-poll started (interval=%ds)", DM_POLL_INTERVAL)
    while True:
        await asyncio.sleep(DM_POLL_INTERVAL)
        try:
            async with AsyncSessionLocal() as db:
                saved = await slack_history_service.sync_all_channels(db)
                if saved:
                    logger.info("DM auto-poll: %d new message(s) stored", saved)
        except Exception as exc:
            logger.warning("DM auto-poll error: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s [%s]", settings.APP_NAME, settings.ENVIRONMENT)
    poll_task = asyncio.create_task(_dm_poll_loop())
    yield
    poll_task.cancel()
    logger.info("Shutting down — closing DB pool")
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="AI-powered task extraction from Slack, Gmail, and verbal conversations",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],  # Streamlit dashboard
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(webhooks.router, prefix="/api/v1")
app.include_router(integrations.router, prefix="/api/v1")
app.include_router(tasks.router, prefix="/api/v1")
app.include_router(messages.router, prefix="/api/v1")
app.include_router(audio.router, prefix="/api/v1")
app.include_router(conversations.router, prefix="/api/v1")


@app.get("/", tags=["root"])
async def root():
    return {"app": settings.APP_NAME, "status": "running", "docs": "/docs"}
