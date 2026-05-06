"""
/api/alerts  — milestones flagged above risk threshold
"""

from fastapi import APIRouter

from api.store import load_all, get_project, get_contract, get_vendor
from engine.dag import build_dag, risk_summary
from engine.financial import format_currency

router = APIRouter(prefix="/alerts", tags=["alerts"])

RISK_THRESHOLD = 0.50  # delay_probability above this triggers an alert


@router.get("")
def list_alerts():
    """
    Return all at-risk milestones across active projects, ranked by financial exposure.
    Each alert includes: escalation type (auto-mitigated vs needs PM).
    """
    projects, _, milestones, vendors = load_all()
    active = [p for p in projects if p["status"] == "active"]

    alerts = []
    for project in active:
        pid      = project["id"]
        contract = get_contract(pid) or {}
        vendor   = get_vendor(project.get("vendor_id"))
        ms       = [m for m in milestones if m["project_id"] == pid]
        ms.sort(key=lambda x: x["seq"])

        G  = build_dag(pid)
        rs = risk_summary(G, pid)

        if rs["risk_level"] in ("critical", "high", "medium"):
            # Find the in-progress milestone as the alert source
            trigger = next((m for m in ms if m["status"] == "in_progress"), None)
            if not trigger:
                continue

            delay    = trigger.get("delay_days") or 0
            exposure = rs["financial_exposure"]

            # Escalation logic: auto-handle low exposure, escalate high
            if exposure >= 100_000 or rs["risk_level"] == "critical":
                escalation = "escalated"
                action_label = "Requires PM Approval"
            elif exposure >= 30_000:
                escalation = "escalated"
                action_label = "Review Recommended"
            else:
                escalation = "auto_mitigated"
                action_label = "Auto-logged — PM notified"

            alerts.append({
                "project_id":        pid,
                "project_name":      project["name"],
                "project_type":      project["type"],
                "client":            project["client"],
                "region":            project["region"],
                "milestone_id":      trigger["id"],
                "milestone_name":    trigger["name"],
                "delay_days":        delay,
                "risk_level":        rs["risk_level"],
                "financial_exposure":  exposure,
                "financial_exposure_fmt": format_currency(exposure),
                "escalation":        escalation,
                "action_label":      action_label,
                "is_demo":           project.get("is_demo", False),
                "story":             project.get("story"),
            })

    alerts.sort(key=lambda x: -x["financial_exposure"])
    return {"alerts": alerts, "total": len(alerts)}
