from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def build_proposal(
    project_id: str,
    project_name: str,
    baseline_meeting_id: str,
    follow_up_meeting_id: str,
    comparison: dict[str, list[dict[str, Any]]],
    feasibility: list[dict[str, Any]],
    estimation: dict[str, Any]
) -> dict[str, Any]:
    """Assemble a traceable project scope proposal for human review."""

    risks = []

    unverified = [
        item for item in feasibility
        if item.get("status") == "unverified"
    ]

    if unverified:
        risks.append({
            "risk": "Technical feasibility is not verified.",
            "details": (
                "The Knowledge Brain returned mock or insufficiently "
                "verified results. Human technical review is required."
            ),
            "affected_features": [
                item.get("feature") for item in unverified
            ]
        })

    if comparison.get("out_of_scope"):
        risks.append({
            "risk": "Out-of-scope requests require separate agreement.",
            "details": (
                "These requests are documented but excluded from "
                "the proposed release."
            )
        })

    if estimation["summary"]["confidence"] == "low":
        risks.append({
            "risk": "Effort estimates have low confidence.",
            "details": (
                "Estimates use rule-based planning ranges and need "
                "technical validation."
            )
        })

    return {
        "proposal_id": str(uuid4()),
        "project": {
            "project_id": project_id,
            "project_name": project_name,
            "baseline_meeting_id": baseline_meeting_id,
            "follow_up_meeting_id": follow_up_meeting_id
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "pending_review",
        "scope_changes": {
            "added": comparison.get("added", []),
            "removed": comparison.get("removed", []),
            "modified": comparison.get("modified", []),
            "unchanged": comparison.get("unchanged", []),
            "out_of_scope": comparison.get("out_of_scope", [])
        },
        "feasibility_reviews": feasibility,
        "estimation": estimation,
        "assumptions": [
            "The baseline transcript represents the initially agreed scope.",
            "The follow-up transcript represents the latest client changes.",
            "Rule-based comparison may require human correction.",
            "Technical feasibility must be confirmed before commitment.",
            "Effort estimates are preliminary person-day ranges."
        ],
        "risks": risks,
        "review": {
            "required": True,
            "reviewer": None,
            "decision": None,
            "note": None,
            "reviewed_at": None
        },
        "audit": [
            {
                "event": "proposal_created",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "actor": "system"
            }
        ]
    }
