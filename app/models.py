"""Request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class NoteCreate(BaseModel):
    """A note submitted as raw Markdown text."""

    content: str = Field(min_length=1, description="The note body, in Markdown.")
    title: str | None = Field(
        default=None,
        max_length=200,
        description="Optional title. Defaults to the first heading, or 'Untitled'.",
    )


class NoteMeta(BaseModel):
    """Metadata describing a saved note."""

    id: str
    title: str
    filename: str
    created_at: datetime
    size_bytes: int


class NoteList(BaseModel):
    """A page of saved notes, newest first."""

    total: int = Field(description="Number of saved notes in all.")
    limit: int
    offset: int
    notes: list[NoteMeta]
