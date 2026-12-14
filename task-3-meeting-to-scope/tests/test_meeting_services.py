import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from services.transcript_parser import extract_requirements
from services.requirement_comparator import compare_requirements, normalize
from services.estimation_service import estimate_feature, estimate_features
from services.proposal_builder import build_proposal


def item(statement, meeting_id="MEETING-001"):
    return {
        "requirement_id": f"{meeting_id}-R001",
        "statement": statement,
        "meeting_id": meeting_id,
        "evidence": statement
    }


# -------------------------
# Transcript parser tests
# -------------------------

def test_parser_extracts_multiple_sentences():
    result = extract_requirements(
        "Client: We need product browsing. Customer: We also need order tracking.",
        "M1"
    )
    assert len(result) == 2


def test_parser_preserves_meeting_id():
    result = extract_requirements("We need online payments.", "M2")
    assert result[0]["meeting_id"] == "M2"


def test_parser_preserves_original_evidence():
    result = extract_requirements(
        "Client: We need appointment cancellation.",
        "M3"
    )
    assert result[0]["evidence"] == "Client: We need appointment cancellation."


def test_parser_removes_speaker_label_from_statement():
    result = extract_requirements("Client: We need order tracking.", "M4")
    assert result[0]["statement"] == "We need order tracking."


def test_parser_generates_sequential_requirement_ids():
    result = extract_requirements(
        "First requirement. Second requirement.",
        "M5"
    )
    assert [x["requirement_id"] for x in result] == ["M5-R001", "M5-R002"]


def test_parser_handles_empty_transcript():
    assert extract_requirements("", "M6") == []


# -------------------------
# Requirement comparator tests
# -------------------------

def test_normalize_lowercases_and_removes_extra_spaces():
    assert normalize("  ORDER   Tracking  ") == "order tracking"


def test_comparator_detects_added_feature():
    result = compare_requirements(
        [item("The system lets customers browse products.", "BASE")],
        [item("We need order tracking.", "FOLLOW")]
    )
    assert any(x["feature"] == "order_tracking" for x in result["added"])


def test_comparator_detects_explicit_removal():
    result = compare_requirements(
        [item("The platform supports online quizzes.", "BASE")],
        [item("Please remove online quizzes.", "FOLLOW")]
    )
    assert any(x["feature"] == "online_quizzes" for x in result["removed"])


def test_comparator_detects_email_to_sms_change():
    result = compare_requirements(
        [item("The system sends email confirmations.", "BASE")],
        [item("Send SMS notifications instead of email confirmations.", "FOLLOW")]
    )
    assert any(x["feature"] == "confirmation_channel" for x in result["modified"])


def test_comparator_records_email_confirmation_removal():
    result = compare_requirements(
        [item("The system sends email confirmations.", "BASE")],
        [item("Send SMS notifications instead of email confirmations.", "FOLLOW")]
    )
    assert any(x["feature"] == "email_confirmations" for x in result["removed"])


def test_comparator_detects_out_of_scope_request():
    result = compare_requirements(
        [item("The website supports product browsing.", "BASE")],
        [item("A mobile app is not part of the first release.", "FOLLOW")]
    )
    assert len(result["out_of_scope"]) == 1


def test_comparator_retains_existing_feature():
    result = compare_requirements(
        [item("The system lets customers browse products.", "BASE")],
        [item("The system lets customers browse products.", "FOLLOW")]
    )
    assert any(x["feature"] == "product_browsing" for x in result["unchanged"])


def test_comparator_returns_all_five_categories():
    result = compare_requirements([], [])
    assert set(result.keys()) == {
        "added", "removed", "modified", "unchanged", "out_of_scope"
    }


def test_comparator_preserves_evidence_for_added_feature():
    result = compare_requirements(
        [],
        [item("We need online payments.", "FOLLOW")]
    )
    added = next(x for x in result["added"] if x["feature"] == "online_payments")
    assert added["evidence"] == "We need online payments."
    assert added["meeting_id"] == "FOLLOW"


# -------------------------
# Estimation service tests
# -------------------------

def test_estimator_returns_known_feature_range():
    result = estimate_feature({"feature": "order_tracking"})
    assert result["effort"] == {
        "minimum_person_days": 3,
        "maximum_person_days": 5
    }


def test_estimator_uses_fallback_for_unknown_feature():
    result = estimate_feature({"feature": "custom_feature"})
    assert result["effort"]["minimum_person_days"] == 2
    assert result["effort"]["maximum_person_days"] == 5


def test_estimator_excludes_removed_feature():
    result = estimate_feature({
        "feature": "email_confirmations",
        "change_type": "removed"
    })
    assert result["included_in_estimate"] is False


def test_estimator_excludes_out_of_scope_feature():
    result = estimate_feature({
        "feature": "mobile_application",
        "change_type": "out_of_scope"
    })
    assert result["included_in_estimate"] is False


def test_estimator_calculates_combined_effort_range():
    result = estimate_features([
        {"feature": "order_tracking"},
        {"feature": "online_payments"}
    ])
    assert result["summary"]["minimum_person_days"] == 8
    assert result["summary"]["maximum_person_days"] == 13


def test_estimator_counts_included_and_excluded_features():
    result = estimate_features([
        {"feature": "order_tracking"},
        {"feature": "email_confirmations", "change_type": "removed"},
        {"feature": "mobile_application", "change_type": "out_of_scope"}
    ])
    assert result["summary"]["included_feature_count"] == 1
    assert result["summary"]["excluded_feature_count"] == 2


def test_estimator_marks_heuristic_confidence_as_low():
    result = estimate_feature({"feature": "online_payments"})
    assert result["confidence"] == "low"
    assert result["estimation_method"] == "rule_based_heuristic"


# -------------------------
# Proposal builder tests
# -------------------------

def proposal_fixture():
    comparison = {
        "added": [{**item("We need order tracking.", "FOLLOW"), "feature": "order_tracking"}],
        "removed": [],
        "modified": [],
        "unchanged": [],
        "out_of_scope": []
    }
    feasibility = [{
        "feature": "order_tracking",
        "status": "unverified"
    }]
    estimation = estimate_features(comparison["added"])

    return build_proposal(
        project_id="PROJECT-TEST",
        project_name="Test Project",
        baseline_meeting_id="BASE-001",
        follow_up_meeting_id="FOLLOW-001",
        comparison=comparison,
        feasibility=feasibility,
        estimation=estimation
    )


def test_proposal_starts_pending_review():
    assert proposal_fixture()["status"] == "pending_review"


def test_proposal_contains_project_and_meeting_references():
    result = proposal_fixture()
    assert result["project"]["project_id"] == "PROJECT-TEST"
    assert result["project"]["baseline_meeting_id"] == "BASE-001"
    assert result["project"]["follow_up_meeting_id"] == "FOLLOW-001"


def test_proposal_preserves_scope_changes():
    result = proposal_fixture()
    assert result["scope_changes"]["added"][0]["feature"] == "order_tracking"


def test_proposal_flags_unverified_feasibility_risk():
    result = proposal_fixture()
    assert any(
        "not verified" in risk["risk"].lower()
        for risk in result["risks"]
    )


def test_proposal_requires_human_review():
    result = proposal_fixture()
    assert result["review"]["required"] is True
    assert result["review"]["decision"] is None


def test_proposal_creates_audit_entry():
    result = proposal_fixture()
    assert result["audit"][0]["event"] == "proposal_created"
    assert result["audit"][0]["actor"] == "system"


def test_proposal_has_unique_ids():
    first = proposal_fixture()
    second = proposal_fixture()
    assert first["proposal_id"] != second["proposal_id"]

