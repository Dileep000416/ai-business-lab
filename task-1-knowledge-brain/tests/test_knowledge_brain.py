import json
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from answer_generation_service import (
    build_answer_messages,
    parse_generated_answer,
    create_insufficient_evidence_response,
    generate_grounded_answer,
)
from model_adapter import MockModelAdapter, get_model_adapter


@pytest.fixture
def sources():
    return [
        {
            "citation": f"[{i}]",
            "title": f"Documentation Article {i}",
            "source_url": f"https://example.com/article-{i}",
            "content": f"Documentation content for article {i}."
        }
        for i in range(1, 8)
    ]


def valid_response():
    return {
        "answer": "Administrators can manage membership plans [1].",
        "citations": ["[1]"],
        "insufficient_evidence": False,
        "escalation_required": False,
        "escalation_reason": None
    }


# Prompt construction tests

def test_prompt_contains_user_question(sources):
    result = build_answer_messages("How do I manage plans?", sources)
    assert "How do I manage plans?" in result["user"]


def test_prompt_contains_source_title(sources):
    result = build_answer_messages("How do I manage plans?", sources)
    assert "Documentation Article 1" in result["user"]


def test_prompt_contains_source_url(sources):
    result = build_answer_messages("How do I manage plans?", sources)
    assert "https://example.com/article-1" in result["user"]


def test_prompt_contains_grounding_instructions(sources):
    result = build_answer_messages("How do I manage plans?", sources)
    assert "Never invent features" in result["system"]


def test_prompt_limits_evidence_to_five_sources(sources):
    result = build_answer_messages("How do I manage plans?", sources)
    assert "Documentation Article 5" in result["user"]
    assert "Documentation Article 6" not in result["user"]


def test_prompt_rejects_empty_question(sources):
    with pytest.raises(ValueError):
        build_answer_messages("", sources)


def test_prompt_rejects_whitespace_question(sources):
    with pytest.raises(ValueError):
        build_answer_messages("   ", sources)


def test_prompt_returns_none_without_sources():
    assert build_answer_messages("Question?", []) is None


# Generated response validation tests

def test_parser_accepts_valid_response(sources):
    result = parse_generated_answer(
        json.dumps(valid_response()), sources
    )
    assert result["citations"] == ["[1]"]


def test_parser_rejects_invalid_json(sources):
    with pytest.raises(ValueError, match="invalid JSON"):
        parse_generated_answer("{invalid json", sources)


def test_parser_rejects_non_object_response(sources):
    with pytest.raises(ValueError, match="JSON object"):
        parse_generated_answer(json.dumps(["answer"]), sources)


def test_parser_rejects_missing_required_fields(sources):
    with pytest.raises(ValueError, match="missing required fields"):
        parse_generated_answer(
            json.dumps({"answer": "Some answer"}),
            sources
        )


def test_parser_rejects_non_string_answer(sources):
    response = valid_response()
    response["answer"] = 123

    with pytest.raises(ValueError, match="Answer must be a string"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_rejects_empty_answer(sources):
    response = valid_response()
    response["answer"] = "   "

    with pytest.raises(ValueError, match="cannot be empty"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_rejects_non_list_citations(sources):
    response = valid_response()
    response["citations"] = "[1]"

    with pytest.raises(ValueError, match="Citations must be a list"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_rejects_invalid_citation(sources):
    response = valid_response()
    response["citations"] = ["[99]"]

    with pytest.raises(ValueError, match="Invalid citation"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_rejects_non_boolean_insufficient_flag(sources):
    response = valid_response()
    response["insufficient_evidence"] = "false"

    with pytest.raises(ValueError, match="must be a boolean"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_rejects_non_boolean_escalation_flag(sources):
    response = valid_response()
    response["escalation_required"] = "false"

    with pytest.raises(ValueError, match="must be a boolean"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_rejects_invalid_escalation_reason(sources):
    response = valid_response()
    response["escalation_reason"] = 123

    with pytest.raises(ValueError, match="string or null"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_requires_escalation_for_insufficient_evidence(sources):
    response = valid_response()
    response["insufficient_evidence"] = True
    response["escalation_required"] = False

    with pytest.raises(ValueError, match="must require human escalation"):
        parse_generated_answer(json.dumps(response), sources)


def test_parser_accepts_multiple_valid_citations(sources):
    response = valid_response()
    response["citations"] = ["[1]", "[2]"]

    result = parse_generated_answer(json.dumps(response), sources)
    assert len(result["citations"]) == 2


def test_parser_accepts_null_escalation_reason(sources):
    response = valid_response()
    result = parse_generated_answer(json.dumps(response), sources)
    assert result["escalation_reason"] is None


# Insufficient evidence tests

def test_insufficient_response_requires_escalation():
    result = create_insufficient_evidence_response()
    assert result["insufficient_evidence"] is True
    assert result["escalation_required"] is True


def test_insufficient_response_has_no_citations():
    result = create_insufficient_evidence_response()
    assert result["citations"] == []


def test_insufficient_response_explains_missing_evidence():
    result = create_insufficient_evidence_response()
    assert "sufficient documentation" in result["answer"]


# Model adapter tests

def test_mock_adapter_selection():
    assert isinstance(get_model_adapter("mock"), MockModelAdapter)


def test_mock_adapter_returns_string():
    adapter = MockModelAdapter()
    result = adapter.generate("System prompt", "User prompt")
    assert isinstance(result, str)
    assert result.strip()


def test_mock_adapter_marks_response_as_unverified():
    result = MockModelAdapter().generate("System", "User")
    parsed = json.loads(result)
    assert parsed["insufficient_evidence"] is True
    assert parsed["escalation_required"] is True


def test_unsupported_provider_is_rejected():
    with pytest.raises(ValueError, match="Unsupported model provider"):
        get_model_adapter("unsupported")


# Complete pipeline tests

def test_pipeline_returns_safe_response_without_sources():
    result = generate_grounded_answer("Question?", [])
    assert result["insufficient_evidence"] is True
    assert result["escalation_required"] is True


def test_pipeline_uses_mock_adapter_by_default(sources):
    result = generate_grounded_answer("Question?", sources)
    assert "MOCK MODE" in result["answer"]
    assert result["citations"] == []
    assert result["escalation_required"] is True


def test_pipeline_uses_supplied_adapter(sources):
    class SafeTestAdapter:
        def generate(self, system_prompt, user_prompt):
            return json.dumps(valid_response())

    result = generate_grounded_answer(
        "How do I manage plans?",
        sources,
        model_adapter=SafeTestAdapter()
    )

    assert result["answer"].endswith("[1].")
    assert result["citations"] == ["[1]"]
    assert result["insufficient_evidence"] is False
