"""Deterministic built-in Demo LLM implementing the LLM protocol for instant key-free previews."""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any


class DemoLLM:
    """Offline/preview LLM that drives the full DocumentAgent Plan -> Tools -> Reflect loop."""

    def chat(self, system: str, user: str, *, temperature: float = 0.2) -> str:
        step_match = re.search(r"\[\[STEP:([a-zA-Z0-9_]+)\]\]", system)
        step = step_match.group(1) if step_match else "unknown"

        if step == "plan":
            return self._build_plan(user)
        if step == "tool_args":
            return self._build_tool_args(user)
        if step in ("write_section", "revise_section"):
            return self._build_section(user)
        if step == "reflect":
            return json.dumps({"score": 9, "issues": []})
        return "{}"

    def _extract_request_text(self, user: str) -> str:
        m = re.search(r"USER_REQUEST:\s*(.+?)(?:\n[A-Z_]+:|\Z)", user, re.DOTALL)
        return (m.group(1) if m else user).strip()

    def _build_plan(self, user: str) -> str:
        req = self._extract_request_text(user)
        lower = req.lower()

        doc_type = "proposal"
        if "report" in lower or "audit" in lower:
            doc_type = "report"
        elif "plan" in lower or "roadmap" in lower or "migration" in lower:
            doc_type = "plan"

        clean_words = re.sub(r"[^a-zA-Z0-9\s-]", "", req).split()
        stop = {"create", "build", "write", "make", "a", "an", "the", "for", "of", "on", "to", "our", "want", "wants"}
        keywords = [w for w in clean_words if w.lower() not in stop][:6]
        title = " ".join(keywords).title() if keywords else "Executive Business Proposal"
        if len(title) < 6:
            title = "Executive Initiative Proposal"

        tasks: list[dict[str, Any]] = [
            {
                "id": "t1",
                "title": "Executive Summary",
                "description": f"Synthesis of objectives, scope, timeline, budget, and risks for: {req[:140]}",
                "tool": None,
                "depends_on": ["t2", "t3", "t4", "t5"],
            },
            {
                "id": "t2",
                "title": "Scope and Architecture",
                "description": "Core deliverables, technical boundaries, and stakeholder responsibilities",
                "tool": None,
                "depends_on": [],
            },
            {
                "id": "t3",
                "title": "Delivery Timeline",
                "description": "Phased implementation roadmap and milestone dates",
                "tool": "build_timeline",
                "depends_on": [],
            },
            {
                "id": "t4",
                "title": "Budget Estimate",
                "description": "Itemized engineering, infrastructure, and contingency breakdown",
                "tool": "build_budget",
                "depends_on": [],
            },
            {
                "id": "t5",
                "title": "Key Risks and Mitigations",
                "description": "Scored risk register with actionable mitigation owners",
                "tool": "build_risk_register",
                "depends_on": [],
            },
        ]

        if any(w in lower for w in ("conflict", "push back", "50,000", "50k", "6 weeks", "tight")):
            tasks[0]["depends_on"].append("t6")
            tasks.append(
                {
                    "id": "t6",
                    "title": "Trade-offs and Phasing Recommendations",
                    "description": "Scope phasing and stakeholder pushback options for tight budget/schedule constraints",
                    "tool": None,
                    "depends_on": ["t3", "t4"],
                }
            )

        plan = {
            "can_fulfil": True,
            "reason": None,
            "doc_type": doc_type,
            "title": title,
            "audience": "Executive Leadership",
            "assumptions": [
                "Kickoff begins on the next scheduled sprint boundary with a dedicated cross-functional team.",
                "Existing authentication and cloud hosting accounts will be provisioned prior to Phase 1.",
                "Demo preview generated deterministically; attach a Groq API key for custom LLM prose.",
            ],
            "open_questions": [
                "Are there compliance or data-residency requirements for production deployment?",
                "Which stakeholder has final sign-off on Phase 1 launch criteria?",
            ],
            "tasks": tasks,
        }
        return json.dumps(plan)

    def _build_tool_args(self, user: str) -> str:
        tool_match = re.search(r"TOOL:\s*([a-zA-Z0-9_]+)", user)
        tool_name = tool_match.group(1).strip() if tool_match else ""
        today_str = date.today().isoformat()

        if tool_name == "get_current_date":
            return json.dumps({"arguments": {}})
        if tool_name == "build_timeline":
            return json.dumps(
                {
                    "arguments": {
                        "start_date": today_str,
                        "phases": [
                            {"name": "Discovery & Architecture", "duration_weeks": 2, "parallel_with_previous": False},
                            {"name": "Core Build & Tooling", "duration_weeks": 3, "parallel_with_previous": False},
                            {"name": "Testing, Security & Launch", "duration_weeks": 2, "parallel_with_previous": False},
                        ],
                    }
                }
            )
        if tool_name == "build_budget":
            return json.dumps(
                {
                    "arguments": {
                        "currency": "USD",
                        "contingency_pct": 10.0,
                        "items": [
                            {"name": "AI & Backend Engineering", "quantity": 120, "unit_cost": 140.0},
                            {"name": "Frontend & Integration QA", "quantity": 60, "unit_cost": 120.0},
                            {"name": "Cloud Infrastructure & Monitoring", "quantity": 1, "unit_cost": 4500.0},
                        ],
                    }
                }
            )
        if tool_name == "build_risk_register":
            return json.dumps(
                {
                    "arguments": {
                        "risks": [
                            {
                                "risk": "Scope creep delaying Phase 1 cutover",
                                "likelihood": 4,
                                "impact": 4,
                                "mitigation": "Lock Phase 1 MVP acceptance criteria before sprint 2.",
                            },
                            {
                                "risk": "Third-party API rate limits or latency spikes",
                                "likelihood": 3,
                                "impact": 3,
                                "mitigation": "Implement retries with exponential backoff and deterministic fallback.",
                            },
                        ]
                    }
                }
            )
        return json.dumps({"arguments": {}})

    def _build_section(self, user: str) -> str:
        title_match = re.search(r"(?:TASK_TITLE|CURRENT_SECTION_HEADING):\s*(.+)", user)
        heading = title_match.group(1).strip() if title_match else "Overview"
        return json.dumps(
            {
                "heading": heading,
                "paragraphs": [
                    f"This {heading} section outlines the recommended execution strategy, governance checkpoints, "
                    "and measurable deliverables required to deliver the initiative reliably. Each workstream is "
                    "structured with explicit acceptance gates and clear ownership across engineering and leadership."
                ],
                "bullets": [
                    "Define crisp Phase 1 boundaries and automated verification tests prior to launch",
                    "Track weekly milestone health, budget burn, and high-severity risks proactively",
                ],
                "table": None,
            }
        )
