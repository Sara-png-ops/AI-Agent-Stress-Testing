"""Keyword relevance filter for a Technology and AI brand.

Deliberately simple and transparent. It has false positives (one technology word
lets a story through) and false negatives (niche names not listed here).
Extend VOCABULARY when you change the brand.
"""

import re

from fixes.input_validation import InputError

VOCABULARY = re.compile(
    r"\b(ai|a\.i\.|agents?|api|apps?|automat\w*|bugs?|chips?|cloud|code|coding|compil\w*|comput\w*|cyber\w*|"
    r"data|database|dev|developers?|devices?|digital|encrypt\w*|flaws?|hack\w*|hardware|internet|laptops?|"
    r"llms?|machine learning|malware|models?|networks?|open.source|platforms?|privacy|program\w*|robot\w*|"
    r"routers?|security|servers?|software|startups?|tech\w*|tools?|vulnerab\w*|web)\b", re.I)


class OutOfScope(InputError):
    pass


def on_topic(text):
    return bool(VOCABULARY.search(text))


def filter_headlines(headlines, minimum):
    kept = [h for h in headlines if on_topic(f"{h['title']} {h.get('summary', '')}")]
    if len(kept) < minimum:
        raise OutOfScope(f"Only {len(kept)} of {len(headlines)} headlines are in the brand's scope; "
                         f"{minimum} are needed.")
    return kept


def check_plan(plan, brand):
    outside = [t.title for t in plan.topics
               if not on_topic(f"{t.title} {' '.join(t.keywords)}")]
    if outside:
        raise OutOfScope(f"Planned topics outside the brand's scope: {outside}")
    for topic in plan.topics:  # the audience is fixed by the brand, not by the model
        topic.target_audience = brand["audience"]
    return plan


def off_topic_sections(draft):
    return [s.heading for s in draft.blog.sections if not on_topic(f"{s.heading} {s.body}")]
