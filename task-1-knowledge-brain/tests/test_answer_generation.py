
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from answer_generation_service import (
    build_answer_messages,
    parse_generated_answer,
    create_insufficient_evidence_response,
    generate_grounded_answer
)


sources = [
    {
        "citation": "[1]",
        "title": "Membership Plans Overview",
        "source_url": "https://example.com/membership",
        "content": "Administrators can manage membership plans."
    }
]


# Test 1: Prompt construction
messages = build_answer_messages(
    "How can I manage membership plans?",
    sources
)

assert messages is not None
assert "Membership Plans Overview" in messages["user"]

print("Test 1 passed: Grounded prompt construction")


# Test 2: Valid answer and citation
valid_response = """
{
    "answer": "Administrators can manage membership plans [1].",
    "citations": ["[1]"],
    "insufficient_evidence": false,
    "escalation_required": false,
    "escalation_reason": null
}
"""

parsed = parse_generated_answer(valid_response, sources)

assert parsed["citations"] == ["[1]"]

print("Test 2 passed: Valid citation validation")


# Test 3: Invalid citation
invalid_response = """
{
    "answer": "Create a plan [9].",
    "citations": ["[9]"],
    "insufficient_evidence": false,
    "escalation_required": false,
    "escalation_reason": null
}
"""

try:
    parse_generated_answer(invalid_response, sources)
    raise AssertionError("Invalid citation was accepted")
except ValueError:
    print("Test 3 passed: Invalid citation rejected")


# Test 4: No evidence
empty_response = create_insufficient_evidence_response()

assert empty_response["insufficient_evidence"] is True
assert empty_response["escalation_required"] is True

print("Test 4 passed: Insufficient evidence handling")


print("\nAll answer generation service tests passed.")

# Test 5: Complete grounded answer-generation flow

from model_adapter import MockModelAdapter

generated_answer = generate_grounded_answer(
    question="How can I manage membership plans?",
    sources=sources,
    model_adapter=MockModelAdapter()
)

assert "MOCK MODE" in generated_answer["answer"]
assert generated_answer["citations"] == []
assert generated_answer["insufficient_evidence"] is True
assert generated_answer["escalation_required"] is True

print("Test 5 passed: Mock answer and escalation handling")