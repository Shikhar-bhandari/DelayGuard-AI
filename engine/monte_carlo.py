"""
Monte Carlo simulation — runs N iterations of delay propagation with
stochastic delay draws to produce P10 / P50 / P90 financial exposure.
"""

from __future__ import annotations

import random
from typing import Optional

import numpy as np

from engine.dag import build_dag, propagate_delay
from engine.financial import calculate_impact


def run_simulation(
    project_id: str,
    trigger_node_id: str,
    base_delay_days: int,
    contract: dict,
    project: dict,
    n_iterations: int = 5_000,
    seed: Optional[int] = None,
) -> dict:
    """
    For each iteration, sample a delay around base_delay_days (±uncertainty)
    and compute total financial exposure.

    Returns percentile bands and a histogram-ready distribution.
    """
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)

    G = build_dag(project_id)
    exposures = []

    for _ in range(n_iterations):
        # Stochastic delay: log-normal around the base
        sampled_delay = max(0, int(np.random.lognormal(
            mean=np.log(max(base_delay_days, 1)),
            sigma=0.4,
        )))

        prop = propagate_delay(G, trigger_node_id, sampled_delay, contract)
        impact = calculate_impact(prop, contract, project)
        exposures.append(impact["total_exposure"])

    exposures_arr = np.array(exposures)

    # Histogram buckets (for the chart)
    hist_counts, hist_edges = np.histogram(exposures_arr, bins=20)
    histogram = [
        {"range_start": int(hist_edges[i]), "range_end": int(hist_edges[i + 1]),
         "count": int(hist_counts[i])}
        for i in range(len(hist_counts))
    ]

    return {
        "p10":  int(np.percentile(exposures_arr, 10)),
        "p50":  int(np.percentile(exposures_arr, 50)),
        "p90":  int(np.percentile(exposures_arr, 90)),
        "mean": int(np.mean(exposures_arr)),
        "iterations": n_iterations,
        "histogram": histogram,
    }
