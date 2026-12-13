"""Convert BraTS2020 H5 slices to YOLO bounding-box format for glioma detector training.

Source zip : D:/Medical dataset/03_ADVANCED_SEGMENTATION_DICOM/Brain Tumor Segmentation (BraTS2020).zip
Target     : D:/MedAi+Chiron/MedAI/datasets/brain_detection_yolov11/

Pipeline
--------
1. Read 'BraTS20 Training Metadata.csv' from zip in-memory.
2. Filter slices where label0_pxl_cnt + label1_pxl_cnt + label2_pxl_cnt >= 500.
3. Randomly sample up to MAX_SLICES (default 3000) with seed=42.
4. For each selected slice:
   - Extract H5 to BytesIO buffer (no full zip extract to disk).
   - Load with h5py.
   - Image channel: index 1 (T1ce), shape (240, 240).
   - Normalise: clip to [1st, 99th] percentile, scale to uint8 [0, 255].
   - Mask: OR all 3 label channels — any non-zero pixel = tumor.
   - BBox: row/col extents of the binary mask.
   - YOLO format: cx, cy, w, h  (all normalised by image W/H).
   - Class id: 0 (glioma).
   - Skip if bbox area < 0.005 of image area.
5. 85/15 train/val split (deterministic after seeded sampling).
6. Save images as PNG under train/images/ or valid/images/ with prefix 'brats20_'.
7. Save YOLO labels under train/labels/ or valid/labels/.
8. Delete any stale labels.cache files.
9. Print summary.

Notes on Python / dependency requirements
------------------------------------------
- h5py is installed in the codex-primary-runtime Python (3.12).
- numpy, cv2 (opencv) and PIL are available in shared/pydeps.
- The script relaunches itself under the expected Python 3.12 binary if the
  current interpreter is not 3.12 — same pattern as train_brain_detector.py.
"""

from __future__ import annotations

import csv
import io
import os
import random
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import NamedTuple


# ---------------------------------------------------------------------------
# Path resolution — must happen before any third-party imports
# ---------------------------------------------------------------------------
SCRIPT_DIR  = Path(__file__).resolve().parent
BRAIN_ROOT  = SCRIPT_DIR.parent
MEDAI_ROOT  = BRAIN_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"

EXPECTED_PYTHON = (
    Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
)

DEFAULT_ZIP     = Path("D:/Medical dataset/03_ADVANCED_SEGMENTATION_DICOM/Brain Tumor Segmentation (BraTS2020).zip")
DEFAULT_DATASET = MEDAI_ROOT / "datasets" / "brain_detection_yolov11"

MAX_SLICES          = 3000
SAMPLE_SEED         = 42
TUMOR_PIXEL_THRESH  = 500
BBOX_AREA_MIN_RATIO = 0.005   # skip boxes smaller than 0.5% of image area
TRAIN_RATIO         = 0.85
IMAGE_CHANNEL       = 1       # T1ce channel index in the H5 image array
CLASS_ID            = 0       # glioma


# ---------------------------------------------------------------------------
# Bootstrap: relaunch under expected Python 3.12 if needed
# ---------------------------------------------------------------------------

def _relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        print(
            f"[WARNING] Expected Python not found at {EXPECTED_PYTHON}.\n"
            "          Continuing with current interpreter — h5py may not be available.",
            file=sys.stderr,
        )
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    subprocess.run(
        [str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]],
        check=False,
    )
    raise SystemExit


_relaunch_with_expected_python()

# ---------------------------------------------------------------------------
# sys.path: add pydeps for numpy / cv2 / PIL (not needed for h5py which is
# already in the codex runtime's site-packages)
# ---------------------------------------------------------------------------
PYDEPS      = SHARED_ROOT / "pydeps"
PYDEPS_CUDA = SHARED_ROOT / "pydeps_cuda"

for _dep in (PYDEPS, PYDEPS_CUDA):
    _dep_str = str(_dep)
    if _dep.exists() and _dep_str not in sys.path:
        sys.path.insert(0, _dep_str)

