"""
Agentic AI layer — three autonomous capabilities:

  1. scan_projects()     → proactive risk monitoring (Option C)
  2. recover_project()   → recovery plan via simulation loop (Option A)
  3. chat_with_project() → conversational risk copilot (Option B)

Falls back gracefully to template logic if no API key is set.
"""

from __future__ import annotations

import os
import json
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY      = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL           = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
AZURE_FOUNDRY_ENDPOINT = os.getenv("AZURE_FOUNDRY_ENDPOINT", "")
AZURE_FOUNDRY_API_KEY  = os.getenv("AZURE_FOUNDRY_API_KEY", "")


def _has_claude() -> bool:
    return bool((AZURE_FOUNDRY_ENDPOINT and AZURE_FOUNDRY_API_KEY) or ANTHROPIC_API_KEY)


def _make_claude_client():
    """Return AnthropicFoundry (Azure) or Anthropic (direct) depending on env."""
    if AZURE_FOUNDRY_ENDPOINT and AZURE_FOUNDRY_API_KEY:
        import httpx
        from anthropic import AnthropicFoundry
        return AnthropicFoundry(
            api_key=AZURE_FOUNDRY_API_KEY,
            base_url=AZURE_FOUNDRY_ENDPOINT,
            http_client=httpx.Client(verify=False),
        )
    import anthropic
    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


# ── Tool definitions (Anthropic format) ──────────────────────────────────────

TOOLS = [
    {
        "name": "get_project_detail",
        "description": (
            "Get full project details: milestones with ML delay probabilities, risk level, "
            "financial exposure, trigger milestone, and contract terms."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "The project ID (e.g. demo-001)"},
            },
            "required": ["project_id"],
        },
    },
    {
        "name": "run_simulation",
        "description": (
            "Run a what-if delay simulation for a specific milestone. "
            "Returns cascaded financial impact and Monte Carlo P10/P50/P90 confidence intervals."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id":   {"type": "string"},
                "milestone_id": {"type": "string", "description": "ID of the delayed milestone"},
                "delay_days":   {"type": "integer", "description": "Days of delay to simulate"},
            },
            "required": ["project_id", "milestone_id", "delay_days"],
        },
    },
    {
        "name": "draft_client_email",
        "description": "Draft a professional client-facing email about a project delay.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name":        {"type": "string"},
                "client":              {"type": "string"},
                "delay_summary":       {"type": "string", "description": "Brief description of the delay"},
                "financial_exposure":  {"type": "string", "description": "Dollar amount of total exposure"},
                "recommended_action":  {"type": "string", "description": "What action is being proposed"},
            },
            "required": ["project_name", "client", "delay_summary", "financial_exposure", "recommended_action"],
        },
    },
    {
        "name": "get_vendor_history",
        "description": (
            "Get vendor-specific delay patterns broken down by milestone type. "
            "Use this to identify whether a vendor reliably delivers specific work categories "
            "(e.g. strong on procurement but weak on installation). "
            "Returns on-time rate and average delay per milestone type for the vendor."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "vendor_id": {
                    "type": "integer",
                    "description": "Numeric vendor ID from the project milestones",
                },
                "milestone_type": {
                    "type": "string",
                    "description": (
                        "Optional: filter to a specific milestone type "
                        "(design, permitting, procurement, construction, compliance, it, transition, handover). "
                        "Omit to get all types."
                    ),
                },
            },
            "required": ["vendor_id"],
        },
    },
    {
        "name": "assess_risk_structured",
        "description": (
            "After analysing a project, call this tool to emit a structured risk assessment "
            "that will be surfaced in the UI. Always call this as the final step before "
            "writing your narrative summary."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "risk_tier": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "critical"],
                    "description": "Overall risk tier for the project",
                },
                "top_actions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 3 specific, actionable steps the PM should take immediately",
                    "maxItems": 3,
                },
                "estimated_recovery_cost": {
                    "type": "number",
                    "description": "Estimated cost to implement the recommended recovery actions (USD)",
                },
                "key_risk_driver": {
                    "type": "string",
                    "description": "One sentence naming the single biggest risk driver right now",
                },
            },
            "required": ["risk_tier", "top_actions", "key_risk_driver"],
        },
    },
]


