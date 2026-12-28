import json

import httpx
import pytest

from app.dependencies import get_checker
from app.grammar import BuiltinChecker, CheckerUnavailable, LanguageToolChecker, extract_prose
from app.grammar.prose import CODE_PLACEHOLDER
from app.main import app


@pytest.fixture(scope="module")
def builtin():
    return BuiltinChecker()  # loading the dictionary is the slow part; share it


def rules(checker, markdown):
    return [(i.rule, i.text) for i in checker.check(extract_prose(markdown))]


# --- Markdown to prose -------------------------------------------------------

def test_extract_prose_strips_markup_and_code():
    md = (
        "# Title\n\n"
        "Some **bold** and [a link](http://x.y) with `code`.\n"
        "Second line.\n\n"
        "```\nnot prose\n```\n\n"
        "- item one\n\n"
        "![alt text](img.png)\n"
    )
    blocks = extract_prose(md)
    assert [(b.line, b.text) for b in blocks] == [
        (1, "Title"),
        (3, f"Some bold and a link with {CODE_PLACEHOLDER} . Second line."),
        (10, "item one"),
    ]


# --- Built-in checker --------------------------------------------------------

def test_spelling_with_suggestions(builtin):
    [issue] = builtin.check(extract_prose("I recieve mail."))
    assert (issue.rule, issue.category, issue.text) == ("SPELLING", "spelling", "recieve")
    assert "receive" in issue.suggestions


@pytest.mark.parametrize("text", [
    "Alice met Bob in Zurich.",                # names
    "The FAQ and NASA pages.",                 # acronyms
    "Visit https://example.com/some_pth now.",  # URLs
    "Edit config_file.yml today.",              # identifiers and paths
    "The json api returns html.",              # tech words
    "Run `definately_wrng` first.",            # inline code
    "```\nteh wrng code\n```",                 # code blocks
    "We don't know if it's done.",             # contractions
])
def test_no_false_spelling_alarms(builtin, text):
    assert rules(builtin, text) == []


def test_repeated_word(builtin):
    assert rules(builtin, "This is is fine.") == [("REPEATED_WORD", "is is")]
    assert rules(builtin, "He had had enough.") == []


@pytest.mark.parametrize("text, expected", [
    ("It is a apple.", [("A_VS_AN", "a apple")]),
    ("It is an banana.", [("A_VS_AN", "an banana")]),
    ("An user and a hour.", [("A_VS_AN", "An user"), ("A_VS_AN", "a hour")]),
    ("A university, an honest man, a one-off, an FAQ, a URL.", []),
])
def test_a_vs_an(builtin, text, expected):
    assert rules(builtin, text) == expected


def test_a_vs_an_keeps_capital(builtin):
    [issue] = builtin.check(extract_prose("An user."))
    assert issue.suggestions == ["A user"]


def test_sentence_capital(builtin):
    assert rules(builtin, "Done. then more.") == [("SENTENCE_CAPITAL", "then")]
    assert rules(builtin, "Fruit, e.g. apples, etc. and more.") == []


def test_lowercase_i(builtin):
    assert rules(builtin, "Today i think i'm late.") == [("LOWERCASE_I", "i"), ("LOWERCASE_I", "i")]
    assert rules(builtin, "That is, i.e. this.") == []


def test_punctuation_spacing(builtin):
    assert rules(builtin, "Red ,green and blue,yellow .") == [
        ("SPACE_BEFORE_PUNCTUATION", " ,"),
        ("SPACE_BEFORE_PUNCTUATION", " ."),
        ("SPACE_AFTER_COMMA", "e,y"),
    ]
    assert rules(builtin, "It costs 1,000 dollars... maybe.") == []


def test_clean_text_has_no_issues(builtin):
    md = "# Shopping\n\nI need milk, eggs and an apple. Then I will cook.\n\n- Bread\n- Butter\n"
    assert builtin.check(extract_prose(md)) == []


def test_issue_reports_line_and_context(builtin):
    [issue] = builtin.check(extract_prose("# Title\n\nRun `cmd` then teh rest."))
    assert issue.line == 3
    assert issue.context == "Run `…` then teh rest."


# --- LanguageTool checker ----------------------------------------------------

