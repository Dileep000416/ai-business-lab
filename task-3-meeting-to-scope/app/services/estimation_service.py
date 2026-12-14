from typing import Any


# Heuristic development estimates in person-days.
# These are planning ranges, not measured delivery commitments.

FEATURE_ESTIMATES = {
    "product_browsing": (3, 5),
    "category_search": (2, 4),
    "cart": (3, 5),
    "order_placement": (4, 7),
    "product_management": (3, 5),
    "order_management": (3, 5),
    "order_tracking": (3, 5),
    "online_quizzes": (4, 7),
    "student_progress_reports": (3, 5),
    "learning_material_downloads": (1, 2),
    "appointment_cancellation": (2, 4),
    "online_payments": (5, 8),
    "email_confirmations": (1, 2),
    "confirmation_channel": (1, 2),
    "mobile_application": (15, 25),
    "video_consultations": (8, 15),
}


EXCLUDED_CHANGE_TYPES = {
    "removed",
    "out_of_scope",
}


def estimate_feature(feature: dict[str, Any]) -> dict[str, Any]:
    """Return a transparent effort range for one requirement."""

    feature_name = feature.get("feature", "unknown_feature")
    statement = feature.get("statement", feature_name.replace("_", " "))
    change_type = feature.get(
        "change_type",
        feature.get("status", "added")
    )

    if change_type in EXCLUDED_CHANGE_TYPES:
        return {
            "feature": feature_name,
            "statement": statement,
            "change_type": change_type,
            "included_in_estimate": False,
            "reason": "Removed or out-of-scope requirements are not estimated."
        }

    minimum, maximum = FEATURE_ESTIMATES.get(
        feature_name,
        (2, 5)
    )

    return {
        "feature": feature_name,
        "statement": statement,
        "change_type": change_type,
        "included_in_estimate": True,
        "effort": {
            "minimum_person_days": minimum,
            "maximum_person_days": maximum
        },
        "confidence": "low",
        "estimation_method": "rule_based_heuristic",
        "assumptions": [
            "A developer familiar with the existing application is available.",
            "Requirements are sufficiently clear for initial planning.",
            "The estimate excludes major third-party integration delays.",
            "Testing and basic error handling are included."
        ],
        "limitations": [
            "The estimate has not been validated against actual delivery data.",
            "Detailed technical discovery may change the effort range."
        ]
    }


def estimate_features(
    features: list[dict[str, Any]]
) -> dict[str, Any]:
    """Estimate in-scope features and calculate a combined effort range."""

    estimates = [
        estimate_feature(feature)
        for feature in features
    ]

    included = [
        item for item in estimates
        if item["included_in_estimate"]
    ]

    minimum_total = sum(
        item["effort"]["minimum_person_days"]
        for item in included
    )

    maximum_total = sum(
        item["effort"]["maximum_person_days"]
        for item in included
    )

    return {
        "estimates": estimates,
        "summary": {
            "included_feature_count": len(included),
            "excluded_feature_count": len(estimates) - len(included),
            "minimum_person_days": minimum_total,
            "maximum_person_days": maximum_total,
            "confidence": "low",
            "method": "rule_based_heuristic"
        }
    }
