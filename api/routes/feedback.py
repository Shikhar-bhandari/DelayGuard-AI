"""
/api/feedback  — PM thumbs-up / thumbs-down on agent recommendations.

Stores feedback in-memory (keyed by project + recommendation type).
In production this would persist to a database for RLHF-style model improvement.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/feedback", tags=["feedback"])

# In-memory store: list of feedback events
# Structure: [{"project_id", "rec_type", "vote", "note", "ts"}, ...]
_feedback_store: list[dict] = []


class FeedbackRequest(BaseModel):
    project_id: str
    rec_type: str   # "scan" | "recover" | "chat" | "narration"
    vote: str       # "up" | "down"
    note: str = ""  # optional free-text comment from PM


@router.post("")
def submit_feedback(req: FeedbackRequest):
    if req.vote not in ("up", "down"):
        raise HTTPException(400, "vote must be 'up' or 'down'")
    if req.rec_type not in ("scan", "recover", "chat", "narration"):
        raise HTTPException(400, "rec_type must be one of: scan, recover, chat, narration")

    _feedback_store.append({
        "project_id": req.project_id,
        "rec_type":   req.rec_type,
        "vote":       req.vote,
        "note":       req.note.strip(),
        "ts":         datetime.now(timezone.utc).isoformat(),
    })
    return {"status": "ok", "total_feedback": len(_feedback_store)}


@router.get("/summary")
def get_feedback_summary():
    """Aggregate vote counts by rec_type — useful for monitoring recommendation quality."""
    summary: dict[str, dict] = defaultdict(lambda: {"up": 0, "down": 0, "total": 0})
    for fb in _feedback_store:
        t = fb["rec_type"]
        summary[t][fb["vote"]] += 1
        summary[t]["total"] += 1

    return {
        "total_feedback": len(_feedback_store),
        "by_type": {
            k: {
                **v,
                "approval_rate": round(v["up"] / v["total"], 2) if v["total"] else None,
            }
            for k, v in summary.items()
        },
    }


@router.get("/{project_id}")
def get_project_feedback(project_id: str):
    """All feedback events for a specific project."""
    events = [fb for fb in _feedback_store if fb["project_id"] == project_id]
    return {"project_id": project_id, "feedback": events, "count": len(events)}
