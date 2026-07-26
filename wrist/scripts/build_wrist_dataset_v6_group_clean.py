"""Build Wrist v6 with source-identity and patient-level split isolation.

Consumes the exact-hash-clean v5 dataset and its provenance manifest. Roboflow
variants of one source image, multiple views of one legacy Wrist patient, and
all GRAZ views belonging to one patient are assigned to exactly one split.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path


SPLITS = ("train", "valid", "test")
PRIORITY = {"train": 0, "valid": 1, "test": 2}


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=root / "datasets/wrist_merged_v5_clean")
    parser.add_argument("--target", type=Path, default=root / "datasets/wrist_merged_v6_group_clean")
    parser.add_argument("--graz-csv", type=Path, default=Path(r"D:\Medical dataset\GRAZPEDWRI-DX\dataset.csv"))
    parser.add_argument("--audit-only", action="store_true")
    return parser.parse_args()


def atomic_json(path: Path, payload: object) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def load_graz_patients(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise FileNotFoundError(f"GRAZ patient metadata is required: {path}")
    mapping: dict[str, str] = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            mapping[row["filestem"].strip().lower()] = row["patient_id"].strip()
    if not mapping:
        raise ValueError(f"No GRAZ patient mappings loaded from {path}")
    return mapping


def source_identity(chosen_image: str, graz_patients: dict[str, str]) -> str:
    stem = Path(chosen_image).stem.lower()
    if stem.startswith("bg_"):
        stem = stem[3:]
    stem = re.sub(r"\.rf\.[0-9a-f]+$", "", stem)
    if stem.startswith("graz_"):
        filestem = stem[5:]
        patient_id = graz_patients.get(filestem)
        if patient_id is None:
            raise KeyError(f"GRAZ filestem not found in patient metadata: {filestem}")
        return f"graz_patient:{patient_id}"
    if stem.startswith("wrist_"):
        parts = stem.split("_")
        if len(parts) < 2:
            raise ValueError(f"Cannot derive legacy Wrist patient identity: {stem}")
        return f"wrist_patient:{parts[1]}"
    # HBFMID and BoneFracture sources do not expose patient metadata. Their
    # pre-Roboflow source filename is the strongest available identity.
    return stem


def audit(source: Path, graz_csv: Path) -> tuple[dict[str, object], list[dict[str, object]]]:
    manifest_path = source / "provenance_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    rows = json.loads(manifest_path.read_text(encoding="utf-8"))
    graz_patients = load_graz_patients(graz_csv)
    groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        row = dict(row)
        row["source_identity"] = source_identity(str(row["chosen_image"]), graz_patients)
        groups[str(row["source_identity"])].append(row)

    before_cross = 0
    target_counts: Counter[str] = Counter()
    target_positive: Counter[str] = Counter()
    moves: Counter[tuple[str, str]] = Counter()
    family_counts: Counter[tuple[str, str]] = Counter()
    output_rows: list[dict[str, object]] = []
    for identity, members in sorted(groups.items()):
        previous_splits = {str(member["assigned_split"]) for member in members}
        owner = max(previous_splits, key=lambda split: PRIORITY[split])
        before_cross += int(len(previous_splits) > 1)
        family = identity.split(":", 1)[0].split("_", 1)[0]
        for member in members:
            previous = str(member["assigned_split"])
            member["previous_split"] = previous
            member["assigned_split"] = owner
            member["moved_for_group_isolation"] = previous != owner
            target_counts[owner] += 1
            target_positive[owner] += int(int(member["chosen_box_count"]) > 0)
            family_counts[(family, owner)] += 1
            if previous != owner:
                moves[(previous, owner)] += 1
            output_rows.append(member)

    summary: dict[str, object] = {
        "schema_version": 1,
        "source": str(source),
        "policy": {
            "split_precedence": ["test", "valid", "train"],
            "roboflow_identity": "filename before .rf.<augmentation-hash>",
            "legacy_wrist_group": "patient prefix after wrist_",
            "graz_group": "patient_id from dataset.csv",
            "hbfmid_bonefrac_group": "pre-Roboflow source filename; patient metadata unavailable",
        },
        "source_rows": len(rows),
        "identity_groups": len(groups),
        "cross_split_identity_groups_before": before_cross,
        "cross_split_identity_groups_after": 0,
        "moves": {f"{old}_to_{new}": count for (old, new), count in sorted(moves.items())},
        "target": {
            split: {
                "images": target_counts[split],
                "positive_images": target_positive[split],
                "negative_images": target_counts[split] - target_positive[split],
            }
            for split in SPLITS
        },
        "family_split_counts": {f"{family}:{split}": count for (family, split), count in sorted(family_counts.items())},
        "limitations": [
            "HBFMID and BoneFractureYolo8 patient identifiers were unavailable; grouping uses original image identity.",
            "Technical split isolation does not replace external or prospective clinical validation.",
        ],
    }
    return summary, output_rows


def materialize(source: Path, target: Path, summary: dict[str, object], rows: list[dict[str, object]]) -> None:
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite target: {target}")
    staging = target.with_name(target.name + ".building")
    if staging.exists():
        raise FileExistsError(f"Inspect stale staging directory before retry: {staging}")
    for split in SPLITS:
        (staging / split / "images").mkdir(parents=True, exist_ok=False)
        (staging / split / "labels").mkdir(parents=True, exist_ok=False)

    hardlinks = copies = 0
    for index, row in enumerate(rows, 1):
        old_image = source / Path(str(row["output_image"]))
        old_label = source / Path(str(row["output_label"]))
        split = str(row["assigned_split"])
        new_image = staging / split / "images" / old_image.name
        new_label = staging / split / "labels" / old_label.name
        for old, new in ((old_image, new_image), (old_label, new_label)):
            if not old.is_file():
                raise FileNotFoundError(old)
            try:
                os.link(old, new)
                hardlinks += 1
            except OSError:
                shutil.copy2(old, new)
                copies += 1
        row["output_image"] = str(new_image.relative_to(staging))
        row["output_label"] = str(new_label.relative_to(staging))
        if index % 2000 == 0 or index == len(rows):
            print(f"Materialized {index}/{len(rows)}", flush=True)

    summary["materialization"] = {"hardlinks": hardlinks, "copies": copies}
    (staging / "data.yaml").write_text(
        f"path: {staging.as_posix()}\n"
        "train: train/images\n"
        "val: valid/images\n"
        "test: test/images\n\n"
        "names:\n  0: fracture\n",
        encoding="utf-8",
    )
    atomic_json(staging / "audit_summary.json", summary)
    atomic_json(staging / "provenance_manifest.json", rows)
    os.replace(staging, target)
    yaml_path = target / "data.yaml"
    yaml_path.write_text(yaml_path.read_text(encoding="utf-8").replace(staging.as_posix(), target.as_posix()), encoding="utf-8")


def main() -> None:
    args = parse_args()
    source = args.source.resolve()
    target = args.target.resolve()
    summary, rows = audit(source, args.graz_csv.resolve())
    audit_dir = Path(__file__).resolve().parents[1] / "audits"
    audit_dir.mkdir(parents=True, exist_ok=True)
    atomic_json(audit_dir / "wrist_v5_to_v6_group_audit.json", summary)
    print(json.dumps(summary, indent=2), flush=True)
    if not args.audit_only:
        materialize(source, target, summary, rows)
        print(f"Created group-isolated dataset: {target}")


if __name__ == "__main__":
    main()
