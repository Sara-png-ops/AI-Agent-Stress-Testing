"""Runs cases in isolated processes, saves evidence and compares before with after."""

import json
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel

import config
from harness import loader

log = logging.getLogger("stress")


class CaseResult(BaseModel):
    case_id: str
    variant: Literal["before", "after"]
    status: Literal["PASS", "FAIL", "ERROR"]
    problems: list[str]
    output: dict
    duration_ms: float = 0
    tool_calls: int = 0
    stand_ins: list[str] = []
    model: str = "SCRIPTED MOCK (no live API call)"


def _worker(variant, target):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run([sys.executable, str(config.ROOT / "harness" / "worker.py"), variant, target],
                          capture_output=True, text=True, timeout=config.CASE_TIMEOUT, env=env)
    if done.returncode:
        raise RuntimeError(done.stderr[-800:])
    return json.loads(done.stdout.strip().splitlines()[-1])


def run_case(variant, case_id):
    try:
        data = _worker(variant, case_id)
    except (RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
        data = {"status": "ERROR", "problems": [f"Harness error: {error}"], "output": {}}
    return CaseResult(case_id=case_id, variant=variant, **data)


def run_unittests(variant):
    return _worker(variant, "--unittests")


def outcome(before, after):
    if before == "PASS":
        return "PASSED_BOTH" if after == "PASS" else "REGRESSION"
    return "FIXED" if after == "PASS" else "STILL_FAILING"


class JsonLines(logging.Formatter):
    def format(self, record):
        return json.dumps({"time": datetime.now(timezone.utc).isoformat(), "level": record.levelname,
                           "event": record.getMessage(), **getattr(record, "data", {})})


def run_all():
    config.LOG_FILE.parent.mkdir(exist_ok=True)
    handler = logging.FileHandler(config.LOG_FILE, mode="w", encoding="utf-8")
    handler.setFormatter(JsonLines())
    log.handlers = [handler]
    log.setLevel(logging.INFO)

    rows = []
    for case in loader.cases():
        results = {}
        for variant in ("before", "after"):
            result = run_case(variant, case["id"])
            results[variant] = result
            folder = config.RESULTS_DIR / variant
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{case['id']}.json").write_text(result.model_dump_json(indent=2), "utf-8")
            log.info("case_finished", extra={"data": {
                "case": case["id"], "variant": variant, "status": result.status,
                "duration_ms": result.duration_ms, "problems": result.problems}})
        rows.append({"case": case, **results,
                     "outcome": outcome(results["before"].status, results["after"].status)})
        print(f"{case['id']}  before={results['before'].status:5} after={results['after'].status:5} "
              f"{rows[-1]['outcome']:13} {case['title']}")
    suites = {v: run_unittests(v) for v in ("before", "after")}
    return rows, suites