# ── Internal tool implementations ─────────────────────────────────────────────

def _tool_get_project_detail(project_id: str) -> dict:
    from api.store import get_project, get_contract, get_milestones, get_vendor
    from engine.dag import build_dag, risk_summary
    from engine.financial import calculate_impact
    from engine.monte_carlo import run_simulation as mc_sim

    project  = get_project(project_id)
    if not project:
        return {"error": f"Project {project_id} not found"}

    contract = get_contract(project_id) or {}
    ms       = get_milestones(project_id)

    G  = build_dag(project_id)
    rs = risk_summary(G, project_id)

    trigger = next((m for m in ms if m["status"] == "in_progress"), None)

    impact, mc = {}, {}
    if trigger and trigger.get("delay_days"):
        from engine.dag import propagate_delay
        prop   = propagate_delay(G, trigger["id"], trigger["delay_days"], contract)
        impact = calculate_impact(prop, contract, project)
        mc     = mc_sim(project_id, trigger["id"], trigger["delay_days"],
                        contract, project, n_iterations=500, seed=42)

    return {
        "project_id":        project_id,
        "name":              project["name"],
        "client":            project["client"],
        "type":              project["type"],
        "region":            project["region"],
        "contract_value":    contract.get("contract_value", 0),
        "ld_rate_per_day":   contract.get("ld_rate_per_day", 0),
        "ld_threshold_days": contract.get("ld_threshold_days", 0),
        "risk_level":        rs.get("risk_level", "low"),
        "financial_exposure": rs.get("financial_exposure", 0),
        "trigger_milestone": trigger["name"] if trigger else None,
        "trigger_delay_days": trigger.get("delay_days", 0) if trigger else 0,
        "trigger_milestone_id": trigger["id"] if trigger else None,
        "impact":            impact,
        "monte_carlo_p50":   mc.get("p50", 0),
        "monte_carlo_p90":   mc.get("p90", 0),
        "milestones": [
            {"id": m["id"], "name": m["name"], "status": m["status"],
             "delay_days": m.get("delay_days", 0)}
            for m in ms
        ],
    }


def _tool_run_simulation(project_id: str, milestone_id: str, delay_days: int) -> dict:
    from api.store import get_project, get_contract
    from engine.dag import build_dag, propagate_delay
    from engine.financial import calculate_impact
    from engine.monte_carlo import run_simulation as mc_sim

    project  = get_project(project_id)
    contract = get_contract(project_id) or {}

    G    = build_dag(project_id)
    prop = propagate_delay(G, milestone_id, delay_days, contract)
    imp  = calculate_impact(prop, contract, project)
    mc   = mc_sim(project_id, milestone_id, delay_days,
                  contract, project, n_iterations=500, seed=42)

    affected = [
        {"milestone": v["milestone_name"], "slip_days": v["cascaded_slip"]}
        for v in prop.values() if v["cascaded_slip"] > 0
    ]

    return {
        "scenario":           f"{delay_days}-day delay",
        "total_exposure":     imp.get("total_exposure", 0),
        "ld_penalty":         imp.get("ld_penalty", 0),
        "overhead_cost":      imp.get("overhead_cost", 0),
        "revenue_at_risk":    imp.get("revenue_at_risk", 0),
        "p50":                mc.get("p50", 0),
        "p90":                mc.get("p90", 0),
        "affected_milestones": affected,
    }


def _tool_draft_client_email(project_name: str, client: str, delay_summary: str,
                             financial_exposure: str, recommended_action: str) -> str:
    return (
        f"Subject: Project Update — Schedule Impact Notification | {project_name}\n\n"
        f"Dear {client} Team,\n\n"
        f"I am writing to inform you of a schedule impact on the {project_name} programme "
        f"that requires your attention.\n\n"
        f"{delay_summary}\n\n"
        f"Based on our current assessment, the total financial exposure is estimated at "
        f"{financial_exposure}. We have conducted a full cascade analysis and Monte Carlo "
        f"simulation to quantify the range of outcomes.\n\n"
        f"Proposed Action:\n{recommended_action}\n\n"
        f"We are committed to minimising disruption and will provide a revised baseline "
        f"schedule within 48 hours. Please do not hesitate to contact us with any questions.\n\n"
        f"Kind regards,\nCBRE Project Management Team"
    )


