
from typing import Protocol


class ModelAdapter(Protocol):
    """Common interface for answer-generation models."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        ...


class MockModelAdapter:
    """
    Local mock adapter for development and testing.
    Does not call an external API or incur costs.
    """

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return """
        {
            "answer": "MOCK MODE: This is a demonstration response used to test the answer-generation pipeline. It is not a verified answer based on the retrieved documentation.",
            "citations": [],
            "insufficient_evidence": true,
            "escalation_required": true,
            "escalation_reason": "Mock mode does not provide verified answers."
        }
        """


def get_model_adapter(provider: str = "mock") -> ModelAdapter:
    """Return the configured model adapter."""

    if provider == "mock":
        return MockModelAdapter()

    raise ValueError(
        f"Unsupported model provider: {provider}"
    )
