from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.core.config import settings
from app.core.logging import setup_logging
from app.db.engine import engine, Base
from app.api import health, projects, chat, rag, agents

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("NexusAI starting up — env=%s", settings.app_env)
    # Create tables (alembic handles migrations in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    logger.info("NexusAI shutting down")
    await engine.dispose()


app = FastAPI(
    title="NexusAI",
    description="Enterprise Multi-Agent Knowledge, Automation & Evaluation Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics at /metrics
Instrumentator().instrument(app).expose(app)

# OpenTelemetry tracing
FastAPIInstrumentor.instrument_app(app)

# Routers
app.include_router(health.router, tags=["Health"])
app.include_router(projects.router, prefix="/api/v1", tags=["Projects"])
app.include_router(chat.router, prefix="/api/v1", tags=["Chat"])
app.include_router(rag.router, prefix="/api/v1", tags=["RAG"])
app.include_router(agents.router, prefix="/api/v1", tags=["Agents"])
