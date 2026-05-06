"""
Agent routes — three agentic AI endpoints:

  GET  /agent/scan          Option C: proactive portfolio scan
  POST /agent/recover       Option A: recovery plan with simulation loop
  POST /agent/chat          Option B: conversational risk copilot
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List

from api.store import load_all, get_project
from engine.dag import build_dag, risk_summary
from genai.agent import scan_projects, recover_project, chat_with_project

def _get_active_projects():
    projects, _, _, _ = load_all()
    return [p for p in projects if p.get("status") == "active"]

router = APIRouter(prefix="/agent", tags=["agent"])


class RecoverRequest(BaseModel):
    project_id: str


class ChatMessage(BaseModel):
    role: str       # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    project_id: str
    messages: List[ChatMessage]


# ── Option C: Proactive scan ──────────────────────────────────────────────────

@router.get("/scan")
def agent_scan():
    """Scan all active projects and return agent-prioritised risk summary."""
    active = _get_active_projects()

    # Enrich with live risk data
    enriched = []
    for p in active:
        try:
            G  = build_dag(p["id"])
            rs = risk_summary(G, p["id"])
            enriched.append({
                **p,
                "risk_level":        rs.get("risk_level", "low"),
                "financial_exposure": rs.get("financial_exposure", 0),
            })
        except Exception:
            enriched.append({**p, "risk_level": "low", "financial_exposure": 0})

    enriched.sort(key=lambda x: x["financial_exposure"], reverse=True)
    return scan_projects(enriched)


# ── Option A: Recovery plan ───────────────────────────────────────────────────

@router.post("/recover")
def agent_recover(req: RecoverRequest):
    """Generate an AI recovery plan by simulating mitigation scenarios."""
    if not get_project(req.project_id):
        raise HTTPException(404, "Project not found")
    return recover_project(req.project_id)


# ── Option B: Conversational copilot ─────────────────────────────────────────

@router.post("/chat")
def agent_chat(req: ChatRequest):
    """Conversational risk copilot — answer PM questions about a project or portfolio."""
    if req.project_id != "portfolio" and not get_project(req.project_id):
        raise HTTPException(404, "Project not found")
    messages = [{"role": m.role, "content": m.content} for m in req.messages]
    return chat_with_project(req.project_id, messages)
