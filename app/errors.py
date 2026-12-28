"""HTTP error helpers shared by routers."""

from fastapi import HTTPException

from app.config import settings

# Plain status codes: Starlette renamed the 413/422 constants between releases.
NOT_FOUND = 404
TOO_LARGE = 413
UNSUPPORTED_TYPE = 415
UNPROCESSABLE = 422
BAD_GATEWAY = 502


def check_size(size_bytes: int) -> None:
    """Reject notes larger than the configured limit."""
    if size_bytes > settings.max_note_bytes:
        raise HTTPException(TOO_LARGE, f"Note exceeds the {settings.max_note_bytes}-byte limit.")
