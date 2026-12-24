"""Runs ONE case against ONE variant in its own process and prints JSON.

Usage: python worker.py before|after CASE_ID
       python worker.py before|after --unittests
"""

import contextlib
import importlib.util
import io
import json
import logging
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "harness" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _evaluate(checks, seen):
    """Compare expected with actual. Returns a list of mismatches."""
    problems = []
    error, types = seen.get("error"), seen.get("error_types", [])
    wanted = checks.get("raises")
    if wanted:
        if wanted not in types:
            problems.append(f"expected a controlled {wanted}, got {error or 'no error'}")
    elif error:
        problems.append(f"unexpected {error}")
    for key, value in checks.items():
        if key == "raises":
            continue
        operator, _, field = key.partition(":")
        actual = seen.get(field)
        if actual is None:
            if operator != "absent":
                problems.append(f"{field}: nothing was produced")
            continue
        ok = {"equals": lambda: actual == value,
              "present": lambda: value.lower() in str(actual).lower(),
              "absent": lambda: value.lower() not in str(actual).lower(),
              "max": lambda: actual <= value}[operator]()
        if not ok:
            problems.append(f"{field}: expected {operator} {value!r}, got {str(actual)[:160]!r}")
    return problems


def main():
    variant, target = sys.argv[1], sys.argv[2]
    framework = _load("loader")
    sut = framework.variant_dir(variant)
    case = None if target == "--unittests" else framework.case(target)
    sys.path[0:1] = [str(sut)]
    sys.path.append(str(ROOT))  # for the fixes/ package
    logging.disable(logging.CRITICAL)

    with tempfile.TemporaryDirectory() as folder:
        import config
        config.OUTPUT_DIR = Path(folder) / "outputs"
        config.LOG_FILE = Path(folder) / "tool_calls.jsonl"
        replaced = _load("shims").install(sut)

        if case is None:
            stream = io.StringIO()
            suite = unittest.defaultTestLoader.discover(str(sut / "tests"), top_level_dir=str(sut))
            result = unittest.TextTestRunner(stream=stream).run(suite)
            broken = [t.id().split(".")[-1] for t, _ in result.errors + result.failures]
            print(json.dumps({"run": result.testsRun, "failed": broken, "output": stream.getvalue()}))
            return

        probes = _load("probes")
        seen = {}
        start = time.perf_counter()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                probes.PROBES[case["probe"]](case["input"], seen)
        except Exception as error:
            seen["error"] = f"{type(error).__name__}: {str(error)[:300]}"
            seen["error_types"] = [c.__name__ for c in type(error).__mro__]
            seen["traceback"] = traceback.format_exc()[-1500:].replace(str(ROOT), "<project>")
        duration = round((time.perf_counter() - start) * 1000, 2)
        tool_log = (config.LOG_FILE.read_text("utf-8").splitlines()
                    if config.LOG_FILE.exists() else [])

    for key, value in seen.items():  # no machine-specific paths in saved evidence
        if isinstance(value, str):
            seen[key] = value.replace(str(ROOT), "<project>")
    problems = _evaluate(case["checks"], seen)
    for key, value in seen.items():  # keep saved evidence readable
        if isinstance(value, str) and len(value) > 1500:
            seen[key] = value[:1500] + f"... [{len(value)} characters in total]"
    print(json.dumps({"status": "FAIL" if problems else "PASS", "problems": problems,
                      "output": seen, "duration_ms": duration,
                      "tool_calls": len(tool_log), "stand_ins": replaced}))


if __name__ == "__main__":
    main()