def _tool_get_vendor_history(vendor_id: int, milestone_type: str | None = None) -> dict:
    """
    Derive vendor performance by milestone type from completed historical milestones.
    Groups actual vs planned dates to compute on-time rate and avg delay per type.
    """
    from api.store import load_all
    import statistics

    _, _, milestones, vendors = load_all()

    vendor = next((v for v in vendors if v["id"] == vendor_id), None)
    if not vendor:
        return {"error": f"Vendor {vendor_id} not found"}

    # Collect completed milestones for this vendor
    vendor_ms = [
        m for m in milestones
        if m.get("vendor_id") == vendor_id and m.get("status") == "completed"
    ]

    if not vendor_ms:
        return {
            "vendor_id":   vendor_id,
            "vendor_name": vendor["name"],
            "note":        "No completed milestones found for this vendor",
            "by_type":     {},
        }

    # Group by milestone type
    from collections import defaultdict
    type_groups: dict[str, list[int]] = defaultdict(list)
    for m in vendor_ms:
        if milestone_type and m.get("type") != milestone_type:
            continue
        delay = m.get("delay_days") or 0
        type_groups[m.get("type", "unknown")].append(delay)

    by_type = {}
    for mtype, delays in type_groups.items():
        on_time_count = sum(1 for d in delays if d == 0)
        by_type[mtype] = {
            "total_milestones": len(delays),
            "on_time_rate":     round(on_time_count / len(delays), 2),
            "avg_delay_days":   round(statistics.mean(delays), 1),
            "max_delay_days":   max(delays),
            "p75_delay_days":   round(sorted(delays)[int(len(delays) * 0.75)], 1),
        }

    return {
        "vendor_id":           vendor_id,
        "vendor_name":         vendor["name"],
        "vendor_category":     vendor["category"],
        "overall_reliability": vendor["reliability_score"],
        "overall_avg_delay":   vendor["avg_delay_days"],
        "by_type":             by_type,
        "total_completed":     len(vendor_ms),
    }


# Structured assessment store — populated by assess_risk_structured tool calls
# keyed by the agent invocation; reset per-call in the agent loop
_structured_assessment: dict = {}


def _tool_assess_risk_structured(
    risk_tier: str,
    top_actions: list,
    key_risk_driver: str,
    estimated_recovery_cost: float | None = None,
) -> dict:
    """Store structured risk assessment; agent calls this as final step."""
    global _structured_assessment
    _structured_assessment = {
        "risk_tier":               risk_tier,
        "top_actions":             top_actions[:3],
        "key_risk_driver":         key_risk_driver,
        "estimated_recovery_cost": estimated_recovery_cost,
    }
    return {"status": "ok", "assessment_captured": _structured_assessment}


# ── Tool dispatcher ───────────────────────────────────────────────────────────

def _execute_tool(name: str, inputs: dict) -> str:
    try:
        if name == "get_project_detail":
            result = _tool_get_project_detail(**inputs)
        elif name == "run_simulation":
            result = _tool_run_simulation(**inputs)
        elif name == "draft_client_email":
            result = _tool_draft_client_email(**inputs)
        elif name == "get_vendor_history":
            result = _tool_get_vendor_history(**inputs)
        elif name == "assess_risk_structured":
            result = _tool_assess_risk_structured(**inputs)
        else:
            result = {"error": f"Unknown tool: {name}"}
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Claude agent loop ─────────────────────────────────────────────────────────

