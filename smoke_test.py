"""
Purpose:
    Lightweight preflight check for the current MedAI prototype.

What it checks:
    - Python package imports
    - Presence of core files
    - Presence of config files
    - JSON config readability

What it does not check:
    - Network/API connectivity
    - Roboflow credentials validity
    - Model output correctness
    - Full inference execution

Usage:
    python smoke_test.py
"""

import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent


REQUIRED_IMPORTS = [
    ("cv2", "opencv-python"),
    ("numpy", "numpy"),
    ("pandas", "pandas"),
    ("openpyxl", "openpyxl"),
    ("inference_sdk", "inference-sdk"),
]


REQUIRED_FILES = [
    "wrist_fracture_pipeline.py",
    "brain_tumor_pipeline.py",
    "configs/medai_features.json",
    "pipeline_config.json",
    "brain_tumor_config.json",
]


def print_section(title: str) -> None:
    print(f"\n=== {title} ===")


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
    config_paths = [
        ROOT / "configs" / "medai_features.json",
        ROOT / "pipeline_config.json",
        ROOT / "brain_tumor_config.json",
    ]

    for config_path in config_paths:
        if not config_path.exists():
            all_ok = False
            print_fail(f"Missing config `{config_path.name}`")
            continue

        try:
            with open(config_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            print_ok(f"Loaded `{config_path.name}`")

            if config_path.name == "medai_features.json":
                features = data.get("features", {})
                print_ok(
                    "Feature flags -> "
                    f"soft_nms={features.get('soft_nms')}, "
                    f"calibration={features.get('calibration')}, "
                    f"debug={features.get('debug')}"
                )
        except Exception as exc:
            all_ok = False
            print_fail(f"Invalid JSON `{config_path.name}` -> {exc}")

    return all_ok


def check_input_dirs() -> None:
    print_section("INPUT DIRS")
    wrist_dir = ROOT / "wrist_images"
    brain_dir = ROOT / "images"

    if wrist_dir.exists():
        print_ok(f"Found wrist input directory: `{wrist_dir.name}`")
    else:
        print_warn(f"Missing wrist input directory: `{wrist_dir.name}`")

    if brain_dir.exists():
        print_ok(f"Found brain input directory: `{brain_dir.name}`")
    else:
        print_warn(f"Missing brain input directory: `{brain_dir.name}`")


def main() -> None:
    print_section("MEDAI SMOKE TEST")
    print(f"Project root: {ROOT}")

    imports_ok = check_imports()
    files_ok = check_files()
    configs_ok = check_json_configs()
    check_input_dirs()

    print_section("SUMMARY")
    if imports_ok and files_ok and configs_ok:
        print_ok("Smoke test passed. Project looks ready for a real runtime test.")
    else:
        print_fail("Smoke test found setup issues. Fix the failed items before running inference.")


if __name__ == "__main__":
    main()

