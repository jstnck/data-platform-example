
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.config import get_settings
from app.database import db
from app.logging import logger
from app.api import stats

API_VERSION = "0.1.0"

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan events.

    Startup: Test database connection
    Shutdown: Close database connection
    """
    # Startup
    settings = get_settings()
    logger.info(f"Starting NBA Data API in {settings.environment} mode")

    # Test database connection
    if db.test_connection():
        logger.info("MotherDuck connection successful")
    else:
        logger.error("MotherDuck connection failed")

    yield

    # Shutdown
    db.close()
    logger.info("NBA Data API shutdown complete")


# Create FastAPI app
settings = get_settings()
app = FastAPI(
    title="NBA Prediction API",
    description="FastAPI backend for NBA analytics and ML predictions",
    version=f"{API_VERSION}",
    lifespan=lifespan,
)

# Include routers
app.include_router(stats.router, prefix=settings.api_v1_prefix)

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "NBA Data API",
        "version": f"{API_VERSION}",
        "docs": "/docs",
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    db_healthy = db.test_connection()
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "environment": settings.environment,
    }
