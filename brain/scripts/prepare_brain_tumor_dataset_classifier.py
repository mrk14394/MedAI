"""Merge the '4 classes/' portion of 'Brain Tumor Dataset.zip' into the existing
brain MRI classification dataset.

Source zip:  D:/Medical dataset/02_SERIOUS_TRAINING/Brain Tumor Dataset.zip
  └── 4 classes/
        glioma_tumor/    -> glioma
        meningioma_tumor/ -> meningioma
        normal/           -> notumor   (or no_tumor / notumor / no tumor)
        pituitary_tumor/ -> pituitary

Target: D:/MedAi+Chiron/MedAI/datasets/brain_mri_classification/
  Existing layout already has Training/ and Testing/ splits; this merge only
  touches the Training/ split (the zip has a single flat class pool).

Files are renamed with the prefix 'btd_' to avoid name collisions.
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path


# ---------------------------------------------------------------------------
# Path resolution — same pattern used across all MedAI brain scripts
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT  = SCRIPT_DIR.parent
MEDAI_ROOT  = BRAIN_ROOT.parent

DEFAULT_ZIP     = Path("D:/Medical dataset/02_SERIOUS_TRAINING/Brain Tumor Dataset.zip")
DEFAULT_DATASET = MEDAI_ROOT / "datasets" / "brain_mri_classification"

# The zip prefix that contains the relevant images
ZIP_PREFIX = "4 classes/"

# Canonical class names used by the existing dataset
CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]

# ---------------------------------------------------------------------------
# Normalisation map: lower-cased, stripped folder name -> canonical class name
#
# Covers observed variants:
#   glioma_tumor   -> glioma
#   meningioma_tumor -> meningioma
#   pituitary_tumor  -> pituitary
#   no_tumor / notumor / no tumor / normal -> notumor
# ---------------------------------------------------------------------------
def _build_class_map() -> dict[str, str]:
    raw: dict[str, str] = {}

    # Glioma variants
    for v in ("glioma", "glioma_tumor", "gliomatumor", "glioma tumor"):
        raw[v] = "glioma"

    # Meningioma variants
    for v in ("meningioma", "meningioma_tumor", "meningiomatumor", "meningioma tumor"):
        raw[v] = "meningioma"

    # Pituitary variants
    for v in ("pituitary", "pituitary_tumor", "pituitarytumor", "pituitary tumor"):
        raw[v] = "pituitary"

    # No-tumor / normal variants
    for v in ("notumor", "no_tumor", "no tumor", "notumour", "no_tumour",
              "no tumour", "normal", "healthy"):
        raw[v] = "notumor"

    return raw


CLASS_MAP: dict[str, str] = _build_class_map()


def normalise_folder_name(raw: str) -> str | None:
    """Return the canonical class name for *raw*, or None if unrecognised."""
    key = raw.lower().strip().replace("-", "_").replace(" ", "_")
    # Try exact match first
    if key in CLASS_MAP:
        return CLASS_MAP[key]
    # Fallback: check whether any canonical name is a substring
    for canonical in CLASSES:
        if canonical in key:
            return canonical
    return None


# ---------------------------------------------------------------------------
# Dataset helpers
# ---------------------------------------------------------------------------

def count_dataset(dataset: Path) -> dict[str, int]:
    """Count images in each Training/<class> folder."""
    counts: dict[str, int] = {}
    for cls in CLASSES:
        p = dataset / "Training" / cls
        counts[cls] = len(list(p.glob("*"))) if p.exists() else 0
    return counts


# ---------------------------------------------------------------------------
# Core merge logic
# ---------------------------------------------------------------------------

def merge(zip_path: Path, dataset: Path, dry_run: bool = False) -> None:
    """Extract '4 classes/' images from *zip_path* into *dataset*/Training/."""

    if not zip_path.exists():
        raise FileNotFoundError(f"Source zip not found: {zip_path}")

    before = count_dataset(dataset)
    print("Before merge:")
    for cls, n in before.items():
        print(f"  Training/{cls}: {n}")

    # Counters
    added_per_class: dict[str, int] = {cls: 0 for cls in CLASSES}
    skipped_exist   = 0
    skipped_unknown = 0
    total_added     = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        all_names = zf.namelist()

        # Collect only entries under "4 classes/" that are actual files
        relevant = [
            n for n in all_names
            if n.startswith(ZIP_PREFIX) and not n.endswith("/")
        ]

        if not relevant:
            raise RuntimeError(
                f"No entries found under prefix '{ZIP_PREFIX}' inside {zip_path.name}.\n"
                "Check the zip structure and adjust ZIP_PREFIX if needed."
            )

        # Discover folder names present in zip (second path component)
        discovered: set[str] = set()
        for entry in relevant:
            parts = entry[len(ZIP_PREFIX):].split("/")
            if parts:
                discovered.add(parts[0])

        print(f"\nDiscovered source folders: {sorted(discovered)}")

        # Build per-folder entry list
        for folder in sorted(discovered):
            canonical = normalise_folder_name(folder)
            if canonical is None:
                print(f"  WARNING: cannot map folder '{folder}' to a known class — skipping.")
                skipped_unknown += len(
                    [n for n in relevant if n.startswith(f"{ZIP_PREFIX}{folder}/")]
                )
                continue

            folder_prefix = f"{ZIP_PREFIX}{folder}/"
            entries = [n for n in relevant if n.startswith(folder_prefix)]

            out_dir = dataset / "Training" / canonical
            if not dry_run:
                out_dir.mkdir(parents=True, exist_ok=True)

            for entry in entries:
                fname  = Path(entry).name
                out_path = out_dir / f"btd_{fname}"

                if out_path.exists():
                    skipped_exist += 1
                    continue

                if not dry_run:
                    out_path.write_bytes(zf.read(entry))

                added_per_class[canonical] += 1
                total_added += 1

    # Summary
    after = count_dataset(dataset)
    print("\nPer-class images added:")
    for cls in CLASSES:
        delta = after[cls] - before[cls]
        print(f"  {cls}: {added_per_class[cls]} added  (total now: {after[cls]}, delta: +{delta})")

    print(f"\nTotal added      : {total_added}")
    print(f"Skipped (exist)  : {skipped_exist}")
    print(f"Skipped (unknown): {skipped_unknown}")

    if dry_run:
        print("\n[DRY RUN] no files were written to disk.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Merge '4 classes/' from Brain Tumor Dataset.zip into brain_mri_classification."
    )
    parser.add_argument(
        "--zip",
        default=str(DEFAULT_ZIP),
        help="Path to 'Brain Tumor Dataset.zip'",
    )
    parser.add_argument(
        "--dataset",
        default=str(DEFAULT_DATASET),
        help="Root of the brain_mri_classification dataset",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan and report without writing any files",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    merge(Path(args.zip), Path(args.dataset), dry_run=args.dry_run)
    print("\nDone.")


if __name__ == "__main__":
    main()
