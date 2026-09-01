"""Audit every MedAI imaging module against one explicit capability contract."""

from __future__ import annotations

import argparse
import glob
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTRACT = ROOT / "configs/medai_capability_contract.json"
DEFAULT_JSON = ROOT / "MEDAI_CAPABILITY_AUDIT.json"
DEFAULT_MARKDOWN = ROOT / "MEDAI_CAPABILITY_AUDIT.md"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve_weight(root: Path, registry_path: Path, raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else registry_path.parent / path


def check_roles(root: Path, roles: list[str], group: str = "active_models") -> tuple[bool, list[str]]:
    registry_path = root / "shared/MODEL_REGISTRY.json"
    if not registry_path.is_file():
        return False, ["missing shared/MODEL_REGISTRY.json"]
    registry = load_json(registry_path)
    details: list[str] = []
    okay = True
    for role in roles:
        model_name = registry.get(group, {}).get(role)
        if not model_name:
            okay = False
            details.append(f"role {role}: missing from {group}")
            continue
        model = registry.get("models", {}).get(model_name, {})
        raw = model.get("weights", {}).get("pt")
        if not raw:
            okay = False
            details.append(f"role {role}: {model_name} has no PT weight")
            continue
        weight = resolve_weight(root, registry_path, raw)
        exists = weight.is_file()
        okay &= exists
        role_kind = "candidate" if group == "candidate_models" else "active"
        details.append(f"{role_kind} role {role}: {model_name} ({'weight present' if exists else 'weight missing'})")
    return okay, details


def check_paths(root: Path, patterns: list[str]) -> tuple[bool, list[str]]:
    details: list[str] = []
    okay = True
    for pattern in patterns:
        matches = [Path(item) for item in glob.glob(str(root / pattern), recursive=True)]
        exists = any(path.is_file() or path.is_dir() for path in matches)
        okay &= exists
        details.append(f"{pattern}: {'present' if exists else 'missing'}")
    return okay, details


def audit_module(root: Path, name: str, module: dict[str, Any], capability_names: list[str]) -> dict[str, Any]:
    lifecycle = module["lifecycle"]
    if lifecycle == "legacy_compatibility":
        return {
            "module": name,
            "lifecycle": lifecycle,
            "declared_tooling_stage": module["declared_tooling_stage"],
            "evidence_stage": module["evidence_stage"],
            "governance_decision": module["governance_decision"],
            "parity_score": None,
            "checks": {capability: {"status": "not_applicable", "details": []} for capability in capability_names},
        }

    results: dict[str, Any] = {}
    for capability in capability_names:
        spec = module.get("checks", {}).get(capability, {})
        details: list[str] = []
        if spec.get("blocked"):
            status = "blocked"
            details.append(str(spec["blocked"]))
        else:
            path_ok, path_details = check_paths(root, spec.get("paths", []))
            role_ok, role_details = check_roles(root, spec.get("roles", []))
            candidate_ok, candidate_details = check_roles(
                root, spec.get("candidate_roles", []), "candidate_models"
            )
            details.extend(path_details)
            details.extend(role_details)
            details.extend(candidate_details)
            if spec.get("note"):
                details.append(str(spec["note"]))
            has_evidence_definition = bool(
                spec.get("paths") or spec.get("roles") or spec.get("candidate_roles")
            )
            status = (
                "available"
                if has_evidence_definition and path_ok and role_ok and candidate_ok
                else "missing"
            )
        results[capability] = {"status": status, "details": details}

    denominator = len(capability_names)
    available = sum(result["status"] == "available" for result in results.values())
    return {
        "module": name,
        "lifecycle": lifecycle,
        "declared_tooling_stage": module["declared_tooling_stage"],
        "evidence_stage": module["evidence_stage"],
        "governance_decision": module["governance_decision"],
        "parity_score": {"available": available, "target": denominator, "fraction": available / denominator},
        "checks": results,
    }


def run_audit(root: Path = ROOT, contract_path: Path = DEFAULT_CONTRACT) -> dict[str, Any]:
    contract = load_json(contract_path)
    if contract.get("schema_version") != 1:
        raise ValueError("Unsupported capability contract schema")
    capabilities = contract.get("capabilities", {})
    modules = contract.get("modules", {})
    if not capabilities or not modules:
        raise ValueError("Capability contract requires capabilities and modules")
    names = list(capabilities)
    audited = {name: audit_module(root, name, module, names) for name, module in modules.items()}
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root.resolve()),
        "contract": str(contract_path.resolve()),
        "capabilities": capabilities,
        "modules": audited,
        "interpretation": {
            "available": "Tooling/evidence files and governed model roles are present.",
            "blocked": "A named clinical, data, safety, or model-performance gate prevents parity.",
            "missing": "Expected implementation evidence was not found.",
            "warning": "Tooling parity does not imply equal model accuracy or clinical validity.",
        },
    }


def markdown(audit: dict[str, Any]) -> str:
    capabilities = audit["capabilities"]
    modules = audit["modules"]
    symbols = {"available": "YES", "blocked": "BLOCKED", "missing": "NO", "not_applicable": "N/A"}
    lines = [
        "# MedAI Capability Audit",
        "",
        f"Generated: `{audit['generated_at']}`",
        "",
        "Tooling parity is reported separately from clinical evidence. A model can have a complete review workflow and still be unsafe to promote.",
        "",
        "## Status summary",
        "",
        "| Module | Lifecycle | Tooling stage | Evidence stage | Parity | Governance |",
        "|---|---|---|---|---:|---|",
    ]
    for name, module in modules.items():
        score = module["parity_score"]
        parity = "N/A" if score is None else f"{score['available']}/{score['target']}"
        lines.append(
            f"| {name.title()} | {module['lifecycle']} | {module['declared_tooling_stage']} | "
            f"{module['evidence_stage']} | {parity} | {module['governance_decision']} |"
        )
    lines.extend(["", "## Capability matrix", "", "| Capability | Stage | " + " | ".join(name.title() for name in modules) + " |", "|---|---:" + "|---:" * len(modules) + "|"])
    for capability, meta in capabilities.items():
        states = [symbols[modules[name]["checks"][capability]["status"]] for name in modules]
        lines.append(f"| {meta['label']} | {meta['stage']} | " + " | ".join(states) + " |")
    lines.extend(["", "## Blocking details", ""])
    for name, module in modules.items():
        blockers = [
            (capability, result)
            for capability, result in module["checks"].items()
            if result["status"] in {"blocked", "missing"}
        ]
        if not blockers:
            continue
        lines.extend([f"### {name.title()}", ""])
        for capability, result in blockers:
            label = capabilities[capability]["label"]
            detail = "; ".join(result["details"]) or "No implementation evidence found"
            lines.append(f"- **{label}:** {detail}")
        lines.append("")
    lines.extend([
        "## Safety boundary",
        "",
        "This audit is an engineering inventory. It does not establish diagnostic performance, regulatory readiness, or permission for autonomous clinical use.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--markdown", type=Path, default=DEFAULT_MARKDOWN)
    args = parser.parse_args()
    audit = run_audit(args.root.resolve(), args.contract.resolve())
    args.json.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    args.markdown.write_text(markdown(audit), encoding="utf-8")
    print(f"Capability audit JSON: {args.json}")
    print(f"Capability audit report: {args.markdown}")


if __name__ == "__main__":
    main()
