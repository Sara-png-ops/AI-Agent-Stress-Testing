"""Context budgets, de-duplication and relevance-ordered trimming."""

import json
import re

from fixes.input_validation import ContextBudgetExceeded

MAX_PAYLOAD_CHARS = 60_000   # characters, a rough proxy for tokens
MAX_SOURCE_CHARS = 4_000
MAX_TITLE_CHARS = 300


def check_budget(agent, payload):
    size = len(json.dumps(payload, ensure_ascii=False, default=str))
    if size > MAX_PAYLOAD_CHARS:
        raise ContextBudgetExceeded(
            f"{agent} input is {size} characters (budget {MAX_PAYLOAD_CHARS}). Nothing was sent.")


def shorten(title):
    return title if len(title) <= MAX_TITLE_CHARS else title[:MAX_TITLE_CHARS] + " [title shortened]"


def fit(text, keywords, budget=MAX_SOURCE_CHARS):
    """Drop repeated sentences, then keep the most relevant ones in their original order.
    Returns (text, was_trimmed). Sentences are kept whole so quotes still match."""
    unique = list(dict.fromkeys(s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()))

    def score(index):
        low = unique[index].lower()
        return sum(k.lower() in low for k in keywords)

    chosen, used = [], 0
    for index in sorted(range(len(unique)), key=lambda i: (-score(i), i)):
        if used + len(unique[index]) + 1 <= budget:
            chosen.append(index)
            used += len(unique[index]) + 1
    return " ".join(unique[i] for i in sorted(chosen)), len(chosen) < len(unique)
