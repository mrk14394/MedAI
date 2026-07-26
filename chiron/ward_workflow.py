"""Safety-bounded medicine-ward checklist engine.

The bundled template is an example reconstructed from a local ward interview.
Hospital policy, the active care plan, and verified clinician orders always
override it.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


VALID_STATUSES = {"pending", "ready", "in_progress", "completed", "held", "escalated"}
CLINICAL_ACTION_KINDS = {"medication", "insulin", "procedure"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_text(value: Any, field: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError(f"{field} is required")
    return text


def build_shift_checklist(template: dict[str, Any], shift_id: str, patient_refs: list[str] | None = None) -> dict[str, Any]:
    """Create a traceable checklist from a reviewed template.

    Patient references must be local pseudonyms, not names or national IDs.
    """
    if template.get("schema_version") != "1.0":
        raise ValueError("unsupported template schema_version")
    tasks = template.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("template.tasks must be a non-empty list")

    seen: set[str] = set()
    prepared: list[dict[str, Any]] = []
    for raw in tasks:
        item = deepcopy(raw)
        task_id = _require_text(item.get("id"), "task.id")
        if task_id in seen:
            raise ValueError(f"duplicate task id: {task_id}")
        seen.add(task_id)
        kind = _require_text(item.get("kind"), f"{task_id}.kind")
        item["status"] = "held" if kind in CLINICAL_ACTION_KINDS else "pending"
        item["order_verified"] = False
        item["identity_verified"] = False
        item["completed_at"] = None
        item["completed_by_role"] = None
        item["evidence_note"] = None
        item["hold_reason"] = (
            "Verify active clinician order, patient identity, allergies, and local policy."
            if kind in CLINICAL_ACTION_KINDS
            else None
        )
        prepared.append(item)

    return {
        "schema_version": "1.0",
        "shift_id": _require_text(shift_id, "shift_id"),
        "template_id": _require_text(template.get("template_id"), "template_id"),
        "template_review_status": template.get("review_status", "draft"),
        "patient_refs": list(patient_refs or []),
        "created_at": _now(),
        "updated_at": _now(),
        "tasks": prepared,
        "warnings": [
            "Research prototype; not a medical device or source of clinical orders.",
            "Local policy, verified orders, and patient-specific plans override this checklist.",
            "Do not enter direct identifiers or protected health information in demo mode.",
        ],
    }


def release_clinical_task(
    checklist: dict[str, Any],
    task_id: str,
    *,
    order_verified: bool,
    identity_verified: bool,
    verifier_role: str,
) -> dict[str, Any]:
    """Mark a clinical task ready only after mandatory human verification."""
    task = _find_task(checklist, task_id)
    if task.get("kind") not in CLINICAL_ACTION_KINDS:
        raise ValueError("release_clinical_task applies only to clinical action tasks")
    if not (order_verified and identity_verified):
        raise ValueError("both order_verified and identity_verified must be true")
    task["order_verified"] = True
    task["identity_verified"] = True
    task["verified_by_role"] = _require_text(verifier_role, "verifier_role")
    task["verified_at"] = _now()
    task["status"] = "ready"
    task["hold_reason"] = None
    checklist["updated_at"] = _now()
    return checklist


def complete_task(
    checklist: dict[str, Any],
    task_id: str,
    *,
    actor_role: str,
    evidence_note: str,
) -> dict[str, Any]:
    """Complete one task while enforcing the clinical-action interlock."""
    task = _find_task(checklist, task_id)
    if task.get("status") not in VALID_STATUSES:
        raise ValueError("invalid task status")
    if task.get("kind") in CLINICAL_ACTION_KINDS:
        if not (task.get("order_verified") and task.get("identity_verified")):
            raise PermissionError("clinical action remains held until required verification")
        if task.get("status") not in {"ready", "in_progress"}:
            raise ValueError("clinical action must be ready or in_progress")
    elif task.get("status") in {"held", "escalated"}:
        raise ValueError("held or escalated task cannot be completed directly")

    task["status"] = "completed"
    task["completed_at"] = _now()
    task["completed_by_role"] = _require_text(actor_role, "actor_role")
    task["evidence_note"] = _require_text(evidence_note, "evidence_note")
    checklist["updated_at"] = _now()
    return checklist


def escalate_task(checklist: dict[str, Any], task_id: str, reason: str, actor_role: str) -> dict[str, Any]:
    task = _find_task(checklist, task_id)
    task["status"] = "escalated"
    task["escalation_reason"] = _require_text(reason, "reason")
    task["escalated_by_role"] = _require_text(actor_role, "actor_role")
    task["escalated_at"] = _now()
    checklist["updated_at"] = _now()
    return checklist


def summarize_shift(checklist: dict[str, Any]) -> dict[str, Any]:
    counts = {status: 0 for status in VALID_STATUSES}
    for task in checklist.get("tasks", []):
        counts[task.get("status", "pending")] = counts.get(task.get("status", "pending"), 0) + 1
    open_critical = [
        task["id"]
        for task in checklist.get("tasks", [])
        if task.get("critical") and task.get("status") != "completed"
    ]
    return {
        "shift_id": checklist.get("shift_id"),
        "counts": counts,
        "open_critical_task_ids": open_critical,
        "handover_ready": not open_critical,
        "generated_at": _now(),
    }


def _find_task(checklist: dict[str, Any], task_id: str) -> dict[str, Any]:
    for task in checklist.get("tasks", []):
        if task.get("id") == task_id:
            return task
    raise KeyError(f"unknown task id: {task_id}")
