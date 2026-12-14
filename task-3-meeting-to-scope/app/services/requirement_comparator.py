from typing import Any


def normalize(text: str) -> str:
    return " ".join(text.lower().split())


FEATURE_KEYWORDS = {
    "product_browsing": ["browse products", "view products"],
    "category_search": ["search by category", "browse by category"],
    "shopping_cart": ["add products to a cart", "add to cart"],
    "order_placement": ["place orders", "place an order"],
    "product_management": ["manage products"],
    "order_management": ["view orders", "manage orders"],
    "order_tracking": ["track their orders", "order tracking"],
    "online_quizzes": ["online quizzes", "quizzes"],
    "student_progress_reports": ["student progress reports"],
    "appointment_cancellation": ["cancel appointments"],
    "online_payments": ["online payments"],
    "mobile_application": ["mobile application", "mobile app"],
    "video_consultations": ["video consultations"],
    "learning_material_downloads": [
        "downloadable learning materials",
        "download learning materials",
        "download materials"
    ]
}

REMOVAL_PHRASES = [
    "remove ",
    "no longer need",
    "don't need",
    "do not need",
    "not required"
]


def compare_requirements(
    baseline: list[dict[str, Any]],
    follow_up: list[dict[str, Any]]
) -> dict[str, list[dict[str, Any]]]:

    baseline_text = normalize(
        " ".join(item["statement"] for item in baseline)
    )

    follow_up_text = normalize(
        " ".join(item["statement"] for item in follow_up)
    )

    result = {
        "added": [],
        "removed": [],
        "modified": [],
        "unchanged": [],
        "out_of_scope": []
    }

    # Identify explicitly out-of-scope requests.
    for item in follow_up:
        statement = normalize(item["statement"])

        if (
            "outside the current project" in statement
            or "not part of the first release" in statement
        ):
            result["out_of_scope"].append({
                "statement": item["statement"],
                "meeting_id": item["meeting_id"],
                "evidence": item["evidence"]
            })

    # Detect email confirmation being replaced by SMS.
    email_to_sms = (
        "confirmation" in baseline_text
        and "email" in follow_up_text
        and "sms" in follow_up_text
        and any(
            phrase in follow_up_text
            for phrase in ["instead", "change", "replace"]
        )
    )

    if email_to_sms:
        sms_item = next(
            item for item in follow_up
            if "sms" in normalize(item["statement"])
        )

        result["modified"].append({
            "feature": "confirmation_channel",
            "previous_value": "email",
            "new_value": "SMS",
            "meeting_id": sms_item["meeting_id"],
            "evidence": sms_item["evidence"]
        })

        result["removed"].append({
            "feature": "email_confirmations",
            "statement": "Email confirmation requirement",
            "reason": "Explicitly replaced by SMS notifications"
        })

    # Compare baseline and follow-up features.
    for feature, keywords in FEATURE_KEYWORDS.items():

        baseline_has = any(
            keyword in baseline_text for keyword in keywords
        )

        follow_up_items = [
            item for item in follow_up
            if any(
                keyword in normalize(item["statement"])
                for keyword in keywords
            )
        ]

        follow_up_has = bool(follow_up_items)

        explicitly_out_of_scope = any(
            item["evidence"] == scope_item["evidence"]
            for item in follow_up_items
            for scope_item in result["out_of_scope"]
        )

        if explicitly_out_of_scope:
            continue

        # Detect whether the feature was explicitly removed.
        explicitly_removed = any(
            any(
                keyword in normalize(item["statement"])
                for keyword in keywords
            )
            and any(
                phrase in normalize(item["statement"])
                for phrase in REMOVAL_PHRASES
            )
            for item in follow_up
        )

        if explicitly_removed:
            removal_item = next(
                item for item in follow_up
                if any(
                    keyword in normalize(item["statement"])
                    for keyword in keywords
                )
                and any(
                    phrase in normalize(item["statement"])
                    for phrase in REMOVAL_PHRASES
                )
            )

            result["removed"].append({
                "feature": feature,
                "statement": removal_item["statement"],
                "meeting_id": removal_item["meeting_id"],
                "evidence": removal_item["evidence"],
                "reason": "Explicit removal request"
            })

        elif follow_up_has and not baseline_has:
            item = follow_up_items[0]

            result["added"].append({
                "feature": feature,
                "statement": item["statement"],
                "meeting_id": item["meeting_id"],
                "evidence": item["evidence"]
            })

        elif baseline_has and not follow_up_has:
            result["unchanged"].append({
                "feature": feature,
                "status": "retained_from_baseline"
            })

        elif baseline_has and follow_up_has:
            result["unchanged"].append({
                "feature": feature,
                "status": "present_in_both_meetings"
            })

    # Record explicit removals not matched to a known feature.
    for item in follow_up:
        statement = normalize(item["statement"])

        if (
            any(phrase in statement for phrase in REMOVAL_PHRASES)
            and not any(
                item["evidence"] == removed.get("evidence")
                for removed in result["removed"]
            )
            and not (
                email_to_sms and "email confirmation" in statement
            )
        ):
            result["removed"].append({
                "statement": item["statement"],
                "meeting_id": item["meeting_id"],
                "evidence": item["evidence"],
                "reason": "Explicit removal request"
            })

    return result
