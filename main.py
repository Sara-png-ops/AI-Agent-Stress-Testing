"""Run every stress test on the original and hardened agents and write the reports."""

import sys

from harness import report, runner


def main():
    rows, suites = runner.run_all()
    summary = report.write_all(rows, suites)
    print(f"\nOriginal passed {summary['before_pass']}/{summary['cases']}, "
          f"hardened passed {summary['after_pass']}/{summary['cases']}. {summary}")
    print("Reports: reports/  Evidence: results/  Log: logs/stress_test_logs.jsonl")
    print("Model replies were scripted mocks. No live API call was made.")
    return 1 if any(r[v].status == "ERROR" for r in rows for v in ("before", "after")) else 0


if __name__ == "__main__":
    sys.exit(main())
