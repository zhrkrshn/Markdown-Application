"""Reduce Markdown to the prose a grammar checker should see."""

import re
from dataclasses import dataclass

from markdown_it import MarkdownIt

# Stands in for inline code, so the words either side stay apart and rules
# can recognise it and leave it alone.
CODE_PLACEHOLDER = "\ufffc"

_md = MarkdownIt("js-default")
_SPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class ProseBlock:
    line: int  # 1-based line where the block starts in the Markdown
    text: str  # plain text, whitespace collapsed


def extract_prose(markdown: str) -> list[ProseBlock]:
    """Plain-text paragraphs, headings, list items and table cells.

    Code blocks are dropped, inline code becomes CODE_PLACEHOLDER, link and
    emphasis markup is removed (keeping the text), and images are skipped.
    """
    blocks = []
    for token in _md.parse(markdown):
        if token.type != "inline" or not token.children:
            continue
        parts = []
        for child in token.children:
            if child.type == "text":
                parts.append(child.content)
            elif child.type == "code_inline":
                parts.append(f" {CODE_PLACEHOLDER} ")
            elif child.type in ("softbreak", "hardbreak"):
                parts.append(" ")
        text = _SPACE.sub(" ", "".join(parts)).strip()
        if text:
            line = token.map[0] + 1 if token.map else 1
            blocks.append(ProseBlock(line=line, text=text))
    return blocks
