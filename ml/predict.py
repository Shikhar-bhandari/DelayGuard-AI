"""
Inference — predict delay probability for a single milestone or a batch.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
import numpy as np

from ml.features import MILESTONE_TYPE_ENCODE, PROJECT_TYPE_ENCODE

MODEL_PATH = Path("ml/delay_model.joblib")
_model = None


def _get_model():
    global _model
    if _model is None:
        _model = joblib.load(MODEL_PATH)
    return _model


def predict_milestone(
    milestone: dict,
    project: dict,
    contract: dict,
    vendor: dict,
) -> float:
    """Return delay probability (0–1) for a single milestone."""
    model = _get_model()

    proj_start   = pd.to_datetime(project["start_date"])
    planned_date = pd.to_datetime(milestone["planned_date"])
    days_from_start = (planned_date - proj_start).days

    row = {
        "milestone_type_enc":  MILESTONE_TYPE_ENCODE.get(milestone.get("type", ""), 4),
        "seq":                 milestone.get("seq", 1),
        "ld_sensitive":        int(milestone.get("ld_sensitive", False)),
        "planned_cost_frac":   (milestone.get("planned_cost") or 0) / max(project.get("budget", 1), 1),
        "days_from_start":     days_from_start,
        "typical_duration":    days_from_start / max(milestone.get("seq", 1), 1),
        "project_type_enc":    PROJECT_TYPE_ENCODE.get(project.get("type", ""), 0),
        "budget_log":          np.log1p(project.get("budget", 0)),
        "penalty_per_week":    contract.get("penalty_per_week", 0),
        "ld_threshold_days":   contract.get("ld_threshold_days", 14),
        "vendor_reliability":  vendor.get("reliability_score", 0.75),
        "vendor_avg_delay":    vendor.get("avg_delay_days", 7),
    }

    X = pd.DataFrame([row])
    prob = float(model.predict_proba(X)[0, 1])
    return round(prob, 3)


def predict_project_milestones(
    milestones: list[dict],
    project: dict,
    contract: dict,
    vendor: dict,
) -> list[dict]:
    """Batch predict — returns milestones with added delay_probability field."""
    results = []
    for m in milestones:
        prob = predict_milestone(m, project, contract, vendor)
        results.append({**m, "delay_probability": prob})
    return results
