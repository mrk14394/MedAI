"""Prepare a detector-crop classifier dataset from Brain_Baseline-5 outputs."""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
from collections import defaultdict
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent


def copy_rows(rows, class_name: str, subset: str, target_root: Path) -> int:
    out_dir = target_root / subset / class_name
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for row in rows:
        src = Path(row["saved_crop_path"])
        if not src.exists():
            continue
        shutil.copy2(src, out_dir / src.name)
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description="Prepare detector-crop classifier dataset for MedAI.")
    parser.add_argument(
        "--manifest",
        default=str(BRAIN_ROOT / "outputs" / "classifier_crop_dataset_baseline5" / "crop_manifest.csv"),
    )
    parser.add_argument(
        "--target",
        default=str(MEDAI_ROOT / "datasets" / "brain_classifier_from_baseline5_crops"),
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--test-ratio", type=float, default=0.2)
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    target_root = Path(args.target)
    rng = random.Random(args.seed)

    if target_root.exists():
        shutil.rmtree(target_root)
    target_root.mkdir(parents=True, exist_ok=True)

    rows = []
    with manifest_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append(row)

    buckets = defaultdict(list)
    review_rows = []

    for row in rows:
        pred = (row.get("classifier_predicted_class") or "").strip().lower()
        conflict_reason = (row.get("classifier_conflict_reason") or "").strip()
        display = (row.get("classifier_display_label") or "").strip()
        stem_class = None

        if not conflict_reason and pred in {"glioma", "meningioma", "pituitary"}:
            stem_class = pred
        elif conflict_reason == "detector_positive_vs_notumor":
            stem_class = "notumor"
        else:
            review_rows.append(row)
            continue

        buckets[stem_class].append(row)

    summary = {
        "seed": args.seed,
        "test_ratio": args.test_ratio,
        "target_root": str(target_root),
        "class_counts_source": {k: len(v) for k, v in buckets.items()},
        "training_counts": {},
        "testing_counts": {},
        "review_holdout_count": len(review_rows),
    }

    for class_name, class_rows in buckets.items():
        rng.shuffle(class_rows)
        test_count = max(1, int(round(len(class_rows) * args.test_ratio))) if len(class_rows) > 1 else 1
        test_rows = class_rows[:test_count]
        train_rows = class_rows[test_count:]
        if not train_rows and test_rows:
            train_rows = test_rows[:1]
            test_rows = test_rows[1:] if len(test_rows) > 1 else []

        summary["training_counts"][class_name] = copy_rows(train_rows, class_name, "Training", target_root)
        summary["testing_counts"][class_name] = copy_rows(test_rows, class_name, "Testing", target_root)

    review_path = target_root / "review_holdout_manifest.csv"
    if review_rows:
        with review_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(review_rows[0].keys()))
            writer.writeheader()
            writer.writerows(review_rows)
    else:
        review_path.write_text("", encoding="utf-8")

    (target_root / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