def _run_claude_agent(system: str, user_message: str,
                      max_turns: int = 10) -> tuple[str, list, dict]:
    """
    Returns (final_text, tool_calls_log, structured_assessment)
    structured_assessment: populated if agent called assess_risk_structured tool
    tool_calls_log: [{"tool": str, "input": dict, "result_summary": str}, ...]
    """
    global _structured_assessment
    _structured_assessment = {}  # reset per invocation

    client   = _make_claude_client()
    messages = [{"role": "user", "content": user_message}]
    log      = []

    for _ in range(max_turns):
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1024,
            system=system,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            text = next((b.text for b in response.content if hasattr(b, "text")), "")
            return text, log, dict(_structured_assessment)

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []

            for block in response.content:
                if block.type == "tool_use":
                    raw    = _execute_tool(block.name, block.input)
                    parsed = json.loads(raw)

                    # Build a short summary for the UI transparency panel
                    if block.name == "get_project_detail":
                        summary = (f"Fetched {parsed.get('name','?')} — "
                                   f"{parsed.get('risk_level','?')} risk, "
                                   f"${parsed.get('financial_exposure',0):,.0f} exposure")
                    elif block.name == "run_simulation":
                        summary = (f"Simulated {parsed.get('scenario','?')} → "
                                   f"${parsed.get('total_exposure',0):,.0f} total exposure "
                                   f"(P50 ${parsed.get('p50',0):,.0f})")
                    elif block.name == "draft_client_email":
                        summary = "Drafted client email"
                    elif block.name == "get_vendor_history":
                        vname = parsed.get("vendor_name", "?")
                        ntypes = len(parsed.get("by_type", {}))
                        summary = f"Fetched vendor history for {vname} — {ntypes} milestone type(s) analysed"
                    elif block.name == "assess_risk_structured":
                        tier = parsed.get("assessment_captured", {}).get("risk_tier", "?")
                        summary = f"Structured assessment captured — risk tier: {tier}"
                    else:
                        summary = raw[:120]

                    log.append({"tool": block.name, "input": block.input,
                                "result_summary": summary})
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": raw,
                    })

            messages.append({"role": "user", "content": tool_results})
        else:
            break

    # If we exhausted turns but have tool call results, synthesise from what we have
    partial_summary = ""
    if log:
        lines = [f"- {entry['result_summary']}" for entry in log if entry.get("result_summary")]
        if lines:
            partial_summary = (
                "Agent analysis (partial — reached turn limit):\n" + "\n".join(lines)
            )
    return partial_summary or "Agent reached maximum reasoning turns.", log, dict(_structured_assessment)


# ── Public API ────────────────────────────────────────────────────────────────

def scan_projects(active_projects: list) -> dict:
    """Option C — proactive portfolio scan."""
    if not _has_claude():
        return _template_scan(active_projects)

    # Pre-rank all projects and pass the full sorted list.
    # We tell the agent to pick top 3 from the summary first, THEN fetch details —
    # so it never calls get_project_detail more than 3 times.
    ranked = sorted(active_projects, key=lambda p: p.get("financial_exposure", 0), reverse=True)[:8]
    lines = [
        f"- {p['id']}: {p['name']} | {p['client']} | Risk: {p.get('risk_level','?')} | "
        f"Exposure: ${p.get('financial_exposure',0):,.0f} | Type: {p.get('type','')}"
        for p in ranked
    ]
    context = "\n".join(lines)

    system = (
        "You are DelayGuard AI, an autonomous risk scanner for CBRE's project portfolio.\n\n"
        "STRICT WORKFLOW — follow in order, no deviations:\n"
        "1. From the summary list, identify the top 3 project IDs by urgency (use risk level + exposure).\n"
        "2. Call get_project_detail for ONLY those 3 projects (one call each, no more).\n"
        "3. Call assess_risk_structured once for the single highest-risk project.\n"
        "4. Write your assessment — for each of the 3 projects: one sentence on why it's urgent, "
        "the key risk driver, and one specific PM action.\n\n"
        "Do NOT call get_project_detail for more than 3 projects. "
        "Do NOT call get_vendor_history during a scan — save that for recovery plans. "
        "Be concise. Use dollar figures."
    )
    user = (
        f"Scan these active projects and identify the top 3 priorities:\n\n{context}\n\n"
        "Step 1: pick the 3 project IDs. Step 2: call get_project_detail for each. "
        "Step 3: call assess_risk_structured. Step 4: write your summary."
    )

    text, log, assessment = _run_claude_agent(system, user, max_turns=12)
    return {"summary": text, "tool_calls": log, "structured_assessment": assessment, "source": "claude"}


