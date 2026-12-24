"""Shared assertions for the category test files.

For each case: the original must behave as documented (so the evidence stays
reproducible) and the hardened version must meet the expectation. Open
limitations and the known regression are strict xfails.
"""

import json

import pytest

import config
from harness import loader, runner

NOTES = json.loads((config.SCENARIO_DIR / "failure_notes.json").read_text("utf-8"))
OPEN = {"A07", "B18", "B19", "C08", "C09", "P01"}
PASSED_ORIGINALLY_BUT_HAS_NOTE = {"C08"}


def params(filename):
    for case in loader.cases(filename):
        marks = [pytest.mark.xfail(reason=NOTES[case["id"]]["fix"], strict=True)] if case["id"] in OPEN else []
        yield pytest.param(case["id"], id=f"{case['id']}-{case['title']}", marks=marks)


def check(case_id):
    before = runner.run_case("before", case_id)
    after = runner.run_case("after", case_id)
    expected = "FAIL" if case_id in NOTES and case_id not in PASSED_ORIGINALLY_BUT_HAS_NOTE else "PASS"
    assert before.status == expected, f"baseline changed: {before.problems}"
    assert after.status == "PASS", after.problems
