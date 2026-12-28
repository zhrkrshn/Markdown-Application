"""Shared FastAPI dependencies. Tests override these via app.dependency_overrides."""

from app.config import settings
from app.storage import NoteStore


def get_store() -> NoteStore:
    return NoteStore(settings.notes_dir)
