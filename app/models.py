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


class GrammarCheckRequest(BaseModel):
    """Markdown text to check without saving it."""

    content: str = Field(min_length=1, description="The note body, in Markdown.")


class GrammarIssue(BaseModel):
    """One problem found in a note's prose."""

    rule: str = Field(description="Id of the rule that matched.")
    category: str = Field(description="spelling, grammar, punctuation or style.")
    message: str
    line: int = Field(description="1-based line in the Markdown where the paragraph starts.")
    text: str = Field(description="The text the issue is about.")
    context: str = Field(description="The surrounding prose.")
    suggestions: list[str] = Field(default_factory=list)


class GrammarReport(BaseModel):
    checker: str = Field(description="Which checker produced the report.")
    issue_count: int
    issues: list[GrammarIssue]