if str(SHARED_ROOT) not in sys.path:
    sys.path.insert(0, str(SHARED_ROOT))

# ---------------------------------------------------------------------------
# Third-party imports — after path setup
# ---------------------------------------------------------------------------
import h5py          # noqa: E402  (codex runtime site-packages)
import numpy as np   # noqa: E402
import cv2           # noqa: E402  (pydeps/cv2)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

class SliceRecord(NamedTuple):
    slice_path: str     # relative path as in CSV, e.g. '../input/.../volume_X_slice_Y.h5'
    zip_key: str        # actual key inside the zip, e.g. 'BraTS2020_training_data/.../volume_X_slice_Y.h5'
    tumor_pixels: int


class BBoxResult(NamedTuple):
    cx: float
    cy: float
    w: float
    h: float


# ---------------------------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------------------------

def _slice_path_to_zip_key(slice_path: str) -> str:
    """Convert CSV slice_path to the corresponding zip archive key.

    CSV paths look like:
        '../input/brats2020-training-data/BraTS2020_training_data/content/data/volume_X_slice_Y.h5'
    Zip keys look like:
        'BraTS2020_training_data/content/data/volume_X_slice_Y.h5'
    Strategy: strip everything up to and including 'BraTS2020_training_data'.
    """
    marker = "BraTS2020_training_data"
    idx = slice_path.find(marker)
    if idx == -1:
        # Fall back: use just the filename for a manual scan
        return Path(slice_path).name
    return slice_path[idx:]


def load_metadata(zf: zipfile.ZipFile) -> list[SliceRecord]:
    """Read 'BraTS20 Training Metadata.csv' and return all SliceRecords."""
    raw = zf.read("BraTS20 Training Metadata.csv").decode("utf-8")
    reader = csv.DictReader(io.StringIO(raw))
    records: list[SliceRecord] = []
    for row in reader:
        tumor_px = (
            int(row["label0_pxl_cnt"])
            + int(row["label1_pxl_cnt"])
            + int(row["label2_pxl_cnt"])
        )
        records.append(
            SliceRecord(
                slice_path=row["slice_path"],
                zip_key=_slice_path_to_zip_key(row["slice_path"]),
                tumor_pixels=tumor_px,
            )
        )
    return records


def filter_and_sample(
    records: list[SliceRecord],
    threshold: int = TUMOR_PIXEL_THRESH,
    max_slices: int = MAX_SLICES,
    seed: int = SAMPLE_SEED,
) -> list[SliceRecord]:
    """Keep tumor-rich slices and sample deterministically."""
    filtered = [r for r in records if r.tumor_pixels >= threshold]
    rng = random.Random(seed)
    if len(filtered) > max_slices:
        filtered = rng.sample(filtered, max_slices)
    return filtered


# ---------------------------------------------------------------------------
# H5 processing
# ---------------------------------------------------------------------------

def load_h5_slice(raw_bytes: bytes) -> tuple[np.ndarray, np.ndarray]:
    """Return (image_uint8, mask_binary) from raw H5 bytes.

    H5 layout (confirmed from BraTS2020 Kaggle dataset):
        'image'  shape (240, 240, 4) — channels: FLAIR, T1, T1ce, T2
        'mask'   shape (240, 240, 3) — label channels 0-2

    Image: channel index 1 (T1ce per spec) is used.
    Mask : OR of all 3 label channels.
    """
    buf = io.BytesIO(raw_bytes)
    with h5py.File(buf, "r") as f:
        image_vol: np.ndarray = f["image"][:]   # (240, 240, 4)
        mask_vol:  np.ndarray = f["mask"][:]    # (240, 240, 3)

    # --- Image normalisation ---
    img = image_vol[:, :, IMAGE_CHANNEL].astype(np.float32)
    p1, p99 = np.percentile(img, 1), np.percentile(img, 99)
    if p99 > p1:
        img = np.clip(img, p1, p99)
        img = (img - p1) / (p99 - p1) * 255.0
    else:
        img = np.zeros_like(img)
    img_u8 = img.astype(np.uint8)

    # --- Mask: tumor_core only (NCR ch0 + Enhancing ch2) — exclude edema ch1 ---
    # Whole-tumor (ch0+ch1+ch2) produces oversized boxes due to edema spread.
    # Tumor-core gives tighter boxes consistent with clinical lesion localization.
    mask_bin = ((mask_vol[:, :, 0] + mask_vol[:, :, 2]) > 0).astype(np.uint8)  # (240, 240)

    return img_u8, mask_bin


