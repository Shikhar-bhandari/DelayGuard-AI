"""
Shared data loader — reads generated JSON files once and caches in memory.
"""

import json
from functools import lru_cache
from pathlib import Path

DATA = Path("data/generated")


@lru_cache(maxsize=1)
def load_all():
    projects   = json.loads((DATA / "projects.json").read_text())
    contracts  = json.loads((DATA / "contracts.json").read_text())
    milestones = json.loads((DATA / "milestones.json").read_text())
    vendors    = json.loads((DATA / "vendors.json").read_text())
    return projects, contracts, milestones, vendors


def get_project(project_id: str):
    projects, _, _, _ = load_all()
    return next((p for p in projects if p["id"] == project_id), None)


def get_contract(project_id: str):
    _, contracts, _, _ = load_all()
    return next((c for c in contracts if c["project_id"] == project_id), None)


def get_milestones(project_id: str):
    _, _, milestones, _ = load_all()
    ms = [m for m in milestones if m["project_id"] == project_id]
    return sorted(ms, key=lambda x: x["seq"])


def get_vendor(vendor_id) -> dict:
    _, _, _, vendors = load_all()
    return next((v for v in vendors if v["id"] == vendor_id), {})
