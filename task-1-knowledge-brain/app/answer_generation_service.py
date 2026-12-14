
import json
from model_adapter import get_model_adapter

# -----------------------------------
# Answer generation configuration
# -----------------------------------

MAX_EVIDENCE_SOURCES = 5


# -----------------------------------
# Build grounded answer prompts
# -----------------------------------

def build_answer_messages(question, sources):
    """
    Build messages for an LLM using retrieved documentation.

    The model must answer only from the supplied evidence.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not sources:
        return None

    selected_sources = sources[:MAX_EVIDENCE_SOURCES]

    evidence = []

    for source in selected_sources:
        evidence.append({
            "citation": source["citation"],
            "title": source["title"],
            "source_url": source["source_url"],
            "content": source["content"]
        })

    system_prompt = """
You are a Knowledge Assistant for Brilliant Directories.

Your responsibility is to answer user questions using only
the documentation supplied in the evidence.

STRICT RULES:

1. Use only the supplied evidence.
2. Never invent features, instructions, settings, or procedures.
3. Do not use outside knowledge to fill missing information.
4. If the evidence does not answer the question, clearly say so.
5. Every factual claim must have a supporting citation.
6. Use citation identifiers exactly as provided, such as [1].
7. Never create or modify source URLs.
8. If the evidence is incomplete, explain what information is missing.
9. Recommend human support when the available evidence is insufficient.
10. Keep the answer clear, useful, and professional.

Return ONLY valid JSON using this structure:

{
    "answer": "Your evidence-based answer",
    "citations": ["[1]", "[2]"],
    "insufficient_evidence": false,
    "escalation_required": false,
    "escalation_reason": null
}

If the evidence is insufficient:

- Explain that the documentation does not provide enough information.
- Set insufficient_evidence to true.
- Set escalation_required to true.
- Explain why escalation is needed.
- Include only citations that genuinely support your response.
"""

    user_prompt = f"""
USER QUESTION:
{question}

RETRIEVED DOCUMENTATION:
{json.dumps(evidence, indent=2, ensure_ascii=False)}

Answer the question using only this documentation.
Return the required JSON object.
"""

    return {
        "system": system_prompt.strip(),
        "user": user_prompt.strip()
    }


# -----------------------------------
# Validate generated answer
# -----------------------------------

def parse_generated_answer(response_text, sources):
    """
    Parse and validate the structured LLM response.

    Only citations belonging to retrieved sources are accepted.
    """

    try:
        result = json.loads(response_text)

    except json.JSONDecodeError as error:
        raise ValueError(
            "The model returned invalid JSON."
        ) from error

    required_fields = {
        "answer",
        "citations",
        "insufficient_evidence",
        "escalation_required",
        "escalation_reason"
    }

    if not isinstance(result, dict):
        raise ValueError("Model response must be a JSON object.")

    if not required_fields.issubset(result.keys()):
        raise ValueError("Model response is missing required fields.")

    if not isinstance(result["answer"], str):
        raise ValueError("Answer must be a string.")

    if not isinstance(result["citations"], list):
        raise ValueError("Citations must be a list.")

    if not isinstance(result["insufficient_evidence"], bool):
        raise ValueError("insufficient_evidence must be a boolean.")

    if not isinstance(result["escalation_required"], bool):
        raise ValueError("escalation_required must be a boolean.")

    if (
        result["escalation_reason"] is not None
        and not isinstance(result["escalation_reason"], str)
    ):
        raise ValueError("escalation_reason must be a string or null.")

    if not result["answer"].strip():
        raise ValueError("Generated answer cannot be empty.")

    valid_citations = {
        source["citation"]
        for source in sources
    }

    for citation in result["citations"]:
        if citation not in valid_citations:
            raise ValueError(
                f"Invalid citation returned by model: {citation}"
            )

    if result["insufficient_evidence"] and not result["escalation_required"]:
        raise ValueError(
            "Insufficient evidence must require human escalation."
        )

    return result


# -----------------------------------
# Handle missing evidence
# -----------------------------------

def create_insufficient_evidence_response():
    """
    Return a safe response when retrieval finds no evidence.
    """

    return {
        "answer": (
            "I could not find sufficient documentation to answer "
            "your question reliably. Please contact the support "
            "team for further assistance."
        ),
        "citations": [],
        "insufficient_evidence": True,
        "escalation_required": True,
        "escalation_reason": (
            "No supporting documentation was retrieved."
        )
    }

def generate_grounded_answer(question, sources, model_adapter=None):
    """
    Build the prompt, generate a response, and validate it.
    """

    if not sources:
        return create_insufficient_evidence_response()

    messages = build_answer_messages(
        question=question,
        sources=sources
    )

    if model_adapter is None:
        model_adapter = get_model_adapter("mock")

    response_text = model_adapter.generate(
        system_prompt=messages["system"],
        user_prompt=messages["user"]
    )

    result = parse_generated_answer(
        response_text=response_text,
        sources=sources
    )

    return result
