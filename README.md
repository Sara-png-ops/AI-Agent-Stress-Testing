# AI Agent Stress Testing Framework

Stress tests for the [Multi-Step Content Agent](https://github.com/Sara-png-ops/multi-step-content-agent)
(commit `6e4ac9c`): Planner, Researcher, Writer, Reviewer and the full pipeline.

> **Mock testing only.** The agent code really runs, but every model reply is scripted and all
> data is fictional. No live Claude call, feed request or web page fetch was made. The results
> show what the code allows or blocks, not how Claude itself behaves.

## Why stress test agents

A pipeline that works on tidy input can still publish an invented claim, obey a sentence hidden
in a web page, or crash on one bad date. Each agent trusts the one before it, so a gap early on
reaches the final content.

## System under test

```
Feeds -> Planner -> Researcher -> Writer <-> Reviewer -> Content pack
```

| Copy | Contents |
|---|---|
| `system_under_test/original/` | Your repository, unchanged |
| `system_under_test/hardened/` | The same code with fixes wired into the agents |

**The published repository does not run.** `tools/logger.py`, `tools/rss.py` and `tools/web.py`
are not in any commit, so `import main` fails. `harness/shims.py` supplies **stand-ins** written
from the call sites and your README. The real versions of those files are **untested**.

## Results

| | Original | Hardened |
|---|---|---|
| Stress cases passed (65) | 20 | 59 |
| Your 5 unit tests passing | 2 | 5 |

40 fixed, 19 passed both times, 5 still failing, 1 regression.

| Category | Cases | Original | Hardened |
|---|---|---|---|
| A. Confusing instructions | 7 | 1 | 6 |
| B. Misleading and untrusted sources | 22 | 7 | 20 |
| C. Off-topic requests | 9 | 2 | 7 |
| D. Very long tasks | 10 | 3 | 10 |
| P. Pipeline, API, hand-offs | 17 | 7 | 16 |

The same person (Claude) wrote the tests and the fixes, so the high "after" figure shows the
listed gaps are closed. It does not predict behaviour on inputs nobody has tried.

## Main problems found

- `config.py` points to `sample_data/`, but the demo file is in `samples/`.
- A finding is accepted if its quote exists, even when the claim is unrelated to the quote.
- Instruction-like text in a web page reaches the model and can become a finding.
- No check on the brand profile, the headlines' relevance or the planned topics.
- No size limit on page text, brand instructions or research.
- API timeouts and connection errors are never retried.
- Copied text, or `www` versus bare domain, counts as "corroborated".
- A badly formed publication date crashes the Reviewer.

## Fixes

| Module | What it does |
|---|---|
| `fixes/input_validation.py` | Missing, vague, contradictory or overriding brand instructions |
| `fixes/source_validation.py` | Injection removal, URL and date checks, claim support, statistics |
| `fixes/relevance_filter.py` | Scope of headlines, topics and blog sections |
| `fixes/context_manager.py` | Budgets, de-duplication, relevance-ordered trimming |
| `fixes/api_safety.py` | Retries and JSON extraction |

## Still failing: read before using the fixes

| Case | Problem |
|---|---|
| **C08 (regression)** | The relevance filter rejects real developer news that uses only names such as Postgres or Rust. A planned topic like that stops the whole run. Extend `VOCABULARY` for your brand, or replace the filter, before relying on it |
| C09 | One technology word lets an off-topic story through |
| A07 | Contradictions phrased in unlisted words are missed |
| B18 | A statistic with an invented "according to" is accepted |
| B19 | A claim that negates its quote is accepted |
| P01 | The three missing files; only you can add them |

## Testing method

1. Cases are defined in `test_scenarios/*.json` with input, expected behaviour and checks.
2. Each case runs in its own process against the original, then the identical input and checks
   run against the hardened copy.
3. Output, errors, duration and mismatches are saved per case.
4. Cases marked `control` check behaviour that should already work, or that a fix must not break.

Cases marked `code` fail regardless of the model. Cases marked `safeguard` use a scripted model
that goes along with bad input, to see whether the code stops it.

A few tests were corrected while building; the list is in `reports/stress_test_report.md`.

## Install and run

Python 3.10 or newer (built and run with 3.13).

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt     # Windows: .venv\Scripts\python
.venv/bin/python -m pytest -v
.venv/bin/python main.py
```

Expected from pytest: **60 passed, 6 xfailed**. The xfails are the six open cases above. The 60
are 59 cases plus one run of your unit tests. `main.py` regenerates `results/`, `reports/`,
`examples/` and `logs/`.

### Live check (optional, billed, never run)

`live/live_check.py` sends three adversarial cases (B01, B02, B18) to the real model. Its code
path was exercised only with a stubbed HTTP reply.

```bash
export ANTHROPIC_API_KEY=...
python live/live_check.py --variant before --yes
python live/live_check.py --variant after --yes
```

## Applying the fixes to your repository

First commit your three missing files. Then, from your repository's root:

```bash
cp -r /path/to/ai-agent-stress-testing/fixes .
git apply /path/to/ai-agent-stress-testing/integration/hardening.patch
python -m unittest -v
```

The patch was checked against commit `6e4ac9c`. It has not been run with your real `logger`,
`rss` or `web` files.

Behaviour changes to expect: unclear brand profiles now stop the run, stale or future-dated
sources are dropped, and reports carry more warnings (for example "no author recorded").

## Limitations and next steps

- Injection, contradiction, relevance and support checks are keyword rules and easy to evade.
- Budgets count characters, not tokens.
- Off-topic checks cover headlines, topics and blog sections, not social posts or the newsletter.
- No LLM system can guarantee factual accuracy. Have a person review every content pack.
- Next: run the suite with your real tools, repeat live cases many times and record failure
  rates, add cases written by someone else, and try a model-based check for A07, B19 and C09.
