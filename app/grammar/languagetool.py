"""Check notes with a LanguageTool server (https://languagetool.org).

The whole note is sent in one request, using LanguageTool's annotated-text
format so inline-code placeholders are treated as markup, and the matches are
mapped back to their blocks.
"""

import bisect
import json

import httpx

from app.grammar.base import CheckerUnavailable, make_issue
from app.grammar.prose import CODE_PLACEHOLDER, ProseBlock
from app.models import GrammarIssue

_SEPARATOR = "\n\n"
_CATEGORIES = {"misspelling": "spelling", "typographical": "punctuation", "grammar": "grammar"}


class LanguageToolChecker:
    name = "languagetool"

    def __init__(self, base_url: str, language: str = "en-US", timeout: float = 10.0,
                 client: httpx.Client | None = None) -> None:
        self.url = base_url.rstrip("/") + "/v2/check"
        self.language = language
        self.timeout = timeout
        self.client = client or httpx.Client()

    def check(self, blocks: list[ProseBlock]) -> list[GrammarIssue]:
        if not blocks:
            return []
        annotation, starts = self._annotate(blocks)
        try:
            response = self.client.post(
                self.url,
                data={"language": self.language, "data": json.dumps({"annotation": annotation})},
                timeout=self.timeout,
            )
            response.raise_for_status()
            matches = response.json()["matches"]
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise CheckerUnavailable(f"LanguageTool request failed: {exc}") from exc

        issues = []
        for match in matches:
            offset, length = match["offset"], match["length"]
            i = bisect.bisect_right(starts, offset) - 1
            if i < 0 or offset + length > starts[i] + len(blocks[i].text):
                continue  # falls in a separator; nothing to point at
            rule = match.get("rule", {})
            issues.append(make_issue(
                blocks[i], offset - starts[i], offset + length - starts[i],
                rule=rule.get("id", "LANGUAGETOOL"),
                category=_CATEGORIES.get(rule.get("issueType", ""), "style"),
                message=match.get("message", ""),
                suggestions=[r["value"] for r in match.get("replacements", [])[:5]],
            ))
        return issues

    @staticmethod
    def _annotate(blocks: list[ProseBlock]) -> tuple[list[dict], list[int]]:
        """Annotated text for the blocks, and where each block starts in it."""
        annotation, starts, pos = [], [], 0
        for i, block in enumerate(blocks):
            if i:
                annotation.append({"text": _SEPARATOR})
                pos += len(_SEPARATOR)
            starts.append(pos)
            for j, piece in enumerate(block.text.split(CODE_PLACEHOLDER)):
                if j:
                    annotation.append({"markup": CODE_PLACEHOLDER, "interpretAs": "code"})
                if piece:
                    annotation.append({"text": piece})
            pos += len(block.text)
        return annotation, starts
