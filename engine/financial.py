"""
Financial Impact Calculator — computes penalty exposure, overhead extension,
and total financial risk from a delay propagation result.
"""

from __future__ import annotations


OVERHEAD_RATE_PER_WEEK = {
    "Construction": 12_000,
    "FM":            5_000,
    "IT":            4_000,
}


def calculate_impact(
    propagation_result: dict,
    contract: dict,
    project: dict,
) -> dict:
    """
    Given the output of dag.propagate_delay(), compute the full financial picture.

    Returns:
        ld_penalty       — liquidated damages triggered
        overhead_cost    — extended preliminaries / resource burn
        revenue_at_risk  — delayed billing / invoice milestones
        total_exposure   — sum of all three
        breakdown        — per-milestone detail
    """
    ptype = project.get("type", "Construction")

    ld_penalty = 0
    overhead_days = 0
    breakdown = []

    # Find the max downstream slip (drives overhead calculation)
    max_slip = max(
        (v["cascaded_slip"] for v in propagation_result.values()),
        default=0,
    )

    for node_id, impact in propagation_result.items():
        slip = impact["cascaded_slip"]
        ld   = impact["financial_impact"]
        ld_penalty += ld

        breakdown.append({
            "milestone":        impact["milestone_name"],
            "slip_days":        slip,
            "ld_sensitive":     impact["ld_sensitive"],
            "ld_triggered":     ld > 0,
            "ld_amount":        ld,
            "new_planned_date": impact["new_planned_date"],
        })

    overhead_weeks = max_slip / 7
    overhead_cost  = round(overhead_weeks * OVERHEAD_RATE_PER_WEEK.get(ptype, 8_000))

    # Revenue at risk: proportion of contract value tied to delayed handover milestones
    handover_nodes = [v for v in propagation_result.values()
                      if v["milestone_type"] == "handover" and v["cascaded_slip"] > 0]
    revenue_at_risk = round(
        contract.get("contract_value", 0) * 0.10 * len(handover_nodes)
    )

    total_exposure = ld_penalty + overhead_cost + revenue_at_risk

    return {
        "ld_penalty":      ld_penalty,
        "overhead_cost":   overhead_cost,
        "revenue_at_risk": revenue_at_risk,
        "total_exposure":  total_exposure,
        "max_downstream_slip_days": max_slip,
        "breakdown":       breakdown,
    }


def format_currency(value: float) -> str:
    if value >= 1_000_000:
        return f"${value/1_000_000:.1f}M"
    if value >= 1_000:
        return f"${value/1_000:.0f}K"
    return f"${value:.0f}"
