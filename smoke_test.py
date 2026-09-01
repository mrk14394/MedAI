"""
Purpose:
    Lightweight preflight check for the current local-only MedAI setup.

What it checks:
    - Python package imports used by local training/inference
    - Presence of the current Brain, Wrist, and Anatomy workflows
    - Shared QA/metrics/audit tooling
    - JSON config readability
    - Every active and experimental-candidate registry role resolves to a real local weight

What it does not check:
    - Network/API connectivity
    - Remote hosted model services
    - Model output correctness
    - Full inference execution

Usage:
    python smoke_test.py
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    completed = subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit(completed.returncode)


relaunch_with_expected_python()

SHARED_ROOT = ROOT / "shared"
for deps_name in ("pydeps", "pydeps_cuda"):
    deps_path = SHARED_ROOT / deps_name
    if deps_path.exists():
        sys.path.insert(0, str(deps_path))

REQUIRED_IMPORTS = [
    ("cv2", "opencv-python"),
    ("numpy", "numpy"),
    ("pandas", "pandas"),
    ("openpyxl", "openpyxl"),
    ("PIL", "Pillow"),
    ("pydicom", "pydicom[pixeldata]"),
    ("pylibjpeg", "pydicom[pixeldata]"),
    ("gdcm", "pydicom[pixeldata]"),
    ("jpeg_ls", "pydicom[pixeldata]"),
    ("openjpeg", "pydicom[pixeldata]"),
    ("rle", "pydicom[pixeldata]"),
    ("ultralytics", "ultralytics"),
]


REQUIRED_FILES = [
    "brain/scripts/brain_local_assistant_upgraded.py",
    "brain/run_brain_assistant_upgraded.ps1",
    "brain/brain_local_assistant_config.json",
    "brain/scripts/run_test.py",
    "brain/scripts/build_clinical_review_pack.py",
    "brain/scripts/feedback_import.py",
    "brain/run_clinical_metrics.ps1",
    "wrist/scripts/wrist_local_assistant_upgraded.py",
    "wrist/run_wrist_assistant_upgraded.ps1",
    "wrist/wrist_local_assistant_config.json",
    "wrist/scripts/run_wrist_qa.py",
    "wrist/scripts/build_wrist_review_pack.py",
    "wrist/scripts/import_wrist_expert_feedback.py",
    "wrist/run_clinical_metrics.ps1",
    "anatomy/scripts/anatomy_local_assistant.py",
    "anatomy/anatomy_local_assistant_config.json",
    "anatomy/run_anatomy_assistant.ps1",
    "anatomy/scripts/run_anatomy_qa.py",
    "anatomy/scripts/build_anatomy_review_pack.py",
    "anatomy/scripts/import_anatomy_expert_feedback.py",
    "anatomy/run_clinical_metrics.ps1",
    "dashboard/app_server.py",
    "dashboard/normalize_uploads.py",
    "dashboard/static/index.html",
    "dashboard/static/app.js",
    "dashboard/static/styles.css",
    "dashboard/build_app.ps1",
    "dashboard/medai_desktop.spec",
    "release/MedAI.exe",
    "release/MedAI.exe.sha256",
    "shared/medai_extensions/heatmap_tools.py",
    "shared/medai_extensions/performance_tools.py",
    "shared/medai_extensions/workflow_tools.py",
    "shared/medai_extensions/anatomy_input_guard_tools.py",
    "shared/clinical_metrics.py",
    "shared/model_registry.py",
    "tools/build_clinical_metrics_report.py",
    "tools/audit_medai_capabilities.py",
]


CONFIG_PATHS = [
    "brain/brain_local_assistant_config.json",
    "wrist/wrist_local_assistant_config.json",
    "anatomy/anatomy_local_assistant_config.json",
    "shared/MODEL_REGISTRY.json",
    "configs/medai_capability_contract.json",
]

LEGACY_REFERENCE_FILES = [
    "tumor/TUMOR_LEGACY_NOTE.md",
    "tumor/scripts/tumor_local_assistant_upgraded.py",
]


def print_section(title: str) -> None:
    print()
    print(f"=== {title} ===")


def print_ok(message: str) -> None:
    print(f"[OK] {message}")


def print_warn(message: str) -> None:
    print(f"[WARN] {message}")


def print_fail(message: str) -> None:
    print(f"[FAIL] {message}")


def check_imports() -> bool:
    print_section("IMPORTS")
    all_ok = True
    for module_name, package_name in REQUIRED_IMPORTS:
        try:
            __import__(module_name)
            print_ok(f"Imported `{module_name}`")
        except Exception as exc:
            all_ok = False
            print_fail(f"Missing or broken `{package_name}` -> {exc}")
    return all_ok


def check_files() -> bool:
    print_section("FILES")
    all_ok = True
    for relative_path in REQUIRED_FILES:
        file_path = ROOT / relative_path
        if file_path.exists():
            print_ok(f"Found `{relative_path}`")
        else:
            all_ok = False
            print_fail(f"Missing `{relative_path}`")
    return all_ok


def check_json_configs() -> bool:
    print_section("CONFIGS")
    all_ok = True
    for relative_path in CONFIG_PATHS:
        config_path = ROOT / relative_path
        if not config_path.exists():
            all_ok = False
            print_fail(f"Missing config `{relative_path}`")
            continue
        try:
            with config_path.open("r", encoding="utf-8") as fh:
                json.load(fh)
            print_ok(f"Loaded `{relative_path}`")
        except Exception as exc:
            all_ok = False
            print_fail(f"Invalid JSON `{relative_path}` -> {exc}")
    return all_ok


def check_release_checksum() -> bool:
    print_section("WINDOWS RELEASE")
    executable = ROOT / "release/MedAI.exe"
    checksum_file = ROOT / "release/MedAI.exe.sha256"
    if not executable.is_file() or not checksum_file.is_file():
        print_fail("MedAI.exe or checksum file is missing")
        return False
    expected = checksum_file.read_text(encoding="ascii").split()[0].lower()
    digest = hashlib.sha256()
    with executable.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        print_fail(f"MedAI.exe checksum mismatch: expected {expected}, got {actual}")
        return False
    print_ok(f"MedAI.exe SHA-256 verified: {actual}")
    return True


def check_model_registry() -> bool:
    print_section("MODEL REGISTRY")
    registry_path = SHARED_ROOT / "MODEL_REGISTRY.json"
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print_fail(f"Cannot read model registry -> {exc}")
        return False
    all_ok = True
    active = registry.get("active_models", {})
    models = registry.get("models", {})
    if not active:
        print_fail("No active model roles are defined")
        return False
    for role, model_name in active.items():
        model = models.get(model_name)
        if not model:
            all_ok = False
            print_fail(f"Role `{role}` references missing model `{model_name}`")
            continue
        raw = model.get("weights", {}).get("pt")
        if not raw:
            all_ok = False
            print_fail(f"Model `{model_name}` has no PT weight")
            continue
        weight = Path(raw)
        if not weight.is_absolute():
            weight = SHARED_ROOT / weight
        if weight.is_file():
            print_ok(f"`{role}` -> `{model_name}` -> `{weight}`")
        else:
            all_ok = False
            print_fail(f"`{role}` -> `{model_name}` missing weight `{weight}`")
    candidates = registry.get("candidate_models", {})
    for role, model_name in candidates.items():
        model = models.get(model_name)
        if not model:
            all_ok = False
            print_fail(f"Candidate role `{role}` references missing model `{model_name}`")
            continue
        if model.get("lifecycle") != "experimental_candidate_only":
            all_ok = False
            print_fail(f"Candidate model `{model_name}` lacks experimental lifecycle")
        if role in active:
            all_ok = False
            print_fail(f"Candidate role `{role}` must not also be active")
        raw = model.get("weights", {}).get("pt")
        weight = Path(raw) if raw else None
        if weight is not None and not weight.is_absolute():
            weight = SHARED_ROOT / weight
        if weight is not None and weight.is_file():
            print_ok(f"candidate `{role}` -> `{model_name}` -> `{weight}`")
        else:
            all_ok = False
            print_fail(f"candidate `{role}` -> `{model_name}` missing PT weight")
    return all_ok


def check_legacy_references() -> None:
    print_section("LEGACY REFERENCES")
    for relative_path in LEGACY_REFERENCE_FILES:
        path = ROOT / relative_path
        if path.exists():
            print_warn(f"Legacy compatibility file retained: `{relative_path}`")
        else:
            print_warn(f"Legacy reference absent: `{relative_path}`")
    print_warn("Tumor/Medical5 is superseded by Brain and is not an active parity target.")


def check_input_dirs() -> None:
    print_section("INPUT DIRS")
    expected_dirs = [
        ROOT / "brain" / "inputs",
        ROOT / "wrist" / "inputs",
        ROOT / "anatomy" / "inputs",
        ROOT / "datasets",
    ]
    for path in expected_dirs:
        if path.exists():
            print_ok(f"Found `{path.relative_to(ROOT)}`")
        else:
            print_warn(f"Missing `{path.relative_to(ROOT)}`")


def main() -> int:
    print_section("MEDAI SMOKE TEST")
    print(f"Project root: {ROOT}")
    imports_ok = check_imports()
    files_ok = check_files()
    release_ok = check_release_checksum()
    configs_ok = check_json_configs()
    registry_ok = check_model_registry()
    check_input_dirs()
    check_legacy_references()
    print_section("SUMMARY")
    if imports_ok and files_ok and release_ok and configs_ok and registry_ok:
        print_ok("Smoke test passed for governed local-only MedAI tooling.")
        print_warn("A passing smoke test is not a model-accuracy or clinical-validation result.")
        return 0
    else:
        print_fail("Smoke test found setup issues. Fix the failed items before running training or inference.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
