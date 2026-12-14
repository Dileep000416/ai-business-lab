import re
from typing import Any


def extract_requirements(
    transcript: str,
    meeting_id: str
) -> list[dict[str, Any]]:
    """
    Extract requirement statements from a meeting transcript.

    Each extracted statement retains its original transcript evidence
    and meeting ID so that proposal requirements can be traced back
    to the source discussion.
    """

    if not transcript or not transcript.strip():
        return []

    # Split the transcript into sentences.
    sentences = re.split(r"(?<=[.!?])\s+", transcript.strip())

    requirements = []

    for index, sentence in enumerate(sentences, start=1):
        statement = sentence.strip()

        # Remove speaker labels such as "Client:".
        statement = re.sub(
            r"^(Client|Customer|Speaker)\s*:\s*",
            "",
            statement,
            flags=re.IGNORECASE
        ).strip()

        if not statement:
            continue

        requirements.append({
            "requirement_id": f"{meeting_id}-R{index:03d}",
            "statement": statement,
            "meeting_id": meeting_id,
            "evidence": sentence.strip()
        })

    return requirements
