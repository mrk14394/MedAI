"""Merge 'Epic and CSCR hospital Dataset' into the existing brain_mri_classification dataset.

Source zip structure:
  Epic and CSCR hospital Dataset/Train/glioma      3018
  Epic and CSCR hospital Dataset/Train/pituitary   2504
  Epic and CSCR hospital Dataset/Train/meningioma  2183
  Epic and CSCR hospital Dataset/Train/notumor     1945
  Epic and CSCR hospital Dataset/Test/glioma        755
  Epic and CSCR hospital Dataset/Test/pituitary     626
  Epic and CSCR hospital Dataset/Test/meningioma    546
  Epic and CSCR hospital Dataset/Test/notumor       487

Target:
  D:/MedAi+Chiron/MedAI/datasets/brain_mri_classification/
    Training/glioma | meningioma | notumor | pituitary
    Testing/glioma  | meningioma | notumor | pituitary

Actions:
- Map Train -> Training, Test -> Testing
- Prefix new files with 'epic_' to avoid name collision
- Skip files that already exist
- Print before/after counts
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent

DEFAULT_ZIP = Path("D:/Medical dataset/02_SERIOUS_TRAINING/Epic and CSCR hospital Dataset.zip")
DEFAULT_DATASET = MEDAI_ROOT / "datasets" / "brain_mri_classification"

SPLIT_MAP = {"Train": "Training", "Test": "Testing"}
CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]


def count_dataset(dataset: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for split in ("Training", "Testing"):
        for cls in CLASSES:
            p = dataset / split / cls
            counts[f"{split}/{cls}"] = len(list(p.glob("*"))) if p.exists() else 0
    return counts


def merge(zip_path: Path, dataset: Path, dry_run: bool = False) -> None:
    before = count_dataset(dataset)
    print("Before merge:")
    for k, v in before.items():
        print(f"  {k}: {v}")

    added = 0
    skipped = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        all_names = zf.namelist()

        for zip_split, ds_split in SPLIT_MAP.items():
            for cls in CLASSES:
                prefix = f"Epic and CSCR hospital Dataset/{zip_split}/{cls}/"
                entries = [n for n in all_names if n.startswith(prefix) and not n.endswith("/")]

                out_dir = dataset / ds_split / cls
                if not dry_run:
                    out_dir.mkdir(parents=True, exist_ok=True)

                for entry in entries:
                    fname = Path(entry).name
                    out_path = out_dir / f"epic_{fname}"
                    if out_path.exists():
                        skipped += 1
                        continue
                    if not dry_run:
                        out_path.write_bytes(zf.read(entry))
                    added += 1

    after = count_dataset(dataset)
    print("\nAfter merge:")
    for k, v in after.items():
        delta = v - before.get(k, 0)
        print(f"  {k}: {v}  (+{delta})")
    print(f"\nAdded: {added}  Skipped(already exist): {skipped}")
    if dry_run:
        print("[DRY RUN] no files written")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge Epic/CSCR brain classification dataset.")
    parser.add_argument("--zip", default=str(DEFAULT_ZIP))
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    merge(Path(args.zip), Path(args.dataset), dry_run=args.dry_run)
    print("Done.")


if __name__ == "__main__":
    main()