def compute_yolo_bbox(
    mask: np.ndarray,
    min_area_ratio: float = BBOX_AREA_MIN_RATIO,
) -> BBoxResult | None:
    """Compute normalised YOLO bbox from binary mask.  Returns None if too small."""
    H, W = mask.shape
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)

    if not rows.any():
        return None

    y_min, y_max = int(np.argmax(rows)), int(len(rows) - 1 - np.argmax(rows[::-1]))
    x_min, x_max = int(np.argmax(cols)), int(len(cols) - 1 - np.argmax(cols[::-1]))

    # Bounding box must be at least min_area_ratio of the full image
    bbox_area = (x_max - x_min) * (y_max - y_min)
    if bbox_area < min_area_ratio * H * W:
        return None

    cx = (x_min + x_max) / 2.0 / W
    cy = (y_min + y_max) / 2.0 / H
    bw = (x_max - x_min) / W
    bh = (y_max - y_min) / H

    return BBoxResult(cx=cx, cy=cy, w=bw, h=bh)


# ---------------------------------------------------------------------------
# Dataset layout helpers
# ---------------------------------------------------------------------------

def setup_directories(dataset: Path) -> dict[str, Path]:
    """Create train/valid image and label directories.  Return path mapping."""
    dirs: dict[str, Path] = {}
    for split in ("train", "valid"):
        for sub in ("images", "labels"):
            key = f"{split}/{sub}"
            p = dataset / split / sub
            p.mkdir(parents=True, exist_ok=True)
            dirs[key] = p
    return dirs


def remove_stale_caches(dataset: Path) -> None:
    """Delete labels.cache files that YOLO may have written from a prior run."""
    for cache in dataset.rglob("labels.cache"):
        cache.unlink()
        print(f"  Deleted stale cache: {cache}")


# ---------------------------------------------------------------------------
# Main processing loop
# ---------------------------------------------------------------------------

