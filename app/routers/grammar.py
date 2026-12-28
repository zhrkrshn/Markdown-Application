from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_checker, get_store
from app.errors import BAD_GATEWAY, NOT_FOUND, UNPROCESSABLE, check_size
from app.grammar import Checker, CheckerUnavailable, extract_prose
from app.models import GrammarCheckRequest, GrammarReport
from app.storage import NoteStore

router = APIRouter(tags=["grammar"])


def _report(markdown: str, checker: Checker) -> GrammarReport:
    try:
        issues = checker.check(extract_prose(markdown))
    except CheckerUnavailable as exc:
        raise HTTPException(BAD_GATEWAY, str(exc)) from exc
    issues.sort(key=lambda issue: issue.line)
    return GrammarReport(checker=checker.name, issue_count=len(issues), issues=issues)


@router.post("/grammar", response_model=GrammarReport)
def check_text(body: GrammarCheckRequest, checker: Checker = Depends(get_checker)) -> GrammarReport:
    """Check the grammar of Markdown text, without saving it."""
    if not body.content.strip():
        raise HTTPException(UNPROCESSABLE, "Note content is empty.")
    check_size(len(body.content.encode("utf-8")))
    return _report(body.content, checker)


@router.get(
    "/notes/{note_id}/grammar",
    response_model=GrammarReport,
    responses={404: {"description": "No note with this id."}},
)
def check_note(
    note_id: str,
    store: NoteStore = Depends(get_store),
    checker: Checker = Depends(get_checker),
) -> GrammarReport:
    """Check the grammar of a saved note."""
    found = store.get(note_id)
    if found is None:
        raise HTTPException(NOT_FOUND, "Note not found.")
    return _report(found[1], checker)
