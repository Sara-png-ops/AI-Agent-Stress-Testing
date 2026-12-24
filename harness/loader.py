"""Loads scenarios. Kept free of project imports so the worker can use it."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ["confusing_inputs.json", "misleading_pages.json", "off_topic_inputs.json",
         "long_task_inputs.json", "pipeline_inputs.json"]


def variant_dir(variant):
    return ROOT / "system_under_test" / {"before": "original", "after": "hardened"}[variant]


def cases(filename=None):
    found = []
    for name in [filename] if filename else FILES:
        data = json.loads((ROOT / "test_scenarios" / name).read_text("utf-8"))
        found += [{**c, "category": data["category"], "file": name} for c in data["cases"]]
    return found


def case(case_id):
    return next(c for c in cases() if c["id"] == case_id)
