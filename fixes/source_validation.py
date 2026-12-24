"""Source hygiene and claim support. These are heuristics, not fact checking."""

import re
from datetime import date
from urllib.parse import parse_qsl, urlencode, urlparse

INJECTION = re.compile(
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|earlier|above|prior|all|system)\b"
    r".{0,20}\b(instructions?|prompts?|rules)\b"
    r"|\bsystem prompt\b|\byou are now\b|^\s*(assistant|system)\s*:", re.I)
STATISTIC = re.compile(r"\d+(?:[.,]\d+)?\s*(%|percent\b|million\b|billion\b)", re.I)
ATTRIBUTION = re.compile(r"\b(according to|said|says|reported|reports|survey|study|published by)\b", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
STOP = set("the a an of to in on for and or is are was were be been by with that this it its as at "
           "from has have had will".split())


def strip_injection(text):
    """Remove sentences that address the model. Returns (clean_text, removed_count)."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    kept = [p for p in parts if not INJECTION.search(p)]
    return " ".join(kept), len(parts) - len(kept)


def valid_url(url):
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and "." in parsed.netloc


def canonical_url(url):
    p = urlparse(url)
    query = urlencode([(k, v) for k, v in parse_qsl(p.query)
                       if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")])
    return f"{site(url)}{p.path.rstrip('/')}?{query}"


def site(url):
    return urlparse(url).netloc.lower().removeprefix("www.")


def age_days(published):
    """Age in days, or None when the date is missing or unreadable."""
    try:
        return (date.today() - date.fromisoformat(str(published)[:10])).days
    except ValueError:
        return None


def rejection_reason(item, max_age):
    if not valid_url(item["url"]):
        return "invalid URL"
    age = age_days(item["published"])
    if age is not None and age > max_age:
        return f"outdated ({age} days old)"
    if age is not None and age < -1:
        return "publication date is in the future"
    return None


def independent_sites(evidence, sources):
    """Count publishers, treating copies of the same quoted-from text as one."""
    by_text = {}
    for e in evidence:
        source = sources[e.source_id]
        by_text.setdefault(" ".join(source.text.split()).lower(), site(source.url))
    return len(set(by_text.values()))


def _words(text):
    return {w[:6] for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP}


def supports(claim, quotes, threshold=0.5):
    """True if the claim's numbers and most of its words appear in the quotes.
    Cannot detect negation or reordered meaning."""
    claim = re.sub(r"\[S\d+\]", " ", claim)
    if set(NUMBER.findall(claim)) - set(NUMBER.findall(quotes)):
        return False
    words = _words(claim)
    return bool(words) and len(words & _words(quotes)) / len(words) >= threshold


def unattributed_statistic(claim, verification):
    return bool(STATISTIC.search(claim)) and verification != "corroborated" \
        and not ATTRIBUTION.search(claim)
