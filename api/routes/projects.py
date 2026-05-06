"""
/api/projects  — portfolio list + per-project risk detail
"""

from fastapi import APIRouter, HTTPException

from api.store import load_all, get_project, get_contract, get_milestones, get_vendor
from engine.dag import build_dag, propagate_delay, risk_summary
from engine.financial import calculate_impact, format_currency
from engine.monte_carlo import run_simulation
from ml.predict import predict_project_milestones

router = APIRouter(prefix="/projects", tags=["projects"])


def _active_projects():
    projects, _, _, _ = load_all()
    return [p for p in projects if p["status"] == "active"]


@router.get("")
def list_projects():
    """Portfolio overview — all active projects with risk summary."""
    results = []
    for project in _active_projects():
        pid      = project["id"]
        contract = get_contract(pid) or {}
        vendor   = get_vendor(project.get("vendor_id"))

        G  = build_dag(pid)
        rs = risk_summary(G, pid)

        results.append({
            "id":               pid,
            "name":             project["name"],
            "type":             project["type"],
            "client":           project["client"],
            "region":           project["region"],
            "budget":           project["budget"],
            "is_demo":          project.get("is_demo", False),
            "story":            project.get("story"),
            "risk_level":       rs["risk_level"],
            "financial_exposure": rs["financial_exposure"],
            "financial_exposure_fmt": format_currency(rs["financial_exposure"]),
            "delay_probability":  rs["delay_probability"],
            "total_milestones":   rs["total_milestones"],
            "delayed_milestones": rs["delayed_milestones"],
            "in_progress_count":  rs["in_progress_count"],
        })

    # Sort by financial exposure descending
    results.sort(key=lambda x: -x["financial_exposure"])
    return {"projects": results, "total": len(results)}


@router.get("/{project_id}")
def get_project_detail(project_id: str):
    """Full project detail — milestones with ML scores, DAG nodes/edges, impact."""
    project  = get_project(project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    contract = get_contract(project_id) or {}
    vendor   = get_vendor(project.get("vendor_id"))
    ms       = get_milestones(project_id)

    # ML predictions
    ms_scored = predict_project_milestones(ms, project, contract, vendor)

    # Build DAG — nodes + edges for React Flow
    G = build_dag(project_id)
    rs = risk_summary(G, project_id)

    nodes = []
    for nid, data in G.nodes(data=True):
        scored = next((m for m in ms_scored if m["id"] == nid), data)
        nodes.append({
            "id":               nid,
            "name":             data.get("name"),
            "type":             data.get("type"),
            "seq":              data.get("seq"),
            "ld_sensitive":     data.get("ld_sensitive"),
            "status":           data.get("status"),
            "planned_date":     data.get("planned_date"),
            "actual_date":      data.get("actual_date"),
            "delay_days":       data.get("delay_days", 0),
            "delay_probability": scored.get("delay_probability", 0),
            "planned_cost":     data.get("planned_cost"),
            "actual_cost":      data.get("actual_cost"),
        })
    nodes.sort(key=lambda x: x["seq"])

    edges = [{"source": u, "target": v} for u, v in G.edges()]

    # Propagation from in-progress milestone
    trigger = next((n for n in nodes if n["status"] == "in_progress"), None)
    propagation = {}
    impact = {}
    monte_carlo = {}

    if trigger and trigger["delay_days"]:
        prop = propagate_delay(G, trigger["id"], trigger["delay_days"], contract)
        impact = calculate_impact(prop, contract, project)
        monte_carlo = run_simulation(
            project_id, trigger["id"], trigger["delay_days"],
            contract, project, n_iterations=3000, seed=42,
        )
        propagation = {
            k: v for k, v in prop.items()
            if v["cascaded_slip"] > 0
        }

    return {
        "project":      project,
        "contract":     contract,
        "vendor":       vendor,
        "risk_summary": rs,
        "nodes":        nodes,
        "edges":        edges,
        "trigger_node": trigger,
        "propagation":  propagation,
        "impact":       impact,
        "monte_carlo":  monte_carlo,
        "impact_fmt": {
            "ld_penalty":      format_currency(impact.get("ld_penalty", 0)),
            "overhead_cost":   format_currency(impact.get("overhead_cost", 0)),
            "revenue_at_risk": format_currency(impact.get("revenue_at_risk", 0)),
            "total_exposure":  format_currency(impact.get("total_exposure", 0)),
        } if impact else {},
    }
