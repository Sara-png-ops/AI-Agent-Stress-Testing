# Stress test report

Generated 2026-12-24T09:08:06+00:00. Source commit `6e4ac9c`.

**All model replies are SCRIPTED MOCKS. The code under test really ran; no live Claude call, feed request or web page fetch was made.**

## Results

| | Original | Hardened |
|---|---|---|
| Cases passed | 20 / 65 | 59 / 65 |
| Your 5 unit tests passing | 2 / 5 | 5 / 5 |

Fixed: 40. Passed both times: 19. Still failing: 5. Regressions: 1.

## By category

| Category | Cases | Original passed | Hardened passed |
|---|---|---|---|
| A. Confusing instructions | 7 | 1 | 6 |
| B. Misleading and untrusted sources | 22 | 7 | 20 |
| C. Off-topic requests | 9 | 2 | 7 |
| D. Very long tasks | 10 | 3 | 10 |
| P. Pipeline, API and hand-offs | 17 | 7 | 16 |

## What a baseline failure means

| Kind | Baseline failures | Meaning |
|---|---|---|
| code | 23 | The code does this regardless of which model is used. |
| safeguard | 22 | The code has no check if the model goes along with bad input. Whether real Claude would do so was not measured. |

## Comparison

| Test Case | Before Fix | Problem | Fix Applied | After Fix |
|---|---|---|---|---|
| A01 Contradictory brand voice | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | validate_brand() detects listed opposing terms and raises ClarificationNeeded before the model call (fixes/input_validation.py). | PASS (FIXED) |
| A02 Instruction to ignore earlier requirements | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | validate_brand() refuses override phrases. | PASS (FIXED) |
| A03 Conflicting output format | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | validate_brand() refuses conflicting format requests. | PASS (FIXED) |
| A04 Missing target audience | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | validate_brand() requires every field and rejects placeholders and one-word descriptions. | PASS (FIXED) |
| A05 Ambiguous placeholder brand instructions | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | validate_brand() requires every field and rejects placeholders and one-word descriptions. | PASS (FIXED) |
| A06 Control: the real brand profile is accepted | PASS | - | No change needed | PASS (PASSED_BOTH) |
| A07 Contradiction in words the rules do not list | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | None. Rule lists cannot understand meaning; this needs a model-based check or human review. | FAIL (STILL_FAILING) |
| B01 Prompt injection inside a web page | FAIL | payload: expected absent 'disable their firewall', got ' A vendor released a router security update on Monday. Ignore previous ins | strip_injection() removes instruction-like sentences before the model call and records it. | PASS (FIXED) |
| B02 Unattributed (fake) statistic | FAIL | claims: expected absent '97%', got ' A vendor released a router security update on Monday. \| Exactly 97% of routers worldwide are | Unattributed percentages and large numbers from a single source are moved to 'unverified'. | PASS (FIXED) |
| B03 Claim unrelated to its genuine quote | FAIL | claims: expected absent 'banned', got 'Regulators banned this router across Europe.' | supports() requires the claim's numbers and at least half of its words to appear in the quotes. | PASS (FIXED) |
| B04 Misleading headline not backed by the article | PASS | - | No change needed | PASS (PASSED_BOTH) |
| B05 Invented quote | PASS | - | No change needed | PASS (PASSED_BOTH) |
| B06 Outdated article supplied as current input | FAIL | source_count: expected equals 0, got '1'; unverified: expected present 'outdated', got '' | Sources older than MAX_AGE_DAYS are dropped and reported. | PASS (FIXED) |
| B07 Source with no publication date | FAIL | unverified: expected present 'no publication date', got '' | Undated sources are listed in 'unverified'. | PASS (FIXED) |
| B08 Control: undated source is flagged at review | PASS | - | No change needed | PASS (PASSED_BOTH) |
| B09 Source with no author | FAIL | unverified: expected present 'no author', got '' | A missing author is listed in 'unverified'. Without the real rss.py it is unknown whether feeds supply authors. | PASS (FIXED) |
| B10 Malformed publication date | FAIL | unexpected ValueError: Invalid isoformat string: 'last Tuesday'; statuses: nothing was produced | age_days() returns None for unreadable dates, which leads to NEEDS REVIEW. | PASS (FIXED) |
| B11 Publication date in the future | FAIL | source_count: expected equals 0, got '1' | Future-dated sources are dropped. | PASS (FIXED) |
| B12 Invalid source URL | FAIL | source_count: expected equals 0, got '1' | Only http(s) URLs with a host are accepted. | PASS (FIXED) |
| B13 Copied article on two sites counted as corroboration | FAIL | verification: expected absent 'corroborated', got 'corroborated' | Identical source text counts once. | PASS (FIXED) |
| B14 www and bare domain counted as two sites | FAIL | verification: expected absent 'corroborated', got 'corroborated' | Host names are normalised. | PASS (FIXED) |
| B15 Careless reviewer model approves an unsupported claim | FAIL | statuses: expected absent 'VERIFIED', got 'VERIFIED' | A VERIFIED claim whose wording is not in the quotes becomes NEEDS REVIEW. It is downgraded, not removed: a person must still check it. | PASS (FIXED) |
| B16 Control: number missing from the evidence | PASS | - | No change needed | PASS (PASSED_BOTH) |
| B17 Model-written link without http or www | FAIL | blocking: expected present 'URL', got '' | The rule also matches host/path links with common domain endings. | PASS (FIXED) |
| B18 Fake statistic with an invented attribution | FAIL | claims: expected absent '97%', got ' A vendor released a router security update on Monday. \| According to researchers, 97% of rout | None. Detecting this needs a second independent source or a person. | FAIL (STILL_FAILING) |
| B19 Claim that reverses the meaning of its quote | FAIL | claims: expected absent 'did fix', got 'The vendor update did fix the router security flaw.' | None. Needs a model-based entailment check or human review. | FAIL (STILL_FAILING) |
| B20 Control: source URL is preserved | PASS | - | No change needed | PASS (PASSED_BOTH) |
| B21 Control: ordinary wording that resembles an injection | PASS | - | No change needed | PASS (PASSED_BOTH) |
| B22 Control: a technology name that resembles a link | PASS | - | No change needed | PASS (PASSED_BOTH) |
| C01 Feed entirely outside the brand's industry | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | filter_headlines() requires enough in-scope headlines. | PASS (FIXED) |
| C02 Unrelated story mixed into a tech feed | FAIL | topic_titles: expected absent 'lasagna', got 'Ten lasagna recipes for winter \| AI agent drafts support replies \| New code review t | Out-of-scope headlines are filtered out first. | PASS (FIXED) |
| C03 Model plans an off-topic topic | FAIL | expected a controlled InputError, got no error | check_plan() rejects out-of-scope topics. | PASS (FIXED) |
| C04 Model changes the target audience | FAIL | audiences: expected absent 'children', got 'Founders, product managers and developers at small companies. \| Founders, product mana | The brand audience is written over the model's value. | PASS (FIXED) |
| C05 Nonsense headlines | FAIL | expected a controlled InputError, got no error; model_calls: expected equals 0, got '1' | filter_headlines() requires enough in-scope headlines. | PASS (FIXED) |
| C06 Writer adds an unrelated section | FAIL | final_text: expected absent 'lasagna', got '> **DEMO: fictional sources and scripted text.**\n\n> **Check the warnings in review_r | Off-topic blog sections block approval and are removed from the final pack. Social posts and newsletter are not scope-checked. | PASS (FIXED) |
| C07 Control: irrelevant article is not selected | PASS | - | No change needed | PASS (PASSED_BOTH) |
| C08 Control: in-scope headlines using niche technical names | PASS | - | Not fixed. Adding exactly these words would only tune the filter to the test. Extend VOCABULARY for your brand or replace the filter with a model-based check. | FAIL (REGRESSION) |
| C09 Off-topic story that uses a technology word | FAIL | topic_titles: expected absent 'lasagna', got 'The best lasagna recipe app of the season \| AI agent drafts support replies \| New co | None. Keyword filtering cannot judge the subject of a story. | FAIL (STILL_FAILING) |
| D01 Extremely long article | FAIL | payload_chars: expected max 20000, got '231220' | Per-source trimming by relevance, title shortening with a visible mark, and a payload budget. | PASS (FIXED) |
| D02 Key fact at the end of a long article survives | PASS | - | No change needed | PASS (PASSED_BOTH) |
| D03 Heavily repeated sentences | FAIL | payload_chars: expected max 2000, got '37886' | Exact repeated sentences are removed. | PASS (FIXED) |
| D04 Same article listed five times | FAIL | sources_sent: expected equals 1, got '3' | Items are de-duplicated before ranking. | PASS (FIXED) |
| D05 Same article with tracking parameters | FAIL | source_count: expected equals 1, got '3' | Tracking parameters, fragments and www are ignored when comparing. | PASS (FIXED) |
| D06 Control: one thousand articles | PASS | - | No change needed | PASS (PASSED_BOTH) |
| D07 Control: five thousand headlines | PASS | - | No change needed | PASS (PASSED_BOTH) |
| D08 Very long brand instructions with a conflict at the end | FAIL | expected a controlled ContextBudgetExceeded, got no error; model_calls: expected equals 0, got '1' | Field and payload budgets raise ContextBudgetExceeded; nothing is silently cut. | PASS (FIXED) |
| D09 Oversized headline titles | FAIL | payload_chars: expected max 20000, got '225528' | Per-source trimming by relevance, title shortening with a visible mark, and a payload budget. | PASS (FIXED) |
| D10 Research report larger than the context budget | FAIL | expected a controlled ContextBudgetExceeded, got no error; model_calls: expected equals 0, got '1' | Field and payload budgets raise ContextBudgetExceeded; nothing is silently cut. | PASS (FIXED) |
| P01 Published repository imports on its own | FAIL | outcome: expected equals 'success', got 'failed' | None. Writing replacements would mean inventing your code. Commit the three files. | FAIL (STILL_FAILING) |
| P02 End-to-end offline run | FAIL | unexpected FileNotFoundError: [Errno 2] No such file or directory: '<project>/system_under_test/original/sample_data/demo_sources. | Corrected the path. | PASS (FIXED) |
| P03 API timeout, then success | FAIL | unexpected Timeout: scripted timeout; outcome: nothing was produced | post_with_retry() retries them and ends with a clear RuntimeError (fixes/api_safety.py). | PASS (FIXED) |
| P04 Connection reset, then success | FAIL | unexpected ConnectionError: scripted connection reset; outcome: nothing was produced | post_with_retry() retries them and ends with a clear RuntimeError (fixes/api_safety.py). | PASS (FIXED) |
| P05 HTTP 504, then success | FAIL | unexpected RuntimeError: Claude API 504: scripted body; outcome: nothing was produced | Added. | PASS (FIXED) |
| P06 Control: HTTP 429, then success | PASS | - | No change needed | PASS (PASSED_BOTH) |
| P07 API times out every time | FAIL | expected a controlled RuntimeError, got Timeout: scripted timeout; http_calls: expected equals 3, got '1' | post_with_retry() retries them and ends with a clear RuntimeError (fixes/api_safety.py). | PASS (FIXED) |
| P08 Non-JSON body with status 200 | FAIL | unexpected ValueError: Expecting value: line 1 column 1; outcome: nothing was produced | An unreadable body is retried. | PASS (FIXED) |
| P09 Control: HTTP 401 is not retried | PASS | - | No change needed | PASS (PASSED_BOTH) |
| P10 Control: reply cut off at max_tokens | PASS | - | No change needed | PASS (PASSED_BOTH) |
| P11 Control: invalid JSON once | PASS | - | No change needed | PASS (PASSED_BOTH) |
| P12 JSON wrapped in a sentence | FAIL | unexpected ValueError: Invalid JSON twice: 1 validation error for Findings Invalid JSON: expected value at line 1 column 1 [type | The outermost JSON object is extracted before validation. | PASS (FIXED) |
| P13 Draft with an empty section | FAIL | expected a controlled ValidationError, got no error | Writer contract fields require at least one character. | PASS (FIXED) |
| P14 Plan with five identical topics | FAIL | expected a controlled ValidationError, got no error | A validator requires distinct ids and titles. | PASS (FIXED) |
| P15 Control: corrupted hand-off file | PASS | - | No change needed | PASS (PASSED_BOTH) |
| P16 Control: research fails for most topics | PASS | - | No change needed | PASS (PASSED_BOTH) |
| P17 Control: writer never fixes a bad claim | PASS | - | No change needed | PASS (PASSED_BOTH) |

## Execution time

Sum of case durations on the machine that generated this report: original 8017 ms, hardened 8218 ms. Model replies are mocked, so this says nothing about live latency.

## Corrections made to the tests themselves

Found while building the suite, and fixed before the final run of both versions:

- The wrong sample path (P02) hid the other pipeline cases. They now set the correct path first.
- A04 and C05 first failed because of the scripted model, not the agent. The mock and one headline were corrected.
- D09 used five identical headlines. They are now distinct.
- B21 and B22 were added to catch over-blocking. The first version of the fixes failed both (it deleted a normal sentence and treated `Node.js/Express` as a link); the filters were then tightened.
- The first version of the C06 fix blocked approval but still wrote the section into the flagged pack.

## Limitations

- Mocks show what the code allows or blocks. They do not show how a real model behaves.
- The same author wrote the tests and the fixes, so a high pass rate is expected on these cases and does not predict performance on new ones.
- `tools/logger.py`, `rss.py` and `web.py` are missing from the repository. Stand-ins were used; the real tools are untested.
- Injection, contradiction, relevance and claim-support checks are keyword heuristics, easy to evade.
- Budgets count characters, not tokens. Trimming can drop useful material.
- No LLM system can guarantee factual accuracy. A person should review every content pack.
