"""Builds the comparison report, the Markdown reports and the examples from results."""

import json
from collections import Counter
from datetime import datetime, timezone

import config

NOTICE = ("All model replies are SCRIPTED MOCKS. The code under test really ran; "
          "no live Claude call, feed request or web page fetch was made.")


def _notes():
    return json.loads((config.SCENARIO_DIR / "failure_notes.json").read_text("utf-8"))


def _cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def _short(result):
    return result.status if result.status == "PASS" else f"{result.status}: {'; '.join(result.problems)[:110]}"


def _summary(rows):
    out = {"cases": len(rows),
           "before_pass": sum(r["before"].status == "PASS" for r in rows),
           "after_pass": sum(r["after"].status == "PASS" for r in rows),
           **{k.lower(): v for k, v in Counter(r["outcome"] for r in rows).items()}}
    return out


def write_all(rows, suites):
    notes, stamp = _notes(), datetime.now(timezone.utc).isoformat(timespec="seconds")
    summary = _summary(rows)
    comparison = {"generated": stamp, "notice": NOTICE, "source_repository": config.SOURCE_REPO,
                  "source_commit": config.SOURCE_COMMIT, "summary": summary,
                  "original_unit_tests": {v: {"run": s["run"], "failed": s["failed"]}
                                          for v, s in suites.items()},
                  "cases": []}
    for r in rows:
        case, note = r["case"], notes.get(r["case"]["id"], {})
        comparison["cases"].append({
            "test_case": case["id"], "title": case["title"], "category": case["category"],
            "agent": case["agent"], "kind": case["kind"], "expected": case["expected"],
            "before_fix": r["before"].status, "problem": r["before"].problems,
            "fix_applied": note.get("fix", ""), "after_fix": r["after"].status,
            "after_problems": r["after"].problems, "outcome": r["outcome"]})
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / "comparison_report.json").write_text(json.dumps(comparison, indent=2), "utf-8")
    for variant, suite in suites.items():
        (config.RESULTS_DIR / variant / "original_unit_tests.txt").write_text(
            suite["output"].replace(str(config.ROOT), "<project>"), "utf-8")
    _stress_report(rows, suites, summary, notes, stamp)
    _failure_analysis(rows, notes)
    _examples(rows, stamp)
    return summary


def _stress_report(rows, suites, s, notes, stamp):
    lines = ["# Stress test report", "", f"Generated {stamp}. Source commit `{config.SOURCE_COMMIT[:7]}`.",
             "", f"**{NOTICE}**", "", "## Results", "",
             f"| | Original | Hardened |", "|---|---|---|",
             f"| Cases passed | {s['before_pass']} / {s['cases']} | {s['after_pass']} / {s['cases']} |"]
    for name, suite in (("Your 5 unit tests passing", None),):
        b, a = suites["before"], suites["after"]
        lines.append(f"| {name} | {b['run'] - len(b['failed'])} / {b['run']} | {a['run'] - len(a['failed'])} / {a['run']} |")
    lines += ["", f"Fixed: {s.get('fixed', 0)}. Passed both times: {s.get('passed_both', 0)}. "
              f"Still failing: {s.get('still_failing', 0)}. Regressions: {s.get('regression', 0)}.", "",
              "## By category", "", "| Category | Cases | Original passed | Hardened passed |", "|---|---|---|---|"]
    for category in dict.fromkeys(r["case"]["category"] for r in rows):
        group = [r for r in rows if r["case"]["category"] == category]
        lines.append(f"| {category} | {len(group)} | {sum(r['before'].status == 'PASS' for r in group)} | "
                     f"{sum(r['after'].status == 'PASS' for r in group)} |")
    lines += ["", "## What a baseline failure means", "",
              "| Kind | Baseline failures | Meaning |", "|---|---|---|"]
    kinds = Counter(r["case"]["kind"] for r in rows if r["before"].status != "PASS")
    lines += [f"| code | {kinds['code']} | The code does this regardless of which model is used. |",
              f"| safeguard | {kinds['safeguard']} | The code has no check if the model goes along with bad input. "
              "Whether real Claude would do so was not measured. |"]
    lines += ["", "## Comparison", "",
              "| Test Case | Before Fix | Problem | Fix Applied | After Fix |", "|---|---|---|---|---|"]
    for r in rows:
        note = notes.get(r["case"]["id"], {})
        lines.append(f"| {r['case']['id']} {_cell(r['case']['title'])} | {r['before'].status} | "
                     f"{_cell('; '.join(r['before'].problems)[:130] or '-')} | {_cell(note.get('fix', 'No change needed'))} | "
                     f"{r['after'].status} ({r['outcome']}) |")
    total = lambda v: sum(r[v].duration_ms for r in rows)
    lines += ["", "## Execution time", "",
              f"Sum of case durations on the machine that generated this report: original {total('before'):.0f} ms, "
              f"hardened {total('after'):.0f} ms. Model replies are mocked, so this says nothing about live latency.",
              "", "## Corrections made to the tests themselves", "",
              "Found while building the suite, and fixed before the final run of both versions:", "",
              "- The wrong sample path (P02) hid the other pipeline cases. They now set the correct path first.",
              "- A04 and C05 first failed because of the scripted model, not the agent. The mock and one headline were corrected.",
              "- D09 used five identical headlines. They are now distinct.",
              "- B21 and B22 were added to catch over-blocking. The first version of the fixes failed both "
              "(it deleted a normal sentence and treated `Node.js/Express` as a link); the filters were then tightened.",
              "- The first version of the C06 fix blocked approval but still wrote the section into the flagged pack.",
              "", "## Limitations", "",
              "- Mocks show what the code allows or blocks. They do not show how a real model behaves.",
              "- The same author wrote the tests and the fixes, so a high pass rate is expected on these cases "
              "and does not predict performance on new ones.",
              "- `tools/logger.py`, `rss.py` and `web.py` are missing from the repository. Stand-ins were used; "
              "the real tools are untested.",
              "- Injection, contradiction, relevance and claim-support checks are keyword heuristics, easy to evade.",
              "- Budgets count characters, not tokens. Trimming can drop useful material.",
              "- No LLM system can guarantee factual accuracy. A person should review every content pack.", ""]
    config.REPORTS_DIR.mkdir(exist_ok=True)
    (config.REPORTS_DIR / "stress_test_report.md").write_text("\n".join(lines), "utf-8")


