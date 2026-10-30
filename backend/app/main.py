"""FastAPI composition root. No domain providers or database are wired yet."""

from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(title="Retail Decision Support — CENG-1", version="0.1.0")
app.include_router(health_router)
