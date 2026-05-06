"""
/api/simulate  — what-if delay simulation
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.store import get_project, get_contract, get_milestones, get_vendor
from engine.dag import build_dag, propagate_delay
from engine.financial import calculate_impact, format_currency
from engine.monte_carlo import run_simulation

router = APIRouter(prefix="/simulate", tags=["simulate"])


class SimulateRequest(BaseModel):
    project_id:  str
    milestone_id: str
    delay_days:  int


@router.post("")
def simulate(req: SimulateRequest):
    """
    What-if: given a milestone and extra delay days, return full cascade + financial impact.
    Used by the What-If Simulator screen.
    """
    project  = get_project(req.project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    contract = get_contract(req.project_id) or {}
    vendor   = get_vendor(project.get("vendor_id"))
    ms       = get_milestones(req.project_id)

    # Validate milestone belongs to project
    milestone = next((m for m in ms if m["id"] == req.milestone_id), None)
    if not milestone:
        raise HTTPException(404, "Milestone not found")

    G    = build_dag(req.project_id)
    prop = propagate_delay(G, req.milestone_id, req.delay_days, contract)
    impact = calculate_impact(prop, contract, project)
    mc     = run_simulation(
        req.project_id, req.milestone_id, req.delay_days,
        contract, project, n_iterations=2000, seed=42,
    )

    # Build affected node list for frontend highlighting
    affected_nodes = list(prop.keys())

    return {
        "project_id":      req.project_id,
        "milestone_id":    req.milestone_id,
        "milestone_name":  milestone["name"],
        "delay_days":      req.delay_days,
        "affected_nodes":  affected_nodes,
        "cascade":         prop,
        "impact":          impact,
        "monte_carlo":     mc,
        "impact_fmt": {
            "ld_penalty":      format_currency(impact["ld_penalty"]),
            "overhead_cost":   format_currency(impact["overhead_cost"]),
            "revenue_at_risk": format_currency(impact["revenue_at_risk"]),
            "total_exposure":  format_currency(impact["total_exposure"]),
        },
    }
