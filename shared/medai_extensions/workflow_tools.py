"""Clinical workflow helpers for MedAI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class WorkflowConfig:
    patient_id: str = "UNKNOWN"
    enable_scan_history: bool = True
    review_on_any_finding: bool = True
    review_on_unstable_attention: bool = True
    suggested_next_step: str = "Radiologist/clinician review advised"


def build_scan_session(output_root: str, patient_id: str, enable_scan_history: bool) -> dict:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_patient_id = sanitize_patient_id(patient_id)
    if enable_scan_history:
        base = Path(output_root) / "scan_history" / safe_patient_id / timestamp
    else:
        base = Path(output_root)
    heatmap_dir = base / "heatmaps"
    raw_heatmap_dir = base / "raw_heatmaps"
    summary_dir = base / "summaries"
    log_dir = base / "run_logs"
    for path in (base, heatmap_dir, raw_heatmap_dir, summary_dir, log_dir):
        path.mkdir(parents=True, exist_ok=True)
    return {
        "session_root": str(base),
        "heatmap_dir": str(heatmap_dir),
        "raw_heatmap_dir": str(raw_heatmap_dir),
        "summary_dir": str(summary_dir),
        "log_dir": str(log_dir),
        "timestamp": timestamp,
        "patient_id": safe_patient_id,
    }


def build_clinical_summary(
    finding_text: str,
    location_text: str,
    confidence_pct: float,
    attention_label: str,
    attention_score: float,
    risk_level: str,
    review_needed: bool,
    next_step: str,
    filename: str,
    patient_id: str,
    timestamp: str,
) -> dict:
    return {
        "patient_id": patient_id,
        "timestamp": timestamp,
        "filename": filename,
        "finding": finding_text,
        "location": location_text,
        "confidence_percent": round(confidence_pct, 2),
        "attention_stability": attention_label,
        "attention_stability_score": round(attention_score, 4),
        "risk_level": risk_level,
        "review_needed": "YES" if review_needed else "NO",
        "suggested_next_step": next_step,
        "disclaimer": "AI-assisted finding only. Human clinical review is required. This system does not replace a doctor.",
    }


def sanitize_patient_id(patient_id: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in (patient_id or "UNKNOWN"))
    return cleaned or "UNKNOWN"
