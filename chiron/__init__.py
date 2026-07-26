"""CHIRON clinical workflow support primitives.

CHIRON is a workflow and documentation assistant. It is not a prescribing,
diagnostic, or autonomous care-delivery system.
"""

from .ward_workflow import build_shift_checklist, complete_task, summarize_shift

__all__ = ["build_shift_checklist", "complete_task", "summarize_shift"]
