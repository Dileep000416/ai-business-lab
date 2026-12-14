import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services.pipeline_service import analyze_project


BASE_DIR = Path(__file__).resolve().parents[1]
PROPOSALS_FILE = BASE_DIR / "data" / "proposals.json"

app = FastAPI(
    title="Meeting-to-Scope API",
    description="Transcript analysis, scope comparison, feasibility review and proposal generation.",
    version="1.0.0"
)


class AnalyzeRequest(BaseModel):
    project_id: str = Field(min_length=1)


class ReviewRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    reviewer: str = Field(min_length=1, max_length=100)
    note: Optional[str] = Field(default=None, max_length=1000)


def load_proposals() -> list[dict]:
    if not PROPOSALS_FILE.exists():
        return []

    with open(PROPOSALS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_proposals(proposals: list[dict]) -> None:
    PROPOSALS_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = PROPOSALS_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(proposals, file, indent=2, ensure_ascii=False)

    temporary_file.replace(PROPOSALS_FILE)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "meeting-to-scope",
        "version": "1.0.0"
    }


@app.post("/analyze")
async def analyze(request: AnalyzeRequest):
    try:
        return await analyze_project(request.project_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        print("Proposal analysis error:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not analyze the project."
        )


@app.get("/proposals")
def get_proposals():
    return {
        "count": len(load_proposals()),
        "proposals": load_proposals()
    }


@app.get("/proposals/{proposal_id}")
def get_proposal(proposal_id: str):
    proposals = load_proposals()

    proposal = next(
        (
            item for item in proposals
            if item["proposal_id"] == proposal_id
        ),
        None
    )

    if proposal is None:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    return proposal


@app.patch("/proposals/{proposal_id}/review")
def review_proposal(proposal_id: str, request: ReviewRequest):
    proposals = load_proposals()

    proposal = next(
        (
            item for item in proposals
            if item["proposal_id"] == proposal_id
        ),
        None
    )

    if proposal is None:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    if proposal["status"] != "pending_review":
        raise HTTPException(
            status_code=409,
            detail="This proposal has already received a review decision."
        )

    reviewed_at = datetime.now(timezone.utc).isoformat()

    proposal["status"] = request.decision
    proposal["review"] = {
        "required": False,
        "reviewer": request.reviewer,
        "decision": request.decision,
        "note": request.note,
        "reviewed_at": reviewed_at
    }

    proposal.setdefault("audit", []).append({
        "event": f"proposal_{request.decision}",
        "timestamp": reviewed_at,
        "actor": request.reviewer,
        "note": request.note
    })

    save_proposals(proposals)

    return {
        "message": "Proposal review decision saved.",
        "proposal_id": proposal_id,
        "status": proposal["status"],
        "review": proposal["review"]
    }
