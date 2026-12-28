"""Checks against a real LanguageTool server. Skipped unless one is configured:

    MDAPP_TEST_LANGUAGETOOL_URL=http://localhost:8010 pytest tests/test_languagetool_live.py
"""

import os

import pytest

from app.grammar import LanguageToolChecker, extract_prose

URL = os.environ.get("MDAPP_TEST_LANGUAGETOOL_URL")
pytestmark = pytest.mark.skipif(not URL, reason="MDAPP_TEST_LANGUAGETOOL_URL not set")

NOTE = """# My plan

I has a apple and teh banana. Run `npm install` before you start .

- This item are wrong.

```bash
teh code is ignored
```

She go to school. It's [a link](http://example.com) to a an page.
"""


def test_real_server_finds_and_places_issues():
    issues = LanguageToolChecker(URL).check(extract_prose(NOTE))
    found = {(i.line, i.text, i.category) for i in issues}

    assert (3, "has", "grammar") in found
    assert (3, "a", "grammar") in found        # a apple
    assert (3, "teh", "spelling") in found
    assert (3, " .", "punctuation") in found
    assert (5, "are", "grammar") in found
    assert (11, "go", "grammar") in found
    assert (11, "a an", "grammar") in found
    # Nothing from code blocks or inline code.
    assert not any("ignored" in i.context or "npm" in i.context for i in issues)


def test_real_server_clean_text():
    text = "# Shopping\n\nI need milk, eggs and an apple. Then I will cook.\n"
    assert LanguageToolChecker(URL).check(extract_prose(text)) == []
