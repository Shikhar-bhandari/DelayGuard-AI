"""
GenAI narration layer.

Priority order:
  1. Groq API (if GROQ_API_KEY set) — Llama 3.1 70B
  2. Azure AI Foundry (if AZURE_FOUNDRY_ENDPOINT + AZURE_FOUNDRY_API_KEY set) — AnthropicFoundry
  3. Claude API direct (if ANTHROPIC_API_KEY set) — claude-sonnet-4-6
  4. Template fallback — deterministic, no API needed
"""

from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY           = os.getenv("GROQ_API_KEY", "")
ANTHROPIC_API_KEY      = os.getenv("ANTHROPIC_API_KEY", "")
GROQ_MODEL             = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")
CLAUDE_MODEL           = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
AZURE_FOUNDRY_ENDPOINT = os.getenv("AZURE_FOUNDRY_ENDPOINT", "")
AZURE_FOUNDRY_API_KEY  = os.getenv("AZURE_FOUNDRY_API_KEY", "")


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


def _has_claude() -> bool:
    return bool((AZURE_FOUNDRY_ENDPOINT and AZURE_FOUNDRY_API_KEY) or ANTHROPIC_API_KEY)


def _build_prompt(context: dict) -> str:
    project  = context["project"]
    impact   = context["impact"]
    mc       = context["monte_carlo"]
    trigger  = context["trigger"]
    cascade  = context["cascade"]
    # high_risk_milestones is optional — only present when ML scores are available
    high_risk = context.get("high_risk_milestones", [])

    affected = [v["milestone_name"] for v in cascade.values() if v["cascaded_slip"] > 0]
    affected_str = " → ".join(affected[:5]) if affected else "no downstream milestones"

    # Build ML risk signal section — only include if data is meaningful
    ml_section = ""
    if high_risk:
        items = [
            f"  - {m['name']} ({m['type']}): {int(m['delay_prob'] * 100)}% delay probability"
            + (" [LD-sensitive]" if m.get("ld_sensitive") else "")
            for m in high_risk[:4]
        ]
        ml_section = "ML RISK SIGNALS (milestones most likely to delay next):\n" + "\n".join(items) + "\n"

    return f"""You are DelayGuard AI, an expert project risk analyst embedded in CBRE's project management platform.

Analyse the following delay scenario and write a concise, professional impact narrative (3–4 sentences max) for a project manager. Use plain English. Mention specific milestones, dollar figures, and what action should be taken. If ML risk signals are provided, reference the highest-risk upcoming milestones by name. Do NOT use bullet points.

PROJECT: {project['name']} ({project['type']}, {project['region']})
CLIENT: {project['client']}
TRIGGER: {trigger['name']} is delayed by {trigger.get('delay_days', 0)} days
CASCADE: {affected_str}
FINANCIAL IMPACT:
  - LD Penalty: {impact.get('ld_penalty', 0):,} USD
  - Overhead Extension: {impact.get('overhead_cost', 0):,} USD
  - Revenue at Risk: {impact.get('revenue_at_risk', 0):,} USD
  - Total Exposure: {impact.get('total_exposure', 0):,} USD
MONTE CARLO: P50 = {mc.get('p50', 0):,} USD | P90 = {mc.get('p90', 0):,} USD
{ml_section}
Write the narrative now:"""


def _template_narration(context: dict) -> str:
    """Deterministic fallback when no API key is available."""
    project    = context["project"]
    impact     = context["impact"]
    mc         = context["monte_carlo"]
    trigger    = context["trigger"]
    cascade    = context["cascade"]
    high_risk  = context.get("high_risk_milestones", [])

    delay_days = trigger.get("delay_days", 0) or 0
    affected   = [v["milestone_name"] for v in cascade.values() if v["cascaded_slip"] > 0]
    total      = impact.get("total_exposure", 0)
    ld         = impact.get("ld_penalty", 0)
    p50        = mc.get("p50", 0)
    p90        = mc.get("p90", 0)

    weeks = delay_days // 7
    week_str = f"{weeks}-week" if weeks > 0 else f"{delay_days}-day"

    downstream = f"{affected[1]} and {len(affected)-2} further milestones" if len(affected) > 2 else (
        " and ".join(affected[1:]) if len(affected) > 1 else "the project handover"
    )

    ld_str = f", triggering ${ld:,.0f} in liquidated damages" if ld > 0 else ""

    action = (
        "Immediate escalation recommended — expedite procurement or issue a client notification within 48 hours."
        if total >= 300_000 else
        "PM review recommended — explore fast-track options or request a schedule extension from the client."
        if total >= 80_000 else
        "Monitor closely — consider resequencing remaining works to recover float."
    )

    # Append ML-driven forward-looking warning if available
    ml_warning = ""
    if high_risk:
        top = high_risk[0]
        ml_warning = (
            f" ML signals also flag {top['name']} at {int(top['delay_prob']*100)}% delay probability"
            f"{' (LD-sensitive)' if top.get('ld_sensitive') else ''} — monitor closely."
        )

    return (
        f"A {week_str} slip on {trigger['name']} is cascading into {downstream}{ld_str}. "
        f"Total financial exposure is estimated at ${total:,.0f} (P50: ${p50:,.0f}, worst-case P90: ${p90:,.0f}). "
        f"DelayGuard has flagged this as {'CRITICAL' if total >= 300_000 else 'HIGH'} risk on the {project['name']} programme for {project['client']}. "
        f"{action}{ml_warning}"
    )


def _call_groq(prompt: str) -> str:
    import httpx
    resp = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 200,
            "temperature": 0.4,
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def _call_claude(prompt: str) -> str:
    client = _make_claude_client()
    msg = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


def generate_narration(context: dict) -> dict:
    """
    Returns:
        { "narration": str, "source": "groq" | "azure_foundry" | "claude" | "template" }
    """
    prompt = _build_prompt(context)

    if GROQ_API_KEY:
        try:
            return {"narration": _call_groq(prompt), "source": "groq"}
        except Exception as e:
            print(f"Groq error: {e} — falling back")

    if _has_claude():
        try:
            source = "azure_foundry" if (AZURE_FOUNDRY_ENDPOINT and AZURE_FOUNDRY_API_KEY) else "claude"
            return {"narration": _call_claude(prompt), "source": source}
        except Exception as e:
            print(f"Claude error: {e} — falling back to template")

    return {"narration": _template_narration(context), "source": "template"}
