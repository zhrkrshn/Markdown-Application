"""FastAPI entry point. Run with: uvicorn app.main:app --reload"""

from fastapi import FastAPI

from app.config import settings
from app.routers import grammar, health, notes

app = FastAPI(title=settings.app_name)
app.include_router(health.router)
app.include_router(notes.router)
app.include_router(grammar.router)
