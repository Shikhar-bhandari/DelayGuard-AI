"""
FastAPI application entry point.
Run: uvicorn api.main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import projects, simulate, alerts, narration, agent, feedback

app = FastAPI(
    title="DelayGuard AI",
    description="Agentic project delay & financial impact predictor — CBRE PJM",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(simulate.router)
app.include_router(alerts.router)
app.include_router(narration.router)
app.include_router(agent.router)
app.include_router(feedback.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "DelayGuard AI"}