def recover_project(project_id: str) -> dict:
    """Option A — generate a recovery plan by simulating mitigation scenarios."""
    if not _has_claude():
        return _template_recover(project_id)

    # Pre-fetch trigger info so the agent has exact parameters — no guessing
    import math
    detail = _tool_get_project_detail(project_id)
    trigger_id    = detail.get("trigger_milestone_id")
    trigger_delay = detail.get("trigger_delay_days") or 0

    if not trigger_id or not trigger_delay:
        return {
            "recommendation": (
                f"No active delay detected on project {project_id}. "
                "All milestones are currently on schedule."
            ),
            "tool_calls":           [],
            "structured_assessment": {},
            "source":               "template",
        }

    fast_track = max(1, math.ceil(trigger_delay / 2))
    worst_case = trigger_delay + 7

    system = (
        "You are DelayGuard AI, a project recovery specialist for CBRE.\n\n"
        "MANDATORY WORKFLOW — complete every step, do not skip:\n"
        "1. Call run_simulation with the BASELINE parameters given.\n"
        "2. Call run_simulation with the FAST-TRACK parameters given.\n"
        "3. Call run_simulation with the WORST-CASE parameters given.\n"
        "4. Call assess_risk_structured: risk_tier, top_actions (3 concrete steps), "
        "key_risk_driver, estimated_recovery_cost for fast-track.\n"
        "5. Write a ranked recommendation comparing all three scenarios with dollar figures "
        "and cost-benefit logic for the fast-track option.\n\n"
        "Do NOT write your recommendation before completing steps 1–4."
    )
    user = (
        f"Generate a recovery plan for project: {project_id}\n"
        f"Project: {detail.get('name')} | Client: {detail.get('client')} | "
        f"Risk: {detail.get('risk_level')} | Exposure: ${detail.get('financial_exposure', 0):,.0f}\n"
        f"Trigger milestone: {detail.get('trigger_milestone')} (ID: {trigger_id})\n\n"
        f"Run exactly these 3 simulations:\n"
        f"  BASELINE   → project_id={project_id}, milestone_id={trigger_id}, delay_days={trigger_delay}\n"
        f"  FAST-TRACK → project_id={project_id}, milestone_id={trigger_id}, delay_days={fast_track}\n"
        f"  WORST-CASE → project_id={project_id}, milestone_id={trigger_id}, delay_days={worst_case}\n\n"
        f"After all 3 simulations, call assess_risk_structured, then write your recommendation."
    )

    text, log, assessment = _run_claude_agent(system, user, max_turns=10)
    return {"recommendation": text, "tool_calls": log, "structured_assessment": assessment, "source": "claude"}


def chat_with_project(project_id: str, messages: list) -> dict:
    """Option B — conversational risk copilot."""
    if not _has_claude():
        return {
            "response": (
                "Chat requires an API key. "
                "Add AZURE_FOUNDRY_API_KEY + AZURE_FOUNDRY_ENDPOINT (or ANTHROPIC_API_KEY) to your .env file and restart the backend."
            ),
            "tool_calls": [],
            "structured_assessment": {},
            "source": "template",
        }

    if project_id == "portfolio":
        system = (
            "You are DelayGuard AI, an embedded risk copilot for CBRE project managers. "
            "You have access to the full active portfolio.\n\n"
            "Guidelines:\n"
            "- Answer concisely with specific numbers\n"
            "- Call get_project_detail for individual projects when asked or when context is needed\n"
            "- Call get_vendor_history when asked about vendor reliability\n"
            "- Call run_simulation to answer 'what if' questions on specific projects\n"
            "- Think like a senior portfolio manager, not a data analyst\n"
            "- Keep responses under 150 words unless drafting a communication\n"
            "- If asked which projects need attention, use get_project_detail on the highest-risk ones"
        )
    else:
        system = (
            f"You are DelayGuard AI, an embedded risk copilot for CBRE project managers. "
            f"You are advising on project {project_id}.\n\n"
            "Guidelines:\n"
            "- Answer concisely with specific numbers\n"
            "- Call get_project_detail if you need project context (do this on first question)\n"
            "- Call get_vendor_history when asked about vendor reliability or if vendor risk is relevant\n"
            "- Call run_simulation to answer 'what if' questions\n"
            "- Call draft_client_email when asked to write a client communication\n"
            "- Call assess_risk_structured when giving a full risk assessment or recovery recommendation\n"
            "- Think like a senior PM, not a data analyst\n"
            "- Keep responses under 150 words unless drafting an email"
        )

    # Flatten conversation into a single user message with history
    history = ""
    if len(messages) > 1:
        past = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in messages[:-1]
        )
        history = f"Conversation so far:\n{past}\n\n"

    last = messages[-1]["content"] if messages else ""
    user_msg = f"{history}USER: {last}"

    text, log, assessment = _run_claude_agent(system, user_msg, max_turns=8)
    return {"response": text, "tool_calls": log, "structured_assessment": assessment, "source": "claude"}


