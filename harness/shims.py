"""STAND-INS for three files missing from the published repository:
tools/logger.py, tools/rss.py and tools/web.py.

They are written from the call sites and the README, not from the original code.
Nothing about the behaviour of the real files is tested by this project.
If the real files exist in a variant, they are used instead.
"""

import importlib.util
import json
import sys
import types
from datetime import datetime, timezone
from pathlib import Path


def _logger():
    import config

    def run_tool(agent, tool, tool_input, action, summarize=str):
        record = {"timestamp": datetime.now(timezone.utc).isoformat(), "agent": agent,
                  "tool": tool, "input": tool_input, "status": "success",
                  "output_summary": None, "error": None}
        try:
            result = action()
            record["output_summary"] = summarize(result)
            return result
        except Exception as error:
            record["status"], record["error"] = "error", f"{type(error).__name__}: {error}"
            raise
        finally:
            path = Path(config.LOG_FILE)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")

    return {"run_tool": run_tool}


def _offline(*_args, **_kwargs):
    raise RuntimeError("Network tools are stand-ins: supply mock data in the test.")


def install(sut_dir):
    """Register a stand-in for each missing module. Returns the names replaced."""
    import tools

    replaced = []
    for name, build in (("logger", _logger), ("rss", lambda: {"fetch_all": _offline}),
                        ("web", lambda: {"page_fetch": _offline})):
        full = f"tools.{name}"
        if importlib.util.find_spec(full) is not None:
            continue
        module = types.ModuleType(full)
        module.__dict__.update(build())
        sys.modules[full] = module
        setattr(tools, name, module)
        replaced.append(full)
    return replaced
