import json
from pathlib import Path
from typing import Any

from services.transcript_parser import extract_requirements
from services.requirement_comparator import compare_requirements
from services.feasibility_reviewer import review_features
from services.estimation_service import estimate_features
from services.proposal_builder import build_proposal


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_FILE = BASE_DIR / "data" / "sample_meetings.json"
PROPOSALS_FILE = BASE_DIR / "data" / "proposals.json"


def load_projects() -> list[dict[str, Any]]:
    with open(DATA_FILE, "r", encoding="utf-8-sig") as file:
        return json.load(file)


def save_proposal(proposal: dict[str, Any]) -> None:
    PROPOSALS_FILE.parent.mkdir(parents=True, exist_ok=True)

    proposals = []

    if PROPOSALS_FILE.exists():
        with open(PROPOSALS_FILE, "r", encoding="utf-8") as file:
            proposals = json.load(file)

    proposals.append(proposal)

    temporary_file = PROPOSALS_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(proposals, file, indent=2, ensure_ascii=False)

    temporary_file.replace(PROPOSALS_FILE)


async def analyze_project(project_id: str) -> dict[str, Any]:
    projects = load_projects()

    project = next(
        (item for item in projects if item["project_id"] == project_id),
        None
    )

    if project is None:
        raise ValueError(f"Project not found: {project_id}")

    baseline = extract_requirements(
        project["baseline"]["transcript"],
        project["baseline"]["meeting_id"]
    )

    follow_up = extract_requirements(
        project["follow_up"]["transcript"],
        project["follow_up"]["meeting_id"]
    )

    comparison = compare_requirements(baseline, follow_up)

    feasibility_features = []

    for item in comparison["added"]:
        feasibility_features.append({
            "feature": item["feature"],
            "statement": item["statement"]
        })

    for item in comparison["modified"]:
        feasibility_features.append({
            "feature": item["feature"],
            "statement": (
                f"Change {item.get('feature', 'requirement')} "
                f"from {item.get('previous_value', 'previous value')} "
                f"to {item.get('new_value', 'new value')}. "
                f"Evidence: {item.get('evidence', '')}"
            )
        })

    feasibility = await review_features(feasibility_features)

    estimation_features = []

    for item in comparison["added"]:
        estimation_features.append({
            "feature": item["feature"],
            "statement": item["statement"],
            "change_type": "added"
        })

    for item in comparison["modified"]:
        estimation_features.append({
            "feature": item["feature"],
            "statement": item.get("evidence", "Modified requirement"),
            "change_type": "modified"
        })

    for item in comparison["removed"]:
        estimation_features.append({
            "feature": item.get("feature", "removed_requirement"),
            "statement": item.get("statement", "Removed requirement"),
            "change_type": "removed"
        })

    for index, item in enumerate(comparison["out_of_scope"], start=1):
        estimation_features.append({
            "feature": f"out_of_scope_request_{index}",
            "statement": item["statement"],
            "change_type": "out_of_scope"
        })

    estimation = estimate_features(estimation_features)

    proposal = build_proposal(
        project_id=project["project_id"],
        project_name=project["client"],
        baseline_meeting_id=project["baseline"]["meeting_id"],
        follow_up_meeting_id=project["follow_up"]["meeting_id"],
        comparison=comparison,
        feasibility=feasibility,
        estimation=estimation
    )

    proposal["requirements"] = {
        "baseline_count": len(baseline),
        "follow_up_count": len(follow_up),
        "baseline_evidence": baseline,
        "follow_up_evidence": follow_up
    }

    save_proposal(proposal)

    return proposal
