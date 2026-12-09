# -*- coding: utf-8 -*-
"""TDD syntax and contract tests for daily_news_and_tables.yml and seo_audit_and_feedback.yml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
NEWS_WF = ROOT / ".github" / "workflows" / "daily_news_and_tables.yml"
SEO_WF = ROOT / ".github" / "workflows" / "seo_audit_and_feedback.yml"


def _load(path: Path) -> dict[str, Any]:
    assert path.exists(), f"Missing workflow file: {path}"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _assert_no_secrets_in_if(steps: list[dict[str, Any]]) -> None:
    for step in steps:
        cond = str(step.get("if", ""))
        assert "secrets." not in cond, f"Step '{step.get('name')}' must not reference secrets in if: {cond}"


def test_daily_news_and_tables_workflow_contract() -> None:
    wf = _load(NEWS_WF)
    triggers = wf.get("on") or wf.get(True)
    assert isinstance(triggers, dict)
    assert "schedule" in triggers
    assert "workflow_dispatch" in triggers
    assert wf.get("permissions", {}).get("contents") == "write"
    assert "concurrency" in wf

    job = wf["jobs"]["news-and-tables"]
    steps = job["steps"]
    _assert_no_secrets_in_if(steps)
    runs = "\n".join(str(s.get("run", "")) for s in steps)
    assert "scripts/auto_matchday_hub.py --soft-fail" in runs
    assert "scripts/auto_news_publisher.py --soft-fail" in runs
    assert "scripts/auto_standings_publisher.py --soft-fail" in runs
    assert "indexnow_ping.py" not in runs  # pages.dev stays noindex
    assert "git pull --rebase -X theirs" in runs


def test_seo_audit_and_feedback_workflow_contract() -> None:
    wf = _load(SEO_WF)
    triggers = wf.get("on") or wf.get(True)
    assert isinstance(triggers, dict)
    assert "schedule" in triggers
    assert "workflow_dispatch" in triggers
    assert wf.get("permissions", {}).get("contents") == "write"
    assert "concurrency" in wf

    job = wf["jobs"]["seo-audit-feedback"]
    steps = job["steps"]
    _assert_no_secrets_in_if(steps)
    runs = "\n".join(str(s.get("run", "")) for s in steps)
    assert "linkinator" in runs.lower()
    assert "modaraj360.blogspot.com" in runs
    assert "kora-stream-cinema.pages.dev" in runs
    assert "scripts/run_librecrawl_audit.py --soft-fail" in runs
    assert "scripts/seo_feedback_collector.py --soft-fail" in runs
    assert "scripts/fetch_facebook_insights.py --include-page-posts --soft-fail" in runs
    assert "git pull --rebase -X theirs" in runs
