"""
/api/narration  — GenAI impact chain narrative per project
"""

from fastapi import APIRouter, HTTPException

from api.store import get_project, get_contract, get_milestones, get_vendor
from engine.dag import build_dag, propagate_delay
from engine.financial import calculate_impact
from engine.monte_carlo import run_simulation
from genai.narrator import generate_narration
from ml.predict import predict_project_milestones

router = APIRouter(prefix="/narration", tags=["narration"])


@router.get("/{project_id}")
def get_narration(project_id: str):
    project  = get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    contract = get_contract(project_id) or {}
    vendor   = get_vendor(project.get("vendor_id"))
    ms       = get_milestones(project_id)

    G = build_dag(project_id)

    trigger = next((m for m in ms if m["status"] == "in_progress"), None)
    if not trigger or not trigger.get("delay_days"):
        return {"narration": "No active delays detected on this project.", "source": "template"}

    delay   = trigger["delay_days"]
    prop    = propagate_delay(G, trigger["id"], delay, contract)
    impact  = calculate_impact(prop, contract, project)
    mc      = run_simulation(project_id, trigger["id"], delay, contract, project,
                             n_iterations=2000, seed=42)

    # ML scores for upcoming/at-risk milestones — feed into prompt as forward-looking signal
    THRESHOLD = float(__import__("os").getenv("RISK_ALERT_THRESHOLD", "0.65"))
    ms_scored = predict_project_milestones(ms, project, contract, vendor)
    high_risk_milestones = sorted(
        [
            {
                "name":        m["name"],
                "type":        m.get("type", ""),
                "delay_prob":  m["delay_probability"],
                "ld_sensitive": m.get("ld_sensitive", False),
            }
            for m in ms_scored
            if m["delay_probability"] >= THRESHOLD and m["status"] not in ("completed",)
            and m["id"] != trigger["id"]
        ],
        key=lambda x: -x["delay_prob"],
    )

    result = generate_narration({
        "project":              project,
        "trigger":              trigger,
        "cascade":              prop,
        "impact":               impact,
        "monte_carlo":          mc,
        "high_risk_milestones": high_risk_milestones,
    })
    return result
