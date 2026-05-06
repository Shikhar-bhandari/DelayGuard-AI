# DelayGuard AI

Agentic project delay and financial impact predictor built for CBRE's PJM platform. Monitors project schedules, propagates delay cascades through milestone dependency graphs, quantifies financial exposure (LD penalties, overhead, revenue at risk), and generates AI-powered impact narratives.

---

## Architecture

```
delayguard-ai/
├── api/              # FastAPI backend
│   ├── main.py       # App entrypoint + CORS
│   ├── store.py      # In-memory data loader (lru_cache)
│   └── routes/       # projects, simulate, alerts, narration
├── engine/           # Core domain logic
│   ├── dag.py        # NetworkX DAG + delay propagation
│   ├── financial.py  # LD, overhead, revenue-at-risk calc
│   └── monte_carlo.py# Log-normal simulation, P10/P50/P90
├── ml/               # XGBoost delay probability model
│   ├── features.py   # Feature engineering
│   ├── train.py      # Training script
│   └── predict.py    # Inference helpers
├── genai/
│   └── narrator.py   # Groq → Claude → template fallback
├── scripts/
│   └── generate_data.py  # Synthetic data generator
├── dashboard/        # React + Vite frontend
│   └── src/
│       ├── pages/    # Portfolio, ProjectDetail, WhatIf, Alerts
│       └── components/
└── data/
    └── generated/    # JSON data files (output of generate_data.py)
```

---

## Prerequisites

- Python 3.11+
- Node.js 18+ and npm

---

## Setup from Scratch

### 1. Clone / enter the project

```bash
cd ~/delayguard-ai
```

### 2. Python environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Environment variables (optional — needed for live AI narration)

```bash
cp .env.example .env
```

Edit `.env` and add at least one key:

```
GROQ_API_KEY=your_key_here        # Free at console.groq.com — Llama 3.1 70B
# ANTHROPIC_API_KEY=your_key_here  # Alternative: claude-sonnet-4-6
```

> Without any key the app works fully — narration uses the built-in deterministic template.

### 4. Generate synthetic data

```bash
python scripts/generate_data.py
```

Outputs to `data/generated/`:
- `projects.json` — 374 projects (4 scripted demo + 20 active filler + 350 historical)
- `contracts.json` — LD clauses, contract values, penalty rates
- `milestones.json` — ~3,256 milestones across all projects
- `vendors.json` — 15 vendors with reliability scores

### 5. Train the ML model

```bash
python -m ml.train
```

Trains an XGBoost delay-probability classifier on historical data. Saves model to `ml/delay_model.joblib`. Expected test AUC ~0.58.

### 6. Install frontend dependencies

```bash
cd dashboard
npm install
cd ..
```

---

## Running the App

Open two terminals.

**Terminal 1 — Backend (FastAPI)**

```bash
cd ~/delayguard-ai
source venv/bin/activate
uvicorn api.main:app --reload --port 8000
```

API available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

**Terminal 2 — Frontend (React + Vite)**

```bash
cd ~/delayguard-ai/dashboard
npm run dev
```

Dashboard at `http://localhost:5173`.

---

## Key Pages

| Route | Description |
|---|---|
| `/` | Portfolio — KPI strip, project grid sorted by financial exposure |
| `/project/:id` | Project detail — DAG, Monte Carlo chart, cascade chain, AI narrative |
| `/project/:id/whatif` | What-If Simulator — adjust delay on any milestone, see P10/P50/P90 |
| `/alerts` | Escalated alerts sorted by risk level and exposure |

---

## Demo Projects

Four scripted scenarios that showcase the full risk cascade. Look for the "DEMO" badge on the portfolio page.

| ID | Name | Trigger | Exposure |
|---|---|---|---|
| demo-001 | London HQ Fit-Out | Permit Approval +21d | ~$300K+ critical |
| demo-002 | Manchester Data Centre | Structural Steel +28d | ~$200K high |
| demo-003 | Edinburgh FM Contract | Mobilisation +14d | ~$80K medium |
| demo-004 | Bristol Office Refresh | Permit +14d (tight LD) | ~$50K high |

---

## API Endpoints

```
GET  /projects              # Active projects sorted by exposure
GET  /projects/{id}         # Full project detail with DAG + Monte Carlo
POST /simulate              # What-If scenario: {project_id, milestone_id, delay_days}
GET  /alerts                # All elevated-risk alerts with escalation status
GET  /narration/{id}        # AI-generated impact narrative (Groq/Claude/template)
GET  /health                # Health check
```

---

## Troubleshooting

**Port 8000 already in use**

```bash
lsof -ti:8000 | xargs kill -9
```

**Model file missing**

```bash
python -m ml.train
```

**Data files missing**

```bash
python scripts/generate_data.py
```

**Frontend not connecting to backend**

Ensure the backend is running on port 8000. CORS is pre-configured for `localhost:5173` and `localhost:3000`.
