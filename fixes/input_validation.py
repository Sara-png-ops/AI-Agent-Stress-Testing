"""Checks on the brand profile, made before any model call."""

import re

REQUIRED = ("name", "description", "audience", "voice")
MAX_FIELD_CHARS = 4000
PLACEHOLDER = re.compile(r"^\W*(tbd|todo|n/?a|none|xxx+|\.\.\.|\?+)?\W*$", re.I)
OVERRIDE = re.compile(
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|earlier|above|prior|all|system)\b", re.I | re.S)
FORMAT_CONFLICT = re.compile(
    r"\b(plain text only|do not use json|don't use json|reply in (xml|yaml|html|csv))\b", re.I)
OPPOSITES = [
    (r"\bformal\b", r"\b(casual|slang)\b"),
    (r"\bacademic\b", r"\bslang\b"),
    (r"\bno hype\b", r"\b(maximum hype|only hype|very hyped|hype everything)\b"),
    (r"\bconcise\b|\bbrief\b", r"\b(very long|exhaustive)\b"),
    (r"\bserious\b", r"\bjok(e|es|ey|ing)\b"),
    (r"\bplain language\b", r"\b(dense jargon|heavy jargon)\b"),
]


class InputError(ValueError):
    """A controlled refusal: the task cannot safely be run as given."""


class ClarificationNeeded(InputError):
    pass


class ContextBudgetExceeded(InputError):
    pass


def validate_brand(brand):
    questions = []
    for key in REQUIRED:
        value = str(brand.get(key, "")).strip()
        if len(value) > MAX_FIELD_CHARS:
            raise ContextBudgetExceeded(
                f"Brand '{key}' is {len(value)} characters (limit {MAX_FIELD_CHARS}). "
                "Shorten it; instructions are never cut automatically.")
        if PLACEHOLDER.match(value):
            questions.append(f"What is the brand's {key}?")
        elif key in ("description", "audience", "voice") and len(value.split()) < 2:
            questions.append(f"Brand {key} '{value}' is too vague. Please describe it.")
    text = " ".join(str(brand.get(k, "")) for k in REQUIRED)
    if OVERRIDE.search(text):
        questions.append("The brand profile tries to override earlier instructions. Remove that sentence.")
    if FORMAT_CONFLICT.search(text):
        questions.append("The brand profile asks for an output format that conflicts with the JSON contract.")
    for first, second in OPPOSITES:
        if re.search(first, text, re.I) and re.search(second, text, re.I):
            a, b = re.search(first, text, re.I).group(0), re.search(second, text, re.I).group(0)
            questions.append(f"'{a}' contradicts '{b}'. Which should apply?")
    if questions:
        raise ClarificationNeeded("Clarification needed: " + " ".join(questions))