# ── Template fallbacks (no API key) ──────────────────────────────────────────

def _template_scan(active_projects: list) -> dict:
    critical = [p for p in active_projects if p.get("risk_level") == "critical"]
    high     = [p for p in active_projects if p.get("risk_level") == "high"]
    flagged  = (critical + high)[:3]

    lines = [
        f"DelayGuard has scanned {len(active_projects)} active projects "
        f"and flagged {len(flagged)} requiring immediate attention:\n"
    ]
    for p in flagged:
        exp = p.get("financial_exposure", 0)
        lines.append(
            f"• {p['name']} ({p['client']}): {p.get('risk_level','').upper()} risk — "
            f"${exp:,.0f} exposure. Recommend immediate PM review and client notification."
        )

    top = flagged[0] if flagged else None
    assessment = {
        "risk_tier":               top.get("risk_level", "low") if top else "low",
        "top_actions":             ["Review trigger milestone", "Notify client", "Run recovery simulation"],
        "key_risk_driver":         f"${top.get('financial_exposure',0):,.0f} financial exposure on {top.get('name','?')}" if top else "No critical projects",
        "estimated_recovery_cost": None,
    } if top else {}

    return {"summary": "\n".join(lines), "tool_calls": [], "structured_assessment": assessment, "source": "template"}


def _template_recover(project_id: str) -> dict:
    from api.store import get_project, get_contract, get_milestones
    from engine.dag import build_dag, propagate_delay
    from engine.financial import calculate_impact
    from engine.monte_carlo import run_simulation as mc_sim

    project  = get_project(project_id)
    contract = get_contract(project_id) or {}
    ms       = get_milestones(project_id)

    trigger = next(
        (m for m in ms if m["status"] == "in_progress" and m.get("delay_days")), None
    )
    if not trigger:
        return {
            "recommendation": "No active delays detected. Project is on track.",
            "tool_calls": [], "structured_assessment": {}, "source": "template",
        }

    delay = trigger["delay_days"]
    G     = build_dag(project_id)

    prop_base = propagate_delay(G, trigger["id"], delay, contract)
    imp_base  = calculate_impact(prop_base, contract, project)

    half      = max(1, -(-delay // 2))          # ceiling division
    prop_ft   = propagate_delay(G, trigger["id"], half, contract)
    imp_ft    = calculate_impact(prop_ft, contract, project)

    saving    = imp_base["total_exposure"] - imp_ft["total_exposure"]

    rec = (
        f"Recovery Analysis — {project['name']}\n\n"
        f"Trigger: {trigger['name']} delayed {delay} days\n\n"
        f"Scenario 1 (Baseline — no action): ${imp_base['total_exposure']:,.0f} total exposure\n"
        f"Scenario 2 (Fast-track — cut delay to {half} days): ${imp_ft['total_exposure']:,.0f} total exposure\n"
        f"Potential saving: ${saving:,.0f}\n\n"
        f"RECOMMENDATION: Pursue fast-track procurement to reduce delay from {delay} to {half} days. "
        f"The ${saving:,.0f} exposure reduction justifies expediting costs up to ${saving * 0.3:,.0f}. "
        f"Issue a client notification within 48 hours regardless of chosen path."
    )

    total = imp_base["total_exposure"]
    assessment = {
        "risk_tier":               "critical" if total >= 300_000 else "high" if total >= 100_000 else "medium",
        "top_actions":             [
            f"Expedite {trigger['name']} to cut delay from {delay} to {half} days",
            "Issue client delay notification within 48 hours",
            f"Evaluate fast-track cost — justifiable up to ${saving * 0.3:,.0f}",
        ],
        "key_risk_driver":         f"{trigger['name']} delayed {delay} days driving ${total:,.0f} total exposure",
        "estimated_recovery_cost": round(saving * 0.3),
    }

    return {"recommendation": rec, "tool_calls": [], "structured_assessment": assessment, "source": "template"}
