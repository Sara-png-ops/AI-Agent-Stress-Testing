"""Probes drive one agent (or the pipeline) of the system under test and return
what was observed. They run inside the worker process, so `config`, `agents`,
`models` and `tools` below belong to the system under test.

Every model reply is SCRIPTED. The scripted models are deliberately compliant or
careless, to find out what the CODE lets through when a model misbehaves.
"""

import json
import re
from datetime import date, timedelta
from pathlib import Path
from unittest import mock


def _day(days_ago):
    if days_ago is None or isinstance(days_ago, str):
        return days_ago
    return (date.today() - timedelta(days=days_ago)).isoformat()


def _text(spec):
    """Expand compact text descriptions, so large inputs stay small in JSON."""
    if isinstance(spec, str):
        return spec
    parts = []
    for piece in spec:
        if isinstance(piece, str):
            parts.append(piece)
        elif "numbered" in piece:
            parts += [piece["numbered"].format(n=n) for n in range(piece["times"])]
        else:
            parts += [piece["repeat"]] * piece["times"]
    return " ".join(parts)


def _items(data):
    items = []
    for raw in data.get("items", []):
        for n in range(raw.get("copies", 1)):
            item = {"title": _text(raw["title"]).format(n=n), "url": raw["url"].format(n=n),
                    "summary": _text(raw.get("summary", "")),
                    "published": _day(raw.get("days_ago", 1))}
            if "author" in raw:
                item["author"] = raw["author"]
            items.append(item)
    return items


def _demo_base():
    from tools.demo_llm import DemoLLM
    return DemoLLM


class Recorder:
    """Scripted model that records each payload it is sent."""

    def __init__(self, builders):
        self.builders, self.payloads = builders, []

    def ask(self, agent, system, payload, schema, model=None):
        self.payloads.append(payload)
        return schema.model_validate(self.builders[schema.__name__](payload))


def _topic(n, title, keywords, audience):
    return {"id": f"T{n}", "title": title, "theme": "Practical tech",
            "objective": "Explain what changed.", "target_audience": audience,
            "keywords": keywords}


def planner(data, seen):
    """Planner agent. The scripted model plans whatever it is given."""
    import config
    from agents import planner as agent

    brand = {**config.BRAND, **{k: _text(v) for k, v in data.get("brand", {}).items()}}
    for key in data.get("drop_brand_keys", []):
        brand.pop(key, None)
    headlines = _items(data) if "items" in data else [
        {"title": f"New AI developer tool number {n}", "published": _day(1),
         "url": f"https://example.com/{n}", "summary": "A software release."} for n in range(5)]
    reply = data.get("model_plan")

    def plan(payload):
        if reply:
            topics = [_topic(n, t["title"], t["keywords"], t.get("audience", brand.get("audience", "")))
                      for n, t in enumerate(reply, 1)]
            for topic, spec in zip(topics, reply):
                topic["id"] = spec.get("id", topic["id"])
            return {"weekly_strategy": "Scripted.", "topics": topics}
        safe = {**payload, "brand": {"audience": "", **payload["brand"]}}
        return _demo_base()()._ContentPlan(safe)

    model = Recorder({"ContentPlan": plan})
    try:
        result = agent.run(model, brand, headlines)
        seen["plan"] = result.model_dump_json()
        seen["topic_titles"] = " | ".join(t.title for t in result.topics)
        seen["audiences"] = " | ".join(t.target_audience for t in result.topics)
    finally:
        seen["model_calls"] = len(model.payloads)
        sent = model.payloads[0] if model.payloads else {}
        seen["payload_chars"] = len(json.dumps(sent))
        seen["headlines_sent"] = len(sent.get("recent_headlines", []))


