import os
from typing import Any

import httpx


KNOWLEDGE_BRAIN_URL = os.getenv(
    "KNOWLEDGE_BRAIN_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


async def review_feature(
    feature: dict[str, Any]
) -> dict[str, Any]:
    """
    Review one proposed feature using the Task 1 Knowledge Brain.

    Retrieved documentation is preserved as evidence. A mock response
    is never treated as verified technical feasibility.
    """

    feature_name = feature.get("feature", "unknown_feature")
    statement = feature.get("statement", feature_name.replace("_", " "))

    question = (
        f"Based on the Brilliant Directories Solution Center documentation, "
        f"what documented information is available about implementing "
        f"this requirement: {statement}? "
        f"Provide relevant documentation evidence and identify any limitations."
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{KNOWLEDGE_BRAIN_URL}/query",
                json={"question": question}
            )
            response.raise_for_status()
            result = response.json()

    except httpx.TimeoutException:
        return {
            "feature": feature_name,
            "statement": statement,
            "status": "unverified",
            "reason": "Knowledge Brain request timed out.",
            "citations": [],
            "source_count": 0
        }

    except httpx.HTTPError as error:
        return {
            "feature": feature_name,
            "statement": statement,
            "status": "unverified",
            "reason": f"Knowledge Brain API request failed: {str(error)}",
            "citations": [],
            "source_count": 0
        }

    sources = result.get("sources", [])

    citations = [
        {
            "citation": source.get("citation"),
            "title": source.get("title"),
            "source_url": source.get("source_url"),
            "content": source.get("content"),
            "retrieval_score": source.get("retrieval_score"),
            "reranking_score": source.get("reranking_score")
        }
        for source in sources
    ]

    is_mock = (
        result.get("model_provider") == "mock"
        or result.get("development_mode") is True
    )

    insufficient_evidence = result.get(
        "insufficient_evidence", True
    )

    escalation_required = result.get(
        "escalation_required", True
    )

    if is_mock:
        status = "unverified"
        reason = (
            "Knowledge Brain is operating in mock development mode. "
            "Retrieved sources are preserved, but feasibility cannot "
            "be verified."
        )

    elif insufficient_evidence or escalation_required or not citations:
        status = "unverified"
        reason = (
            "The available documentation does not provide sufficient "
            "verified evidence. Human review is required."
        )

    else:
        status = "evidence_available_pending_human_review"
        reason = (
            "Documentation evidence was retrieved. A human reviewer "
            "must confirm technical feasibility."
        )

    return {
        "feature": feature_name,
        "statement": statement,
        "status": status,
        "reason": reason,
        "answer": result.get("answer"),
        "citations": citations,
        "source_count": result.get("source_count", len(sources)),
        "model_provider": result.get("model_provider"),
        "development_mode": result.get("development_mode"),
        "insufficient_evidence": insufficient_evidence,
        "escalation_required": escalation_required,
        "escalation_id": result.get("escalation_id")
    }


async def review_features(
    features: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Review all proposed features independently."""

    results = []

    for feature in features:
        results.append(await review_feature(feature))

    return results
