from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import HTMLResponse

from app.config import settings
from app.dependencies import get_store
from app.models import NoteCreate, NoteList, NoteMeta
from app.rendering import CONTENT_SECURITY_POLICY, render_fragment, render_page
from app.storage import NoteStore, derive_title

router = APIRouter(prefix="/notes", tags=["notes"])

ALLOWED_EXTENSIONS = {".md", ".markdown"}


# Plain status codes: Starlette renamed the 413/422 constants between releases.
TOO_LARGE = 413
UNSUPPORTED_TYPE = 415
UNPROCESSABLE = 422
NOT_FOUND = 404


def _check_size(size_bytes: int) -> None:
    if size_bytes > settings.max_note_bytes:
        raise HTTPException(TOO_LARGE, f"Note exceeds the {settings.max_note_bytes}-byte limit.")


@router.get("", response_model=NoteList)
def list_notes(
    limit: int = Query(50, ge=1, le=100, description="Most notes to return."),
    offset: int = Query(0, ge=0, description="Notes to skip, for paging."),
    store: NoteStore = Depends(get_store),
) -> NoteList:
    """List saved notes, newest first."""
    notes = store.list_all()
    return NoteList(total=len(notes), limit=limit, offset=offset, notes=notes[offset : offset + limit])


@router.post("", response_model=NoteMeta, status_code=status.HTTP_201_CREATED)
def save_note(note: NoteCreate, store: NoteStore = Depends(get_store)) -> NoteMeta:
    """Save a note passed in as Markdown text."""
    if not note.content.strip():
        raise HTTPException(UNPROCESSABLE, "Note content is empty.")
    _check_size(len(note.content.encode("utf-8")))
    return store.save(note.content, note.title)


@router.post("/upload", response_model=NoteMeta, status_code=status.HTTP_201_CREATED)
async def upload_note(
    file: UploadFile = File(..., description="A .md or .markdown file."),
    title: str | None = Form(default=None, max_length=200),
    store: NoteStore = Depends(get_store),
) -> NoteMeta:
    """Save a note uploaded as a Markdown file."""
    original = Path(file.filename or "")
    if original.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(UNSUPPORTED_TYPE, "Only .md and .markdown files are accepted.")
    raw = await file.read(settings.max_note_bytes + 1)
    _check_size(len(raw))
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(UNPROCESSABLE, "File must be UTF-8 text.")
    if not content.strip():
        raise HTTPException(UNPROCESSABLE, "Note content is empty.")
    return store.save(content, title or derive_title(content, fallback=original.stem or "Untitled"))


@router.get(
    "/{note_id}/html",
    response_class=HTMLResponse,
    responses={404: {"description": "No note with this id."}},
)
def render_note(
    note_id: str,
    fragment: bool = Query(
        False, description="Return only the rendered body, not a full HTML page."
    ),
    store: NoteStore = Depends(get_store),
) -> HTMLResponse:
    """Return a saved note rendered as HTML."""
    found = store.get(note_id)
    if found is None:
        raise HTTPException(NOT_FOUND, "Note not found.")
    meta, content = found
    html = render_fragment(content) if fragment else render_page(content, meta.title)
    return HTMLResponse(html, headers={"Content-Security-Policy": CONTENT_SECURITY_POLICY})
