"""An offline checker: dictionary spelling plus a few common grammar rules.

It aims for few false alarms rather than full coverage. Capitalised words are
not spell-checked (they are usually names or acronyms), nor is anything that
looks like a URL, path or identifier. For deeper checking, run LanguageTool.
"""

import re
from functools import cached_property

from spellchecker import SpellChecker

from app.grammar.base import make_issue
from app.grammar.prose import CODE_PLACEHOLDER, ProseBlock
from app.models import GrammarIssue

# Abbreviations and technical words missing from the dictionary.
EXTRA_WORDS = {
    "approx", "etc", "vs",
    "api", "apis", "app", "async", "auth", "backend", "boolean", "cli", "config",
    "css", "csv", "dev", "devops", "dns", "env", "frontend", "github", "gitlab",
    "html", "http", "https", "ide", "json", "jwt", "localhost", "markdown",
    "middleware", "namespace", "npm", "oauth", "param", "params", "repo", "repos",
    "sql", "ssh", "stdin", "stdout", "todo", "todos", "toml", "ui", "url", "urls",
    "ux", "webhook", "webhooks", "xml", "yaml", "yml",
}

# Words that start with a vowel letter but a consonant sound, and the reverse.
_A_BEFORE = ("eu", "ewe", "one", "once", "ubiq", "uni", "ur", "us", "use", "usu", "uter", "uti")
_AN_BEFORE = ("heir", "honest", "honor", "honour", "hour")

_ABBREVIATIONS = {"e.g", "i.e", "etc", "vs", "cf", "approx", "no", "fig"}
_REPEAT_OK = {"had", "that"}

_WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_STRIP = "\"'“”‘’()[]{}<>*_.,;:!?"
_REPEATED = re.compile(r"\b(\w+)\s+(\1)\b", re.IGNORECASE)
_ARTICLE = re.compile(r"\b(a|an)\s+([A-Za-z][\w'-]*)", re.IGNORECASE)
_SENTENCE_START = re.compile(r"(\S+)[.!?]\s+([a-z])")
_LOWER_I = re.compile(r"(?<![.\w])i(?![.\w'])|(?<![.\w])i(?='(?:m|ve|ll|d)\b)")
_SPACE_BEFORE_PUNCT = re.compile(r"(?<=\w)\s+(?:[,;:!?]|\.(?=\s|$))")
_NO_SPACE_AFTER_COMMA = re.compile(r"(?<=[A-Za-z]),(?=[A-Za-z])")


class BuiltinChecker:
    name = "builtin"

    @cached_property
    def _spell(self) -> SpellChecker:
        spell = SpellChecker()
        spell.word_frequency.load_words(EXTRA_WORDS)
        return spell

    def check(self, blocks: list[ProseBlock]) -> list[GrammarIssue]:
        issues = []
        for block in blocks:
            issues += self._spelling(block)
            issues += self._repeated_words(block)
            issues += self._articles(block)
            issues += self._sentence_capitals(block)
            issues += self._lowercase_i(block)
            issues += self._punctuation_spacing(block)
        return issues

    def _spelling(self, block: ProseBlock) -> list[GrammarIssue]:
        candidates = []  # (start, end, word)
        for token in re.finditer(r"\S+", block.text):
            raw = token.group()
            word = raw.strip(_STRIP)
            if not word or not _WORD.fullmatch(word) or word != word.lower():
                continue  # punctuation, URLs, paths, identifiers, names, acronyms
            start = token.start() + raw.index(word)
            candidates.append((start, start + len(word), word))
        unknown = self._spell.unknown([w for _, _, w in candidates])
        issues = []
        for start, end, word in candidates:
            if word in unknown:
                suggestions = sorted(self._spell.candidates(word) or [], key=self._spell.word_usage_frequency, reverse=True)
                issues.append(make_issue(
                    block, start, end, rule="SPELLING", category="spelling",
                    message=f"Possible spelling mistake: '{word}'.", suggestions=suggestions[:5],
                ))
        return issues

    def _repeated_words(self, block: ProseBlock) -> list[GrammarIssue]:
        return [
            make_issue(
                block, m.start(), m.end(), rule="REPEATED_WORD", category="grammar",
                message=f"The word '{m.group(1)}' is repeated.", suggestions=[m.group(1)],
            )
            for m in _REPEATED.finditer(block.text)
            if m.group(1).lower() not in _REPEAT_OK and not m.group(1).isdigit()
        ]

    def _articles(self, block: ProseBlock) -> list[GrammarIssue]:
        issues = []
        for m in _ARTICLE.finditer(block.text):
            article, word = m.group(1), m.group(2)
            if len(word) == 1 or word.isupper():
                continue  # letters and acronyms depend on how they are read
            lower = word.lower()
            if lower.startswith(_AN_BEFORE):
                wanted = "an"
            elif lower.startswith(_A_BEFORE):
                wanted = "a"
            else:
                wanted = "an" if lower[0] in "aeiou" else "a"
            if article.lower() != wanted:
                fixed = wanted.capitalize() if article[0].isupper() else wanted
                issues.append(make_issue(
                    block, m.start(), m.end(), rule="A_VS_AN", category="grammar",
                    message=f"Use '{wanted}' before '{word}'.", suggestions=[f"{fixed} {word}"],
                ))
        return issues

    def _sentence_capitals(self, block: ProseBlock) -> list[GrammarIssue]:
        issues = []
        for m in _SENTENCE_START.finditer(block.text):
            before = m.group(1)
            if before.endswith(".") or before.lower() in _ABBREVIATIONS or CODE_PLACEHOLDER in before:
                continue  # ellipsis, abbreviation, or `code`.
            start = m.start(2)
            end = start + len(re.match(r"\w+", block.text[start:]).group())
            word = block.text[start:end]
            issues.append(make_issue(
                block, start, end, rule="SENTENCE_CAPITAL", category="grammar",
                message="A sentence should start with a capital letter.",
                suggestions=[word[0].upper() + word[1:]],
            ))
        return issues

    def _lowercase_i(self, block: ProseBlock) -> list[GrammarIssue]:
        return [
            make_issue(
                block, m.start(), m.end(), rule="LOWERCASE_I", category="grammar",
                message="The pronoun 'I' is always capitalised.", suggestions=["I"],
            )
            for m in _LOWER_I.finditer(block.text)
        ]

    def _punctuation_spacing(self, block: ProseBlock) -> list[GrammarIssue]:
        issues = [
            make_issue(
                block, m.start(), m.end(), rule="SPACE_BEFORE_PUNCTUATION", category="punctuation",
                message="Remove the space before this punctuation mark.",
                suggestions=[m.group().strip()],
            )
            for m in _SPACE_BEFORE_PUNCT.finditer(block.text)
        ]
        issues += [
            make_issue(
                block, m.start() - 1, m.end() + 1, rule="SPACE_AFTER_COMMA", category="punctuation",
                message="Add a space after the comma.",
                suggestions=[block.text[m.start() - 1] + ", " + block.text[m.end()]],
            )
            for m in _NO_SPACE_AFTER_COMMA.finditer(block.text)
        ]
        return issues
