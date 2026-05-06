"""
DAG Engine — builds a NetworkX directed graph per project and propagates
delays forward through the dependency chain.
"""

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

import networkx as nx


DATA = Path("data/generated")


def _load() -> tuple[list, list, list, list]:
    projects  = json.loads((DATA / "projects.json").read_text())
    contracts = json.loads((DATA / "contracts.json").read_text())
    milestones = json.loads((DATA / "milestones.json").read_text())
    vendors   = json.loads((DATA / "vendors.json").read_text())
    return projects, contracts, milestones, vendors


def build_dag(project_id: str) -> nx.DiGraph:
    """Return a NetworkX DiGraph for a single project.

    Node attributes:
        name, type, seq, ld_sensitive, planned_date, actual_date,
        delay_days, status, planned_cost, vendor_id
    """
    _, _, milestones, _ = _load()
    ms = [m for m in milestones if m["project_id"] == project_id]
    ms.sort(key=lambda x: x["seq"])

    G = nx.DiGraph()
    for m in ms:
        G.add_node(m["id"], **m)

    # Edges: each milestone depends on the one before it (linear chain per template)
    # plus any explicitly listed dependencies
    by_name = {m["name"]: m["id"] for m in ms}
    for m in ms:
        for dep_name in m.get("dependencies", []):
            if dep_name in by_name:
                G.add_edge(by_name[dep_name], m["id"])

    return G


def propagate_delay(
    G: nx.DiGraph,
    trigger_node_id: str,
    extra_delay_days: int,
    contracts: Optional[dict] = None,
) -> dict:
    """
    Simulate adding `extra_delay_days` to `trigger_node_id` and propagate
    forward through all descendants.

    Returns a dict keyed by node_id with:
        original_delay, cascaded_delay, total_delay, new_planned_date,
        financial_impact (if contract supplied)
    """
    results = {}
    topo_nodes = list(nx.topological_sort(G))

    # Index position of the trigger node
    try:
        trigger_pos = topo_nodes.index(trigger_node_id)
    except ValueError:
        return results

    # Carry forward cumulative slip
    cumulative_slip = {n: 0 for n in topo_nodes}
    cumulative_slip[trigger_node_id] = extra_delay_days

    for node_id in topo_nodes[trigger_pos:]:
        node = G.nodes[node_id]
        original_delay = node.get("delay_days", 0)

        # Max slip from any predecessor
        pred_slips = [cumulative_slip.get(p, 0) for p in G.predecessors(node_id)]
        inherited_slip = max(pred_slips) if pred_slips else 0

        if node_id == trigger_node_id:
            total_slip = extra_delay_days
        else:
            total_slip = inherited_slip

        cumulative_slip[node_id] = total_slip

        planned_date = date.fromisoformat(node["planned_date"])
        new_planned_date = planned_date + timedelta(days=total_slip)

        fin_impact = 0
        if contracts and node.get("ld_sensitive") and total_slip > 0:
            # LD triggers only after grace period is fully exhausted (strict >)
            ld_days = max(0, total_slip - contracts.get("ld_threshold_days", 0) - 1)
            weeks = ld_days / 7
            fin_impact = min(
                round(weeks * contracts.get("penalty_per_week", 0)),
                contracts.get("max_ld_cap", 9_999_999),
            )

        if total_slip > 0 or node_id == trigger_node_id:
            results[node_id] = {
                "milestone_name":  node["name"],
                "milestone_type":  node["type"],
                "ld_sensitive":    node["ld_sensitive"],
                "original_delay":  original_delay,
                "cascaded_slip":   total_slip,
                "original_planned_date": str(planned_date),
                "new_planned_date":      str(new_planned_date),
                "financial_impact": fin_impact,
            }

    return results


def get_critical_path(G: nx.DiGraph) -> list[str]:
    """Return node IDs on the longest path (by number of hops)."""
    try:
        return nx.dag_longest_path(G)
    except nx.NetworkXUnfeasible:
        return []


def risk_summary(G: nx.DiGraph, project_id: str) -> dict:
    """Quick risk snapshot for portfolio heat map.

    For active projects: propagates from the in-progress milestone using its
    current delay_days so the heat map reflects real forward-looking exposure.
    """
    _, contracts_raw, _, vendors_raw = _load()
    contract = next((c for c in contracts_raw if c["project_id"] == project_id), {})
    nodes = dict(G.nodes(data=True))

    in_progress_ids = [n for n, d in nodes.items() if d.get("status") == "in_progress"]
    delayed_ids     = [n for n, d in nodes.items() if d.get("delay_days", 0) > 0]
    total_delay     = sum(d.get("delay_days", 0) for _, d in nodes.items())

    fin_exposure = 0

    if in_progress_ids:
        # Forward-looking: propagate from the in-progress milestone
        trigger_id    = in_progress_ids[0]
        trigger_delay = nodes[trigger_id].get("delay_days", 0) or 0
        if trigger_delay > 0:
            prop = propagate_delay(G, trigger_id, trigger_delay, contract)
            fin_exposure = sum(v["financial_impact"] for v in prop.values())
    else:
        # Completed project: sum up actual LD from historical delay_days
        for nid, d in nodes.items():
            if d.get("ld_sensitive") and d.get("delay_days", 0) > 0:
                slip = d["delay_days"]
                ld_days = max(0, slip - contract.get("ld_threshold_days", 0))
                fin_exposure += min(
                    round((ld_days / 7) * contract.get("penalty_per_week", 0)),
                    contract.get("max_ld_cap", 0),
                )

    # Delay probability: fraction of milestones with delay > 0 (for active: weight in-progress)
    delay_prob = round(len(delayed_ids) / max(len(nodes), 1), 2)

    return {
        "project_id":          project_id,
        "total_milestones":    len(nodes),
        "delayed_milestones":  len(delayed_ids),
        "in_progress_count":   len(in_progress_ids),
        "total_delay_days":    total_delay,
        "financial_exposure":  fin_exposure,
        "delay_probability":   delay_prob,
        "critical_path_len":   len(get_critical_path(G)),
        "risk_level":          _risk_level(fin_exposure, contract),
    }


def _risk_level(exposure: float, contract: dict) -> str:
    cap = contract.get("max_ld_cap", 1)
    if cap == 0:
        cap = 1
    ratio = exposure / cap
    if ratio >= 0.35 or exposure >= 300_000:
        return "critical"
    if ratio >= 0.12 or exposure >= 100_000:
        return "high"
    if ratio >= 0.03 or exposure >= 30_000:
        return "medium"
    return "low"
