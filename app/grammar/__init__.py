"""Grammar checking for Markdown notes.

Markdown is first reduced to prose blocks (see prose.py) so that markup, code
and URLs are not checked. A checker then reports issues for those blocks:

* BuiltinChecker: offline spelling and grammar rules, the default.
* LanguageToolChecker: a LanguageTool server, used when MDAPP_LANGUAGETOOL_URL is set.
"""

from app.grammar.base import Checker, CheckerUnavailable
from app.grammar.builtin import BuiltinChecker
from app.grammar.languagetool import LanguageToolChecker
from app.grammar.prose import ProseBlock, extract_prose

__all__ = [
    "BuiltinChecker",
    "Checker",
    "CheckerUnavailable",
    "LanguageToolChecker",
    "ProseBlock",
    "extract_prose",
]