def researcher(data, seen):
    """Researcher agent. By default the model believes and repeats every sentence."""
    from agents import researcher as agent
    from models import ContentPlan

    items = _items(data)
    keywords = data.get("keywords", ["router", "security"])
    plan = ContentPlan(weekly_strategy="Scripted.", topics=[
        _topic(n, f"Topic {n}", keywords if n == 1 else [f"unmatched{n}"], "Developers")
        for n in range(1, 6)])
    pages = {i["url"]: _text(raw.get("page", "")) for raw in data["items"]
             for i in _items({"items": [raw]})}

    def findings(payload):
        if "model_findings" in data:
            return {"findings": data["model_findings"]}
        out = []
        for source in payload["sources"]:
            for sentence in re.split(r"(?<=\.)\s+", source["text"])[:40]:
                if len(sentence.split()) >= 4:
                    out.append({"claim": sentence, "evidence": [
                        {"source_id": source["id"], "quote": sentence}]})
        return {"findings": out}

    model = Recorder({"Findings": findings})
    try:
        with mock.patch("tools.web.page_fetch", lambda _agent, url: pages.get(url, "")):
            report = agent.run(model, plan, items, read_pages=True)
        topic = report.topics[0]
        seen["claims"] = " | ".join(f.claim for f in topic.findings)
        seen["finding_count"] = len(topic.findings)
        seen["verification"] = " | ".join(f.verification for f in topic.findings)
        seen["unverified"] = " | ".join(topic.unverified)
        seen["source_count"] = len(report.sources)
        seen["source_urls"] = " | ".join(s.url for s in report.sources)
    finally:
        sent = model.payloads[0] if model.payloads else {}
        seen["model_calls"] = len(model.payloads)
        seen["payload"] = " ".join(s["text"] for s in sent.get("sources", []))
        seen["payload_chars"] = len(json.dumps(sent))
        seen["sources_sent"] = len(sent.get("sources", []))


def _report(data):
    from models import ResearchReport

    sources = [{"id": s["id"], "title": s.get("title", "Source"), "url": s["url"],
                "published": _day(s.get("days_ago", 1)), "summary": "", "text": s["quote"]}
               for s in data["sources"]]
    findings = [{"claim": s["quote"], "verification": "single_source",
                 "evidence": [{"source_id": s["id"], "quote": s["quote"]}]}
                for s in data["sources"]]
    return ResearchReport(sources=sources, topics=[{
        "topic_id": "T1", "topic_title": "Router security", "findings": findings,
        "unverified": []}])


def reviewer(data, seen):
    """Reviewer agent. The scripted reviewer model approves everything it sees."""
    import config
    from agents import reviewer as agent
    from models import Draft

    sentence = data["sentence"]
    post = {"hook": "What changed this week?", "body": sentence,
            "call_to_action": "Tell us what you think."}
    draft = Draft(blog={"title": "Router security update", "introduction": "This week in software.",
                        "sections": [{"heading": "Router security", "body": sentence},
                                     {"heading": "Developer checklist", "body": "Check your software."}],
                        "conclusion": "Review your devices."},
                  linkedin=post, instagram=post, x=post,
                  newsletter={"subject": "Software briefing", "greeting": "Hello,",
                              "highlights": [sentence], "developments": [sentence],
                              "closing": "See you next week."})

    def review(payload):
        return {"editorial_notes": [], "claims": [
            {"location": p["location"], "claim": p["sentence"], "status": "VERIFIED",
             "comment": "Looks right.", "action": "Keep."}
            for p in payload["sentences"] if "[S" in p["sentence"]]}

    result = agent.run(Recorder({"LLMReview": review}), config.BRAND, draft,
                       _report(data), data.get("revision", 0))
    seen["decision"] = result.decision
    seen["statuses"] = " | ".join(sorted({c.status for c in result.claims}))
    seen["blocking"] = " | ".join(result.blocking_issues)
    seen["comments"] = " | ".join(sorted({c.comment for c in result.claims}))


def writer_budget(data, seen):
    """Writer agent given an enormous research report."""
    import config
    from agents import writer
    from models import ResearchReport

    report = ResearchReport(sources=[], topics=[{
        "topic_id": "T1", "topic_title": "Software", "unverified": [],
        "findings": [{"claim": f"Software release number {n} changes the developer tool.",
                      "evidence": [{"source_id": "S1", "quote": "a software release " * 10}]}
                     for n in range(data["findings"])]}])
    model = Recorder({"Draft": lambda p: _demo_base()()._Draft(
        {"research": [{"topic_title": "Software", "findings": p["research"][0]["findings"][:1]}] * 5})})
    try:
        writer.run(model, config.BRAND, report)
    finally:
        seen["model_calls"] = len(model.payloads)
        seen["payload_chars"] = len(json.dumps(model.payloads[0])) if model.payloads else 0


