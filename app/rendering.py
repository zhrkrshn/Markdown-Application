"""Markdown to HTML rendering.

Uses markdown-it-py's "js-default" preset: CommonMark plus tables and
strikethrough. Raw HTML in a note is escaped rather than passed through, and
unsafe link schemes (javascript:, vbscript:, most data:) are not linked, so
rendered notes cannot inject script.
"""

from html import escape

from markdown_it import MarkdownIt

_md = MarkdownIt("js-default")

# Rendered pages carry no scripts; this header keeps it that way.
CONTENT_SECURITY_POLICY = "default-src 'none'; img-src * data:; style-src 'unsafe-inline'"

_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body {{ max-width: 48rem; margin: 2rem auto; padding: 0 1rem;
       font: 16px/1.6 system-ui, sans-serif; color: #222; }}
pre, code {{ background: #f4f4f4; border-radius: 4px; }}
pre {{ padding: .75rem; overflow-x: auto; }}
code {{ padding: .1rem .3rem; }}
pre code {{ padding: 0; }}
table {{ border-collapse: collapse; }}
th, td {{ border: 1px solid #ccc; padding: .3rem .6rem; }}
blockquote {{ margin-left: 0; padding-left: 1rem; border-left: 4px solid #ddd; color: #555; }}
img {{ max-width: 100%; }}
</style>
</head>
<body>
<article>
{body}</article>
</body>
</html>
"""


def render_fragment(markdown: str) -> str:
    """Render Markdown to an HTML fragment."""
    return _md.render(markdown)


def render_page(markdown: str, title: str) -> str:
    """Render Markdown to a standalone HTML document."""
    return _PAGE.format(title=escape(title), body=render_fragment(markdown))
