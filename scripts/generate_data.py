"""
Generate all dummy data for DelayGuard AI:
  - 350 completed historical projects (ML training corpus)
  - 24 active demo projects (4 scripted case studies + 20 realistic)

Run:  python scripts/generate_data.py
Output: data/generated/*.json
"""

import json
import random
import uuid
from datetime import date, timedelta
from pathlib import Path

import numpy as np

random.seed(42)
np.random.seed(42)

OUT = Path("data/generated")
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

REGIONS = ["Singapore", "Kuala Lumpur", "Sydney", "Hong Kong", "Tokyo", "Mumbai", "Dubai", "London"]
CLIENTS = [
    "Temasek Holdings", "DBS Bank", "Singtel", "CapitaLand", "Standard Chartered",
    "HSBC", "JP Morgan", "Google APAC", "Microsoft", "Prudential",
    "Shell", "BP", "Unilever", "Siemens", "Grab",
]
PROJECT_TYPES = ["Construction", "FM", "IT"]

MILESTONE_TEMPLATES = {
    "Construction": [
        {"name": "Design Freeze",           "type": "design",       "seq": 1, "typical_duration": 30,  "ld_sensitive": False},
        {"name": "Permit Submission",        "type": "permitting",   "seq": 2, "typical_duration": 14,  "ld_sensitive": False},
        {"name": "Permit Approval",          "type": "permitting",   "seq": 3, "typical_duration": 45,  "ld_sensitive": True},
        {"name": "Contractor Mobilisation",  "type": "procurement",  "seq": 4, "typical_duration": 14,  "ld_sensitive": False},
        {"name": "Structural Works",         "type": "construction", "seq": 5, "typical_duration": 60,  "ld_sensitive": False},
        {"name": "MEP Rough-In",             "type": "construction", "seq": 6, "typical_duration": 45,  "ld_sensitive": False},
        {"name": "Building Inspections",     "type": "compliance",   "seq": 7, "typical_duration": 21,  "ld_sensitive": True},
        {"name": "FF&E Delivery",            "type": "procurement",  "seq": 8, "typical_duration": 30,  "ld_sensitive": False},
        {"name": "Practical Completion",     "type": "handover",     "seq": 9, "typical_duration": 14,  "ld_sensitive": True},
        {"name": "Client Handover",          "type": "handover",    "seq": 10, "typical_duration": 7,   "ld_sensitive": True},
    ],
    "FM": [
        {"name": "Contract Award",           "type": "procurement",  "seq": 1, "typical_duration": 21,  "ld_sensitive": False},
        {"name": "Incumbent Wind-Down",      "type": "transition",   "seq": 2, "typical_duration": 30,  "ld_sensitive": False},
        {"name": "Knowledge Transfer",       "type": "transition",   "seq": 3, "typical_duration": 21,  "ld_sensitive": True},
        {"name": "TUPE Completion",          "type": "compliance",   "seq": 4, "typical_duration": 30,  "ld_sensitive": True},
        {"name": "Systems Integration",      "type": "it",           "seq": 5, "typical_duration": 14,  "ld_sensitive": False},
        {"name": "Soft Services Go-Live",    "type": "handover",     "seq": 6, "typical_duration": 7,   "ld_sensitive": True},
        {"name": "Hard Services Go-Live",    "type": "handover",     "seq": 7, "typical_duration": 7,   "ld_sensitive": True},
        {"name": "SLA Commencement",         "type": "handover",     "seq": 8, "typical_duration": 1,   "ld_sensitive": True},
    ],
    "IT": [
        {"name": "Requirements Sign-Off",    "type": "design",       "seq": 1, "typical_duration": 14,  "ld_sensitive": False},
        {"name": "Procurement / PO Raised",  "type": "procurement",  "seq": 2, "typical_duration": 7,   "ld_sensitive": False},
        {"name": "Equipment Delivery",       "type": "procurement",  "seq": 3, "typical_duration": 60,  "ld_sensitive": True},
        {"name": "Infrastructure Build",     "type": "construction", "seq": 4, "typical_duration": 21,  "ld_sensitive": False},
        {"name": "Network Configuration",    "type": "it",           "seq": 5, "typical_duration": 14,  "ld_sensitive": False},
        {"name": "UAT",                      "type": "compliance",   "seq": 6, "typical_duration": 14,  "ld_sensitive": True},
        {"name": "User Training",            "type": "transition",   "seq": 7, "typical_duration": 7,   "ld_sensitive": False},
        {"name": "Business Go-Live",         "type": "handover",     "seq": 8, "typical_duration": 1,   "ld_sensitive": True},
    ],
}

