"""Build a merged 4-class brain classifier dataset from the dataset library."""

from __future__ import annotations

import argparse
import json
import random
import shutil
import zipfile
from collections import defaultdict
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent

CLASS_MAP = {
    "glioma": "glioma",
    "glioma_tumor": "glioma",
    "meningioma": "meningioma",
    "meningioma_tumor": "meningioma",
    "pituitary": "pituitary",
    "pituitary_tumor": "pituitary",
    "notumor": "notumor",
    "normal": "notumor",
}


def normalize_ext(name: str) -> str:
    return Path(name).suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def write_from_zip(zip_path: Path, members_by_split: dict, target_root: Path, source_tag: str, limit_per_class: int = 0):
    counts = defaultdict(int)
    copied = defaultdict(int)
    with zipfile.ZipFile(zip_path, "r") as archive:
        for split_name, members in members_by_split.items():
            grouped = defaultdict(list)
            for member in members:
                grouped[member["target_class"]].append(member)
            for target_class, class_members in grouped.items():
                if limit_per_class > 0 and len(class_members) > limit_per_class:
                    random.shuffle(class_members)
                    class_members = class_members[:limit_per_class]
                out_dir = target_root / split_name / target_class
                out_dir.mkdir(parents=True, exist_ok=True)
                for item in class_members:
                    suffix = Path(item["member"]).suffix.lower()
                    out_name = f"{source_tag}_{copied[(split_name, target_class)]:06d}{suffix}"
                    copied[(split_name, target_class)] += 1
                    with archive.open(item["member"]) as src, (out_dir / out_name).open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    counts[(split_name, target_class)] += 1
    return counts


def gather_epic(zip_path: Path):
    train_members = []
    test_members = []
    with zipfile.ZipFile(zip_path, "r") as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            parts = entry.filename.split("/")
            if len(parts) < 4:
                continue
            if parts[0] != "Epic and CSCR hospital Dataset":
                continue
            split = parts[1]
            cls = parts[2].strip().lower()
            if cls not in CLASS_MAP or not normalize_ext(entry.filename):
                continue
            record = {"member": entry.filename, "target_class": CLASS_MAP[cls]}
            if split == "Train":
                train_members.append(record)
            elif split == "Test":
                test_members.append(record)
    return {"Training": train_members, "Testing": test_members}


def gather_four_class(zip_path: Path):
    training = []
    testing = []
    with zipfile.ZipFile(zip_path, "r") as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            parts = entry.filename.split("/")
            if len(parts) < 3 or parts[0] != "4 classes":
                continue
            cls = parts[1].strip().lower()
            if cls not in CLASS_MAP or not normalize_ext(entry.filename):
                continue
            record = {"member": entry.filename, "target_class": CLASS_MAP[cls]}
            # no official split here; push most to Training and some to Testing later
            training.append(record)
    grouped = defaultdict(list)
    for item in training:
        grouped[item["target_class"]].append(item)
    final_train = []
    final_test = []
    for cls, items in grouped.items():
        random.shuffle(items)
        test_count = max(1, int(round(len(items) * 0.15)))
        final_test.extend(items[:test_count])
        final_train.extend(items[test_count:])
    return {"Training": final_train, "Testing": final_test}


def copy_crop_extras(crop_root: Path, target_root: Path):
    counts = defaultdict(int)
    mappings = [
        ("detector_positive_classifier_support/glioma", "Training", "glioma"),
        ("detector_positive_classifier_support/meningioma", "Training", "meningioma"),
        ("detector_positive_classifier_support/pituitary", "Training", "pituitary"),
        ("detector_positive_classifier_conflict/detector_positive_vs_notumor", "Training", "notumor"),
    ]
    for rel_src, split_name, target_class in mappings:
        src_dir = crop_root / rel_src
        if not src_dir.exists():
            continue
        out_dir = target_root / split_name / target_class
        out_dir.mkdir(parents=True, exist_ok=True)
        for idx, src in enumerate(sorted(src_dir.glob("*"))):
            if not src.is_file():
                continue
            out_name = f"crop_{target_class}_{idx:06d}{src.suffix.lower()}"
            shutil.copy2(src, out_dir / out_name)
            counts[(split_name, target_class)] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description="Prepare a merged 4-class brain classifier dataset from the library.")
    parser.add_argument("--target", default=str(MEDAI_ROOT / "datasets" / "brain_classifier_library_merged"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--epic-zip", default=r"D:\Medical dataset\02_SERIOUS_TRAINING\Epic and CSCR hospital Dataset.zip")
    parser.add_argument("--fourclass-zip", default=r"D:\Medical dataset\02_SERIOUS_TRAINING\Brain Tumor Dataset.zip")
    parser.add_argument("--crop-root", default=str(BRAIN_ROOT / "outputs" / "classifier_crop_dataset_baseline5"))
    parser.add_argument("--fourclass-limit-per-class", type=int, default=500)
    args = parser.parse_args()

    random.seed(args.seed)
    target_root = Path(args.target)
    if target_root.exists():
        shutil.rmtree(target_root)
    target_root.mkdir(parents=True, exist_ok=True)

    summary = {
        "seed": args.seed,
        "target_root": str(target_root),
        "sources": {},
        "counts": defaultdict(int),
    }

    epic_counts = write_from_zip(
        Path(args.epic_zip),
        gather_epic(Path(args.epic_zip)),
        target_root,
        "epic",
    )
    summary["sources"]["epic"] = {f"{k[0]}/{k[1]}": v for k, v in epic_counts.items()}
    for k, v in epic_counts.items():
        summary["counts"][f"{k[0]}/{k[1]}"] += v

    four_counts = write_from_zip(
        Path(args.fourclass_zip),
        gather_four_class(Path(args.fourclass_zip)),
        target_root,
        "brain4c",
        limit_per_class=args.fourclass_limit_per_class,
    )
    summary["sources"]["brain4classes"] = {f"{k[0]}/{k[1]}": v for k, v in four_counts.items()}
    for k, v in four_counts.items():
        summary["counts"][f"{k[0]}/{k[1]}"] += v

    crop_counts = copy_crop_extras(Path(args.crop_root), target_root)
    summary["sources"]["baseline5_crops"] = {f"{k[0]}/{k[1]}": v for k, v in crop_counts.items()}
    for k, v in crop_counts.items():
        summary["counts"][f"{k[0]}/{k[1]}"] += v

    summary["counts"] = dict(summary["counts"])
    (target_root / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