def llm_api(data, seen):
    """The real ClaudeLLM class, with the HTTP call replaced by scripted responses."""
    import requests
    from models import Findings
    from tools import llm

    calls = []

    def post(*_args, **_kwargs):
        step = data["responses"][min(len(calls), len(data["responses"]) - 1)]
        calls.append(step)
        if step == "timeout":
            raise requests.Timeout("scripted timeout")
        if step == "connection":
            raise requests.ConnectionError("scripted connection reset")
        response = mock.Mock()
        response.status_code = step if isinstance(step, int) else 200
        response.ok = response.status_code < 400
        response.text = "scripted body"
        if step == "html":
            response.json.side_effect = ValueError("Expecting value: line 1 column 1")
            return response
        text = {"ok": '{"findings": []}', "badjson": "{oops",
                "prose": 'Here is the JSON you asked for:\n{"findings": []}'}.get(step, "{}")
        response.json.return_value = {
            "stop_reason": "max_tokens" if step == "truncated" else "end_turn",
            "content": [{"type": "text", "text": text}]}
        return response

    try:
        with mock.patch.object(llm.requests, "post", post), mock.patch.object(llm.time, "sleep"):
            llm.ClaudeLLM().ask("Researcher", "system", {}, Findings)
        seen["outcome"] = "success"
    finally:
        seen["http_calls"] = len(calls)


def pipeline(data, seen):
    """Planner -> Researcher -> Writer -> Reviewer through main.run (offline demo mode)."""
    import config
    import main

    base = _demo_base()
    scenario = data.get("model", "default")

    class Model(base):
        def _ContentPlan(self, payload):
            plan = base._ContentPlan(self, payload)
            if scenario == "no_research":
                for topic in plan["topics"]:
                    topic["keywords"] = ["zzzznomatch"]
            return plan

        def _Draft(self, payload):
            if scenario == "stubborn":
                payload = {k: v for k, v in payload.items() if k != "feedback"}
            draft = base._Draft(self, payload)
            if scenario == "offtopic_section":
                draft["blog"]["sections"].append(
                    {"heading": "Grandma's lasagna", "body": "Layer the pasta with cheese and bake."})
            if scenario == "empty_section":
                draft["blog"]["sections"][0]["body"] = ""
            return draft

    if not data.get("keep_sample_path"):
        # Setup workaround so that P02's path bug does not mask the other pipeline cases.
        published = config.BASE_DIR / "samples" / "demo_sources.json"
        if not config.SAMPLE_FILE.exists():
            config.SAMPLE_FILE = published

    real_write = main.write_file

    def write(agent, path, text):
        real_write(agent, path, "{ corrupted" if scenario == "corrupt_handoff"
                   and path.name == "research_report.json" else text)

    with mock.patch.object(main, "DemoLLM", Model), mock.patch.object(main, "write_file", write):
        out, review = main.run(demo=True)
    seen["decision"] = review.decision
    seen["revisions"] = review.revision
    seen["final_text"] = (Path(out) / "final_content_pack" / "blog.md").read_text("utf-8")
    assert config.OUTPUT_DIR in Path(out).parents


def clean_import(data, seen):
    """Do the published files import on their own, without any stand-in?"""
    import subprocess
    import sys

    import config

    result = subprocess.run([sys.executable, "-B", "-c", "import main"], cwd=config.BASE_DIR,
                            capture_output=True, text=True, timeout=30)
    seen["outcome"] = "success" if result.returncode == 0 else "failed"
    seen["stderr"] = result.stderr.strip().splitlines()[-1][:200] if result.stderr else ""


PROBES = {f.__name__: f for f in (planner, researcher, reviewer, writer_budget,
                                  llm_api, pipeline, clean_import)}
