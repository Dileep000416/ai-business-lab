
import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ESCALATIONS_FILE = DATA_DIR / "escalations.json"

_file_lock = threading.Lock()


def _read_escalations():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not ESCALATIONS_FILE.exists():
        return []

    with ESCALATIONS_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def _write_escalations(records):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    temporary_file = ESCALATIONS_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2, ensure_ascii=False)

    temporary_file.replace(ESCALATIONS_FILE)


def create_escalation(question, reason, sources=None):
    with _file_lock:
        records = _read_escalations()

        escalation = {
            "id": str(uuid.uuid4()),
            "question": question,
            "reason": reason,
            "sources": sources or [],
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "reviewed_at": None,
            "reviewer_note": None
        }

        records.append(escalation)
        _write_escalations(records)

        return escalation


def list_escalations(status=None):
    with _file_lock:
        records = _read_escalations()

    if status:
        records = [
            record for record in records
            if record.get("status") == status
        ]

    return records


def update_escalation(escalation_id, status, reviewer_note=None):
    if status not in ("resolved", "rejected"):
        raise ValueError("Status must be resolved or rejected.")

    with _file_lock:
        records = _read_escalations()

        for record in records:
            if record.get("id") == escalation_id:
                if record.get("status") != "pending":
                    raise ValueError("Escalation has already been reviewed.")

                record["status"] = status
                record["reviewed_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )
                record["reviewer_note"] = reviewer_note

                _write_escalations(records)
                return record

    return None
