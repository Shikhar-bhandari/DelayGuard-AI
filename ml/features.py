"""
Feature engineering for the delay probability model.
Input: milestones from historical completed projects.
Output: a feature matrix ready for XGBoost.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import numpy as np

DATA = Path("data/generated")

MILESTONE_TYPE_ENCODE = {
    "design": 0, "permitting": 1, "procurement": 2,
    "construction": 3, "compliance": 4, "it": 5,
    "transition": 6, "handover": 7,
}

PROJECT_TYPE_ENCODE = {"Construction": 0, "FM": 1, "IT": 2}


def build_feature_matrix(split: str = "train") -> tuple[pd.DataFrame, pd.Series]:
    """
    Returns (X, y) where y = 1 if milestone delayed >0 days, else 0.
    split='train'  → historical completed projects
    split='all'    → all projects
    """
    projects   = json.loads((DATA / "projects.json").read_text())
    milestones = json.loads((DATA / "milestones.json").read_text())
    contracts  = json.loads((DATA / "contracts.json").read_text())
    vendors    = json.loads((DATA / "vendors.json").read_text())

    proj_map     = {p["id"]: p for p in projects}
    contract_map = {c["project_id"]: c for c in contracts}
    vendor_map   = {v["id"]: v for v in vendors}

    if split == "train":
        valid_pids = {p["id"] for p in projects if p["status"] == "completed"}
    else:
        valid_pids = {p["id"] for p in projects}

    rows = []
    for m in milestones:
        pid = m["project_id"]
        if pid not in valid_pids:
            continue
        if m["status"] not in ("completed",):
            continue

        proj    = proj_map[pid]
        contract = contract_map.get(pid, {})
        vendor   = vendor_map.get(m.get("vendor_id"), {})

        planned_date = pd.to_datetime(m["planned_date"])
        proj_start   = pd.to_datetime(proj["start_date"])
        days_from_start = (planned_date - proj_start).days

        rows.append({
            # Milestone features
            "milestone_type_enc":  MILESTONE_TYPE_ENCODE.get(m["type"], 4),
            "seq":                 m["seq"],
            "ld_sensitive":        int(m.get("ld_sensitive", False)),
            "planned_cost_frac":   (m.get("planned_cost") or 0) / max(proj.get("budget", 1), 1),
            "days_from_start":     days_from_start,
            "typical_duration":    (planned_date - proj_start).days / max(m["seq"], 1),

            # Project features
            "project_type_enc":    PROJECT_TYPE_ENCODE.get(proj["type"], 0),
            "budget_log":          np.log1p(proj.get("budget", 0)),

            # Contract features
            "penalty_per_week":    contract.get("penalty_per_week", 0),
            "ld_threshold_days":   contract.get("ld_threshold_days", 14),

            # Vendor features
            "vendor_reliability":  vendor.get("reliability_score", 0.75),
            "vendor_avg_delay":    vendor.get("avg_delay_days", 7),

            # Target
            "delayed":             int((m.get("delay_days") or 0) > 0),
            "delay_days":          m.get("delay_days") or 0,
        })

    df = pd.DataFrame(rows)

    feature_cols = [
        "milestone_type_enc", "seq", "ld_sensitive", "planned_cost_frac",
        "days_from_start", "typical_duration", "project_type_enc", "budget_log",
        "penalty_per_week", "ld_threshold_days", "vendor_reliability", "vendor_avg_delay",
    ]
    X = df[feature_cols]
    y = df["delayed"]
    return X, y