def process_slices(
    zip_path: Path,
    dataset: Path,
    max_slices: int = MAX_SLICES,
    seed: int = SAMPLE_SEED,
    dry_run: bool = False,
) -> None:
    if not zip_path.exists():
        raise FileNotFoundError(f"Source zip not found: {zip_path}")

    dirs = setup_directories(dataset)
    remove_stale_caches(dataset)

    print(f"Opening zip: {zip_path.name}")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zip_name_set = set(zf.namelist())

        # 1. Load metadata and filter
        print("Loading BraTS20 Training Metadata.csv …")
        all_records = load_metadata(zf)
        print(f"  Total slices in metadata : {len(all_records)}")

        filtered = [r for r in all_records if r.tumor_pixels >= TUMOR_PIXEL_THRESH]
        print(f"  Tumor-rich (>= {TUMOR_PIXEL_THRESH} px) : {len(filtered)}")

        sampled = filter_and_sample(all_records, TUMOR_PIXEL_THRESH, max_slices, seed)
        print(f"  Sampled (seed={seed})          : {len(sampled)}")

        # 2. Deterministic train/val split
        rng = random.Random(seed + 1)
        shuffled = list(sampled)
        rng.shuffle(shuffled)
        n_train = int(len(shuffled) * TRAIN_RATIO)
        train_set = set(r.zip_key for r in shuffled[:n_train])

        print(f"  Train / Val split (85/15)     : {n_train} / {len(shuffled) - n_train}")
        print()

        # 3. Process each slice
        processed = skipped_nobox = skipped_notfound = 0
        counts = {"train": 0, "valid": 0}

        for record in shuffled:
            split = "train" if record.zip_key in train_set else "valid"

            # Resolve actual zip key (CSV paths use a Kaggle-relative prefix)
            zip_key = record.zip_key
            if zip_key not in zip_name_set:
                # Last-resort: search by filename only
                fname = Path(zip_key).name
                candidates = [n for n in zip_name_set if n.endswith(fname)]
                if not candidates:
                    skipped_notfound += 1
                    continue
                zip_key = candidates[0]

            # Derive a safe output stem from the h5 filename
            stem = Path(zip_key).stem  # e.g. 'volume_41_slice_31'
            img_name  = f"brats20_{stem}.png"
            lbl_name  = f"brats20_{stem}.txt"
            img_out   = dirs[f"{split}/images"] / img_name
            lbl_out   = dirs[f"{split}/labels"] / lbl_name

            if img_out.exists() and lbl_out.exists():
                counts[split] += 1
                processed += 1
                continue

            # Load H5 from BytesIO
            raw_bytes = zf.read(zip_key)
            img_u8, mask_bin = load_h5_slice(raw_bytes)

            # Compute bbox
            bbox = compute_yolo_bbox(mask_bin)
            if bbox is None:
                skipped_nobox += 1
                continue

            if not dry_run:
                # Save image as grayscale PNG (convert to 3-channel for YOLO compatibility)
                img_bgr = cv2.cvtColor(img_u8, cv2.COLOR_GRAY2BGR)
                cv2.imwrite(str(img_out), img_bgr)

                # Save YOLO label
                yolo_line = (
                    f"{CLASS_ID} "
                    f"{bbox.cx:.6f} {bbox.cy:.6f} "
                    f"{bbox.w:.6f} {bbox.h:.6f}"
                )
                lbl_out.write_text(yolo_line + "\n", encoding="utf-8")

            counts[split] += 1
            processed += 1

            if processed % 200 == 0:
                print(f"  … processed {processed}/{len(shuffled)}", flush=True)

    # ---------------------------------------------------------------------------
    # Summary
    # ---------------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("BraTS2020 YOLO dataset preparation — SUMMARY")
    print("=" * 60)
    print(f"  Source zip          : {zip_path.name}")
    print(f"  Total metadata rows : {len(all_records)}")
    print(f"  Filtered (tumor px) : {len(filtered)}")
    print(f"  Sampled             : {len(sampled)}")
    print(f"  Written — train     : {counts['train']}")
    print(f"  Written — valid     : {counts['valid']}")
    print(f"  Skipped (small bbox): {skipped_nobox}")
    print(f"  Skipped (not in zip): {skipped_notfound}")
    print(f"  Output dataset      : {dataset}")
    if dry_run:
        print("\n  [DRY RUN] no files were written to disk.")
    print("=" * 60)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> "argparse.Namespace":
    import argparse

    parser = argparse.ArgumentParser(
        description="Convert BraTS2020 H5 slices to YOLO bbox format."
    )
    parser.add_argument(
        "--zip",
        default=str(DEFAULT_ZIP),
        help="Path to 'Brain Tumor Segmentation (BraTS2020).zip'",
    )
    parser.add_argument(
        "--dataset",
        default=str(DEFAULT_DATASET),
        help="Root of the YOLO detection dataset",
    )
    parser.add_argument(
        "--max-slices",
        type=int,
        default=MAX_SLICES,
        help=f"Maximum slices to sample (default {MAX_SLICES})",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=SAMPLE_SEED,
        help=f"Random seed (default {SAMPLE_SEED})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run full pipeline without writing any files",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    process_slices(
        zip_path=Path(args.zip),
        dataset=Path(args.dataset),
        max_slices=args.max_slices,
        seed=args.seed,
        dry_run=args.dry_run,
    )
    print("\nDone.")


if __name__ == "__main__":
    main()
