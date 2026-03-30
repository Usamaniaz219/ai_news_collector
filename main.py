import logging
import os
import sys
import threading

from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import JSONResponse

# --- Path setup ---
# Ensure the app/ directory is importable when running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))

# --- Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# --- FastAPI App ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the database on startup
    try:
        from app.database.create_tables import init_db
        init_db()
        logger.info("Database initialized successfully at startup.")
    except Exception as e:
        logger.error(f"Error initializing DB on startup: {e}")
    yield

app = FastAPI(
    title="AI News Collector",
    description="Automated AI news aggregation, digest, and email pipeline.",
    version="1.0.0",
    lifespan=lifespan,
)

# Track whether a pipeline run is currently in progress
_pipeline_lock = threading.Lock()
_pipeline_running = False


def _run_pipeline_in_background():
    """Executes the full pipeline: scrape → digest → curate → email."""
    global _pipeline_running
    try:
        from runner import (
            run_scrapers,
            run_digest_processor,
            run_curator,
            run_email_pipeline,
        )

        logger.info("=== Pipeline started ===")
        run_scrapers(hours_back=48)
        run_digest_processor()
        run_curator()
        run_email_pipeline()
        logger.info("=== Pipeline completed successfully ===")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
    finally:
        global _pipeline_running
        _pipeline_running = False


@app.get("/", summary="Health check")
def health_check():
    """Returns service status. Used by Render to confirm the web service is alive."""
    return {"status": "ok", "service": "ai-news-collector"}


@app.post("/run", summary="Trigger the news pipeline")
def trigger_pipeline(background_tasks: BackgroundTasks):
    """
    Manually triggers the full AI news pipeline:
    1. Scrape YouTube, Anthropic, OpenAI
    2. Generate digests
    3. Curate top articles
    4. Send email digest
    """
    global _pipeline_running

    with _pipeline_lock:
        if _pipeline_running:
            return JSONResponse(
                status_code=409,
                content={"status": "busy", "message": "Pipeline is already running."},
            )
        _pipeline_running = True

    background_tasks.add_task(_run_pipeline_in_background)

    return {
        "status": "started",
        "message": "Pipeline triggered successfully. Check logs for progress.",
    }


@app.get("/status", summary="Pipeline status")
def pipeline_status():
    """Returns whether a pipeline run is currently active."""
    return {"pipeline_running": _pipeline_running}