VENDOR_POOL = [
    {"name": "BuildRight Asia",        "category": "Construction", "reliability_score": 0.82, "avg_delay_days": 6},
    {"name": "PrimeBuild Contractors", "category": "Construction", "reliability_score": 0.71, "avg_delay_days": 11},
    {"name": "Apex Civil Works",       "category": "Construction", "reliability_score": 0.88, "avg_delay_days": 4},
    {"name": "Griffin MEP Services",   "category": "MEP",          "reliability_score": 0.79, "avg_delay_days": 8},
    {"name": "TechnoMEP Sdn Bhd",      "category": "MEP",          "reliability_score": 0.65, "avg_delay_days": 14},
    {"name": "Schneider Electric",     "category": "Equipment",    "reliability_score": 0.91, "avg_delay_days": 3},
    {"name": "Vertiv Systems",         "category": "Equipment",    "reliability_score": 0.84, "avg_delay_days": 5},
    {"name": "CoolTech HVAC",          "category": "Equipment",    "reliability_score": 0.60, "avg_delay_days": 18},
    {"name": "ISS Facilities",         "category": "FM",           "reliability_score": 0.87, "avg_delay_days": 4},
    {"name": "OCS Group",              "category": "FM",           "reliability_score": 0.75, "avg_delay_days": 9},
    {"name": "Sodexo APAC",            "category": "FM",           "reliability_score": 0.80, "avg_delay_days": 6},
    {"name": "Cisco Systems",          "category": "IT",           "reliability_score": 0.93, "avg_delay_days": 2},
    {"name": "Dell Technologies",      "category": "IT",           "reliability_score": 0.88, "avg_delay_days": 5},
    {"name": "NetConnect Solutions",   "category": "IT",           "reliability_score": 0.68, "avg_delay_days": 13},
    {"name": "Infra-IT Pte Ltd",       "category": "IT",           "reliability_score": 0.72, "avg_delay_days": 10},
]

VENDOR_BY_CATEGORY = {
    "Construction": [v for v in VENDOR_POOL if v["category"] in ("Construction", "MEP")],
    "FM":           [v for v in VENDOR_POOL if v["category"] in ("FM", "Construction")],
    "IT":           [v for v in VENDOR_POOL if v["category"] in ("IT", "Equipment")],
}