def _lt_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_languagetool_sends_annotation_and_maps_matches():
    blocks = extract_prose("# Title\n\nUse `x` here.\n\nTeh end.")
    seen = {}

    def handler(request):
        form = dict(httpx.QueryParams(request.content.decode()))
        seen.update(form)
        text = "".join(a.get("text", a.get("markup", "")) for a in json.loads(form["data"])["annotation"])
        offset = text.index("Teh")
        return httpx.Response(200, json={"matches": [{
            "message": "Possible typo.", "offset": offset, "length": 3,
            "replacements": [{"value": "The"}],
            "rule": {"id": "MORFOLOGIK_RULE_EN_US", "issueType": "misspelling",
                     "category": {"id": "TYPOS"}},
        }]})

    checker = LanguageToolChecker("http://lt.test/", client=_lt_client(handler))
    [issue] = checker.check(blocks)

    assert seen["language"] == "en-US"
    annotation = json.loads(seen["data"])["annotation"]
    assert {"markup": CODE_PLACEHOLDER, "interpretAs": "code"} in annotation
    assert (issue.rule, issue.category, issue.text, issue.line) == ("MORFOLOGIK_RULE_EN_US", "spelling", "Teh", 5)
    assert issue.suggestions == ["The"]


@pytest.mark.parametrize("rule, expected", [
    ({"issueType": "misspelling", "category": {"id": "TYPOS"}}, "spelling"),
    ({"issueType": "misspelling", "category": {"id": "MISC"}}, "grammar"),   # a/an
    ({"issueType": "grammar", "category": {"id": "GRAMMAR"}}, "grammar"),
    ({"issueType": "duplication", "category": {"id": "MISC"}}, "grammar"),
    ({"issueType": "whitespace", "category": {"id": "TYPOGRAPHY"}}, "punctuation"),
    ({"issueType": "typographical", "category": {"id": "PUNCTUATION"}}, "punctuation"),
    ({"issueType": "style", "category": {"id": "STYLE"}}, "style"),
    ({}, "style"),
])
def test_languagetool_categories(rule, expected):
    from app.grammar.languagetool import _category

    assert _category(rule) == expected


def test_languagetool_errors_raise_unavailable():
    checker = LanguageToolChecker("http://lt.test", client=_lt_client(lambda r: httpx.Response(500)))
    with pytest.raises(CheckerUnavailable):
        checker.check(extract_prose("Hello."))


def test_languagetool_skips_request_for_empty_note():
    def handler(request):
        raise AssertionError("should not be called")

    assert LanguageToolChecker("http://lt.test", client=_lt_client(handler)).check([]) == []


# --- Endpoints ---------------------------------------------------------------

@pytest.fixture
def grammar_client(client, builtin):
    app.dependency_overrides[get_checker] = lambda: builtin
    return client


def test_check_text_endpoint(grammar_client):
    response = grammar_client.post("/grammar", json={"content": "# Note\n\nI recieve it."})
    assert response.status_code == 200
    body = response.json()
    assert body["checker"] == "builtin"
    assert body["issue_count"] == 1
    assert body["issues"][0]["text"] == "recieve"
    assert body["issues"][0]["line"] == 3


def test_check_text_rejects_empty_and_oversized(grammar_client, monkeypatch):
    from app.config import settings

    assert grammar_client.post("/grammar", json={"content": "  "}).status_code == 422
    monkeypatch.setattr(settings, "max_note_bytes", 5)
    assert grammar_client.post("/grammar", json={"content": "x" * 6}).status_code == 413


def test_check_saved_note_endpoint(grammar_client):
    note = grammar_client.post("/notes", json={"content": "This is is a note."}).json()
    body = grammar_client.get(f"/notes/{note['id']}/grammar").json()
    assert [i["rule"] for i in body["issues"]] == ["REPEATED_WORD"]


def test_check_saved_note_404(grammar_client):
    assert grammar_client.get(f"/notes/{'0' * 32}/grammar").status_code == 404


def test_checker_unavailable_is_502(client):
    class Down:
        name = "languagetool"

        def check(self, blocks):
            raise CheckerUnavailable("LanguageTool request failed: boom")

    app.dependency_overrides[get_checker] = lambda: Down()
    response = client.post("/grammar", json={"content": "Hello."})
    assert response.status_code == 502
    assert "boom" in response.json()["detail"]
