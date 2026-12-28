"""Shared FastAPI dependencies. Tests override these via app.dependency_overrides."""

from functools import lru_cache

from app.config import settings
from app.grammar import BuiltinChecker, Checker, LanguageToolChecker
from app.storage import NoteStore


def get_store() -> NoteStore:
    return NoteStore(settings.notes_dir)


@lru_cache
def get_checker() -> Checker:
    """One checker per process: the dictionary and HTTP client are reused."""
    if settings.languagetool_url:
        return LanguageToolChecker(
            settings.languagetool_url,
            language=settings.languagetool_language,
            timeout=settings.languagetool_timeout,
        )
    return BuiltinChecker()
