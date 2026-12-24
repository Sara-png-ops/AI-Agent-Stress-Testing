"""Controlled retries for the model API, and tolerant JSON extraction."""

import re
import time

import requests

RETRY_STATUS = (429, 500, 502, 503, 504, 529)
ATTEMPTS = 3


def post_with_retry(post, *args, **kwargs):
    """Returns (response, body). Raises RuntimeError with a clear message."""
    problem = ""
    for attempt in range(ATTEMPTS):
        try:
            response = post(*args, **kwargs)
        except (requests.Timeout, requests.ConnectionError) as error:
            problem = f"{type(error).__name__}: {error}"
        else:
            if response.status_code not in RETRY_STATUS:
                if not response.ok:
                    raise RuntimeError(f"Claude API {response.status_code}: {response.text[:300]}")
                try:
                    return response, response.json()
                except ValueError as error:
                    problem = f"unreadable response body: {error}"
            else:
                problem = f"HTTP {response.status_code}"
        if attempt < ATTEMPTS - 1:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Claude API failed after {ATTEMPTS} attempts: {problem}")


def extract_json(text):
    """The outermost {...} block, if the model wrapped it in prose or fences."""
    match = re.search(r"\{.*\}", text, re.S)
    return match.group(0) if match else text.strip()
