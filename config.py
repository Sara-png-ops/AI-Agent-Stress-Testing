"""Framework settings. (The system under test keeps its own config.py.)"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
VARIANTS = {
    "before": ROOT / "system_under_test" / "original",
    "after": ROOT / "system_under_test" / "hardened",
}
SOURCE_REPO = "https://github.com/Sara-png-ops/multi-step-content-agent"
SOURCE_COMMIT = "6e4ac9c24c4f74cc3897f97ba9ba8f68082d01f7"
SCENARIO_DIR = ROOT / "test_scenarios"
RESULTS_DIR = ROOT / "results"
REPORTS_DIR = ROOT / "reports"
EXAMPLES_DIR = ROOT / "examples"
LOG_FILE = ROOT / "logs" / "stress_test_logs.jsonl"
CASE_TIMEOUT = 60  # seconds per test case