ROOT_CAUSES = [
    "Weather delay", "Permitting backlog", "Vendor lead time exceeded",
    "Subcontractor default", "Design change", "Supply chain disruption",
    "Resource unavailability", "Regulatory change", "Client scope change",
    "Equipment failure", "Labour dispute", "Cash flow issue",
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def rand_date(start: date, spread_days: int) -> date:
    return start + timedelta(days=random.randint(0, spread_days))


def delay_days_from_dist(reliability_score: float) -> int:
    """
    Weibull-inspired delay: unreliable vendors have heavier tails.
    reliability_score 1.0 = almost never delays; 0.5 = frequently delays.
    """
    if random.random() < reliability_score:
        return 0  # on time
    # Shape/scale tuned so avg aligns with vendor avg_delay_days
    shape = 1.5
    scale = (1 - reliability_score) * 25
    return max(1, int(np.random.weibull(shape) * scale))


def build_milestone_chain(project_id: str, project_type: str, project_start: date,
                          budget: float, vendor: dict, completed: bool,
                          override_delays: dict = None) -> list:
    """
    Build an ordered milestone list with realistic dates and optional forced delays.
    override_delays: {seq: delay_days} for scripted demo projects.
    """
    templates = MILESTONE_TEMPLATES[project_type]
    milestones = []
    current_date = project_start

    for t in templates:
        planned_date = current_date + timedelta(days=t["typical_duration"])

        if completed:
            if override_delays and t["seq"] in override_delays:
                actual_delay = override_delays[t["seq"]]
            else:
                actual_delay = delay_days_from_dist(vendor["reliability_score"])
            actual_date = planned_date + timedelta(days=actual_delay)
            status = "completed"
        else:
            actual_delay = None
            actual_date = None
            # For active projects: first two milestones completed, seq==3 in-progress, rest upcoming
            if t["seq"] <= 2:
                actual_delay = delay_days_from_dist(vendor["reliability_score"])
                actual_date = planned_date + timedelta(days=actual_delay)
                status = "completed"
            elif t["seq"] == 3:
                status = "in_progress"
                # For scripted demo projects, embed the known delay so propagation is realistic
                if override_delays and t["seq"] in override_delays:
                    actual_delay = override_delays[t["seq"]]
            else:
                status = "upcoming"

        cost_weight = random.uniform(0.05, 0.20)
        planned_cost = round(budget * cost_weight, 2)
        actual_cost = round(planned_cost * random.uniform(0.9, 1.3), 2) if status == "completed" else None

        milestones.append({
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "name": t["name"],
            "type": t["type"],
            "seq": t["seq"],
            "ld_sensitive": t["ld_sensitive"],
            "planned_date": str(planned_date),
            "actual_date": str(actual_date) if actual_date else None,
            "delay_days": actual_delay if actual_delay is not None else 0,
            "status": status,
            "planned_cost": planned_cost,
            "actual_cost": actual_cost,
            "vendor_id": None,  # filled in caller
            "dependencies": [templates[t["seq"] - 2]["name"]] if t["seq"] > 1 else [],
        })

        # Next milestone starts from actual completion date
        end_date = actual_date if actual_date else planned_date
        current_date = end_date

    return milestones


# ---------------------------------------------------------------------------
# 4 Scripted demo projects
# ---------------------------------------------------------------------------

DEMO_PROJECTS = [
    {
        "id": "demo-001",
        "name": "Marina Bay Office Fit-Out",
        "type": "Construction",
        "client": "DBS Bank",
        "region": "Singapore",
        "budget": 2_800_000,
        "penalty_per_week": 45_000,
        "ld_threshold_days": 14,
        "max_ld_cap": 280_000,
        "description": "50,000 sqft premium office fit-out across floors 28–32, Marina Bay Financial Centre.",
        "vendor_idx": 1,  # PrimeBuild — low reliability
        # seq: delay_days — permitting slips 21 days, cascades downstream
        "override_delays": {3: 21, 4: 7, 5: 5, 6: 5, 7: 10, 8: 7, 9: 14, 10: 14},
        "story": "3-week permitting delay → 14-day handover slip → $180K LD triggered",
    },
    {
        "id": "demo-002",
        "name": "Tier-3 Data Centre — Kuala Lumpur",
        "type": "Construction",
        "client": "Telekom Malaysia",
        "region": "Kuala Lumpur",
        "budget": 8_500_000,
        "penalty_per_week": 85_000,
        "ld_threshold_days": 7,
        "max_ld_cap": 850_000,
        "description": "New-build Tier-3 data centre, 2MW IT load capacity, 18-month programme.",
        "vendor_idx": 7,  # CoolTech HVAC — very low reliability
        # PO raised late → equipment delayed 18 days → cascades to commissioning and handover
        "override_delays": {3: 18, 4: 14, 5: 10, 6: 8, 7: 12, 8: 0, 9: 21, 10: 21},
        "story": "Equipment PO placed late → 18-day delivery slip → $500K penalty + $200K/week downtime",
    },
    {
        "id": "demo-003",
        "name": "APAC FM Transition — Prudential HQ",
        "type": "FM",
        "client": "Prudential",
        "region": "Hong Kong",
        "budget": 1_200_000,
        "penalty_per_week": 20_000,
        "ld_threshold_days": 7,
        "max_ld_cap": 120_000,
        "description": "FM contract transition: incumbent OCS replaced by ISS across 6 floors, 42,000 sqft.",
        "vendor_idx": 9,  # OCS — medium-low reliability (incumbent underperforming)
        "override_delays": {2: 10, 3: 14, 4: 10, 5: 7, 6: 14, 7: 14, 8: 14},
        "story": "Incumbent underperformance in wind-down → knowledge transfer incomplete → $80K service credits",
    },
    {
        "id": "demo-004",
        "name": "Enterprise IT Rollout — CBD Tower",
        "type": "IT",
        "client": "Standard Chartered",
        "region": "Singapore",
        "budget": 1_800_000,
        "penalty_per_week": 30_000,
        "ld_threshold_days": 7,
        "max_ld_cap": 180_000,
        "description": "Network infrastructure refresh and workstation deployment, 1,200 seats across 14 floors.",
        "vendor_idx": 13,  # NetConnect — low reliability
        "override_delays": {3: 14, 4: 10, 5: 7, 6: 7, 7: 5, 8: 14},
        "story": "Network vendor delayed 14 days → UAT pushed → go-live missed → $120K penalty",
    },
]


def build_demo_project(spec: dict) -> tuple:
    vendor = VENDOR_POOL[spec["vendor_idx"]]
    start = date.today() - timedelta(days=random.randint(60, 120))
    project_id = spec["id"]

    project = {
        "id": project_id,
        "name": spec["name"],
        "type": spec["type"],
        "client": spec["client"],
        "region": spec["region"],
        "budget": spec["budget"],
        "start_date": str(start),
        "vendor_id": spec["vendor_idx"],
        "is_demo": True,
        "story": spec["story"],
        "status": "active",
    }

    contract = {
        "project_id": project_id,
        "penalty_per_week": spec["penalty_per_week"],
        "ld_threshold_days": spec["ld_threshold_days"],
        "max_ld_cap": spec["max_ld_cap"],
        "handover_date": str(start + timedelta(days=180)),
        "contract_value": spec["budget"],
    }

    milestones = build_milestone_chain(
        project_id, spec["type"], start, spec["budget"],
        vendor, completed=False, override_delays=spec["override_delays"]
    )
    for m in milestones:
        m["vendor_id"] = spec["vendor_idx"]

    return project, contract, milestones


# ---------------------------------------------------------------------------
# 20 filler active projects
# ---------------------------------------------------------------------------

def build_filler_active_projects(n: int = 20) -> tuple:
    projects, contracts, milestones = [], [], []
    start_base = date.today() - timedelta(days=120)

    for i in range(n):
        ptype = random.choice(PROJECT_TYPES)
        vendor = random.choice(VENDOR_BY_CATEGORY[ptype])
        vendor_idx = VENDOR_POOL.index(vendor)
        budget = random.randint(500_000, 10_000_000)
        start = rand_date(start_base, 90)
        pid = f"active-{i+1:03d}"

        projects.append({
            "id": pid,
            "name": f"{random.choice(REGIONS)} {ptype} Project {i+1:02d}",
            "type": ptype,
            "client": random.choice(CLIENTS),
            "region": random.choice(REGIONS),
            "budget": budget,
            "start_date": str(start),
            "vendor_id": vendor_idx,
            "is_demo": False,
            "story": None,
            "status": "active",
        })

        contracts.append({
            "project_id": pid,
            "penalty_per_week": round(budget * random.uniform(0.008, 0.02)),
            "ld_threshold_days": random.choice([7, 10, 14, 21]),
            "max_ld_cap": round(budget * random.uniform(0.08, 0.15)),
            "handover_date": str(start + timedelta(days=random.randint(120, 365))),
            "contract_value": budget,
        })

        ms = build_milestone_chain(pid, ptype, start, budget, vendor, completed=False)
        for m in ms:
            m["vendor_id"] = vendor_idx
        milestones.extend(ms)

    return projects, contracts, milestones


# ---------------------------------------------------------------------------
# 350 completed historical projects (training corpus)
# ---------------------------------------------------------------------------

def build_historical_projects(n: int = 350) -> tuple:
    projects, contracts, milestones = [], [], []
    start_base = date(2020, 1, 1)

    for i in range(n):
        ptype = random.choice(PROJECT_TYPES)
        vendor = random.choice(VENDOR_POOL)
        vendor_idx = VENDOR_POOL.index(vendor)
        budget = random.randint(300_000, 15_000_000)
        start = rand_date(start_base, 365 * 3)
        pid = f"hist-{i+1:04d}"

        projects.append({
            "id": pid,
            "name": f"Historical {ptype} Project {i+1:04d}",
            "type": ptype,
            "client": random.choice(CLIENTS),
            "region": random.choice(REGIONS),
            "budget": budget,
            "start_date": str(start),
            "vendor_id": vendor_idx,
            "is_demo": False,
            "story": None,
            "status": "completed",
        })

        contracts.append({
            "project_id": pid,
            "penalty_per_week": round(budget * random.uniform(0.005, 0.02)),
            "ld_threshold_days": random.choice([7, 10, 14, 21]),
            "max_ld_cap": round(budget * random.uniform(0.08, 0.15)),
            "handover_date": str(start + timedelta(days=random.randint(90, 540))),
            "contract_value": budget,
        })

        ms = build_milestone_chain(pid, ptype, start, budget, vendor, completed=True)
        for m in ms:
            m["vendor_id"] = vendor_idx
        milestones.extend(ms)

    return projects, contracts, milestones


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    all_projects, all_contracts, all_milestones = [], [], []

    # --- Demo projects ---
    print("Building 4 scripted demo projects...")
    for spec in DEMO_PROJECTS:
        p, c, ms = build_demo_project(spec)
        all_projects.append(p)
        all_contracts.append(c)
        all_milestones.extend(ms)

    # --- Filler active projects ---
    print("Building 20 filler active projects...")
    fps, fcs, fms = build_filler_active_projects(20)
    all_projects.extend(fps)
    all_contracts.extend(fcs)
    all_milestones.extend(fms)

    # --- Historical ---
    print("Building 350 historical projects (training corpus)...")
    hps, hcs, hms = build_historical_projects(350)
    all_projects.extend(hps)
    all_contracts.extend(hcs)
    all_milestones.extend(hms)

    # --- Vendors ---
    vendors = [{"id": i, **v} for i, v in enumerate(VENDOR_POOL)]

    # --- Write ---
    files = {
        "projects.json":   all_projects,
        "contracts.json":  all_contracts,
        "milestones.json": all_milestones,
        "vendors.json":    vendors,
    }

    for fname, data in files.items():
        path = OUT / fname
        path.write_text(json.dumps(data, indent=2))
        print(f"  Wrote {len(data):>5} records → {path}")

    # Summary
    active   = [p for p in all_projects if p["status"] == "active"]
    hist     = [p for p in all_projects if p["status"] == "completed"]
    demo     = [p for p in all_projects if p["is_demo"]]
    print(f"\nDone. {len(all_projects)} projects total "
          f"({len(demo)} demo, {len(active)-len(demo)} filler active, {len(hist)} historical) "
          f"| {len(all_milestones)} milestones")


if __name__ == "__main__":
    main()
