from typing import Protocol

from app.grammar.prose import CODE_PLACEHOLDER, ProseBlock
from app.models import GrammarIssue

CONTEXT_CHARS = 40


class CheckerUnavailable(Exception):
    """The checker could not be reached or gave an unusable answer."""


class Checker(Protocol):
    name: str

    def check(self, blocks: list[ProseBlock]) -> list[GrammarIssue]: ...


def _shown(text: str) -> str:
    """Display inline-code placeholders as `…`."""
    return text.replace(CODE_PLACEHOLDER, "`…`")


def make_issue(
    block: ProseBlock,
    start: int,
    end: int,
    *,
    rule: str,
    category: str,
    message: str,
    suggestions: list[str] | None = None,
) -> GrammarIssue:
    """Build an issue for block.text[start:end], with a short context snippet."""
    lo, hi = max(0, start - CONTEXT_CHARS), min(len(block.text), end + CONTEXT_CHARS)
    context = ("…" if lo else "") + block.text[lo:hi] + ("…" if hi < len(block.text) else "")
    return GrammarIssue(
        rule=rule,
        category=category,
        message=message,
        line=block.line,
        text=_shown(block.text[start:end]),
        context=_shown(context),
        suggestions=suggestions or [],
    )