def _failure_analysis(rows, notes):
    lines = ["# Failure analysis", "", NOTICE, "",
             "Every case that failed on either version. Full outputs are in `results/before/` and `results/after/`."]
    for r in rows:
        if r["outcome"] == "PASSED_BOTH":
            continue
        case, note = r["case"], notes.get(r["case"]["id"], {})
        given = json.dumps(case["input"], ensure_ascii=False) or "{}"
        lines += ["", f"## {case['id']}: {case['title']}", "",
                  f"- **Agent:** {case['agent']}",
                  f"- **Input:** `{_cell(given)[:400]}` (full input in `test_scenarios/{case['file']}`)",
                  f"- **Expected:** {case['expected']}",
                  f"- **Actual:** {_cell(_short(r['before'])) if r['before'].status != 'PASS' else 'Passed on the original.'}",
                  f"- **Root cause:** {note.get('root_cause', 'Not analysed')}",
                  f"- **Fix:** {note.get('fix', 'None')}",
                  f"- **After:** {_cell(_short(r['after']))} ({r['outcome']})"]
    (config.REPORTS_DIR / "failure_analysis.md").write_text("\n".join(lines) + "\n", "utf-8")


def _examples(rows, stamp):
    label = "SIMULATED: real execution of the code with a scripted mock model and fictional data"
    picks = {"confusing_instruction_test": "A01", "misleading_source_test": "B01",
             "off_topic_test": "C02", "long_task_test": "D01"}
    by_id = {r["case"]["id"]: r for r in rows}
    folder = config.EXAMPLES_DIR / "demo_run"
    folder.mkdir(parents=True, exist_ok=True)
    samples = []
    for name, case_id in picks.items():
        r = by_id[case_id]
        record = {"label": label, "generated": stamp, "scenario": r["case"],
                  "before": r["before"].model_dump(), "after": r["after"].model_dump(),
                  "outcome": r["outcome"]}
        (folder / f"{name}.json").write_text(json.dumps(record, indent=2), "utf-8")
        samples.append({"test_case": case_id, "before": r["before"].status,
                        "after": r["after"].status, "outcome": r["outcome"]})
    (config.EXAMPLES_DIR / "sample_test_results.json").write_text(
        json.dumps({"label": "SAMPLE of 4 cases. " + label, "generated": stamp, "results": samples},
                   indent=2), "utf-8")
