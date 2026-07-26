"""Build merged wrist fracture detection dataset for upgraded training.

Merges three sources into a single clean YOLO dataset:
  1. wrist_dataset        — current production dataset (already extracted, class 0 = fracture)
  2. HBFMID               — 10-class fracture dataset from ZIP (fracture types → class 0; Healthy → negative)
  3. BoneFractureYolo8    — 7-class multi-anatomy dataset from ZIP (wrist+fingers → class 0; others → negative)

Output: D:/MedAI_Workspace/MedAI/datasets/wrist_merged_v1/
  train/images/, train/labels/
  valid/images/, valid/labels/
  test/images/,  test/labels/
  data.yaml
  build_report.json

Usage:
  python build_wrist_dataset_merged.py [--output D:/path/to/output]
  python build_wrist_dataset_merged.py --dry-run   # counts only, no files written
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Optional

# ============================================================
# Paths — adjust if your folder layout differs
# ============================================================

SCRIPT_DIR  = Path(__file__).resolve().parent
WRIST_ROOT  = SCRIPT_DIR.parent
MEDAI_ROOT  = WRIST_ROOT.parent
DATASETS    = MEDAI_ROOT / "datasets"

SOURCE_WRIST_DATASET = DATASETS / "wrist_dataset"

SOURCE_HBFMID_ZIP = Path(
    r"D:\Medical dataset\01_QUICK_START_BASELINES"
    r"\Human Bone Fractures Image Dataset (HBFMID).zip"
)
HBFMID_INNER_PREFIX = (
    "Human Bone Fractures Multi-modal Image Dataset (HBFMID)/Bone Fractures Detection"
)

SOURCE_BONEFRAC2_ZIP = Path(
    r"D:\Medical dataset\02_SERIOUS_TRAINING"
    r"\Bone frac 2 with bounding box.zip"
)
BONEFRAC2_INNER_PREFIX = "BoneFractureYolo8"

DEFAULT_OUTPUT = DATASETS / "wrist_merged_v1"

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS   = ("train", "valid", "test")

# ============================================================
# HBFMID class mapping
# nc=10: Comminuted=0 Greenstick=1 Healthy=2 Linear=3
#        OblDisp=4 Oblique=5 Segmental=6 Spiral=7
#        TransDisp=8 Transverse=9
# Healthy(2) → NEGATIVE (skip box; if only class → empty label)
# All others → fracture (class 0)
# ============================================================
HBFMID_REMAP = {0: 0, 1: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0}
HBFMID_NEGATIVE_CLASSES = {2}  # Healthy

# ============================================================
# BoneFractureYolo8 class mapping
# nc=7: elbow_pos=0 fingers_pos=1 forearm=2 humerus_frac=3
#       humerus=4 shoulder_frac=5 wrist_pos=6
# wrist_pos(6) + fingers_pos(1) → fracture (class 0)
# Others → NEGATIVE (keep image, empty label)
# ============================================================
BONEFRAC2_REMAP = {1: 0, 6: 0}
BONEFRAC2_NEGATIVE_CLASSES = {0, 2, 3, 4, 5}  # non-wrist anatomy


# ============================================================
# Helpers
# ============================================================

def make_dirs(output: Path) -> None:
    for split in SPLITS:
        (output / split / "images").mkdir(parents=True, exist_ok=True)
        (output / split / "labels").mkdir(parents=True, exist_ok=True)


def short_hash(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()[:8]


def remap_label_content(
    raw: str,
    remap: dict[int, int],
    negative_classes: set[int],
) -> str:
    """Remap class indices in a YOLO label string.

    - Classes in `remap`           → mapped to remap[cls]
    - Classes in `negative_classes`→ box dropped (not written)
    - Classes in neither           → box dropped
    Returns empty string if no kept boxes (image will get empty label = negative).
    """
    kept = []
    for line in raw.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        cls = int(parts[0])
        if cls in remap:
            parts[0] = str(remap[cls])
            kept.append(" ".join(parts))
        # else: drop (either negative class or unknown)
    return "\n".join(kept)


def write_label(path: Path, content: str, dry_run: bool) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + ("\n" if content else ""), encoding="utf-8")


def copy_image(src: Path, dst: Path, dry_run: bool) -> None:
    if dry_run:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def extract_image(zf: zipfile.ZipFile, member: str, dst: Path, dry_run: bool) -> None:
    if dry_run:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zf.open(member) as src_f, open(dst, "wb") as dst_f:
        shutil.copyfileobj(src_f, dst_f)


def log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


# ============================================================
# Source 1: wrist_dataset (folder-based, already class 0)
# ============================================================

def process_wrist_dataset(
    src: Path, output: Path, stats: dict, dry_run: bool
) -> None:
    log("=== SOURCE 1: wrist_dataset ===")
    prefix = "wrist_"

    for split in SPLITS:
        img_dir = src / split / "images"
        lbl_dir = src / split / "labels"
        if not img_dir.exists():
            log(f"  [{split}] images folder missing — skip")
            continue

        count_img = count_lbl = count_neg = 0
        for img_path in sorted(img_dir.iterdir()):
            if img_path.suffix.lower() not in IMG_EXTS:
                continue
            stem = img_path.stem
            lbl_path = lbl_dir / (stem + ".txt")

            dst_img = output / split / "images" / (prefix + img_path.name)
            dst_lbl = output / split / "labels" / (prefix + stem + ".txt")

            copy_image(img_path, dst_img, dry_run)
            count_img += 1

            if lbl_path.exists():
                raw = lbl_path.read_text(encoding="utf-8").strip()
                write_label(dst_lbl, raw, dry_run)
                if not raw:
                    count_neg += 1
                else:
                    count_lbl += 1
            else:
                write_label(dst_lbl, "", dry_run)
                count_neg += 1

        log(f"  [{split}] images={count_img}  annotated={count_lbl}  negatives={count_neg}")
        stats.setdefault("wrist_dataset", {})[split] = {
            "images": count_img, "annotated": count_lbl, "negatives": count_neg
        }


# ============================================================
# Source 2: HBFMID (ZIP-based)
# ============================================================

def process_hbfmid(
    zip_path: Path, inner_prefix: str, output: Path, stats: dict, dry_run: bool
) -> None:
    log("=== SOURCE 2: HBFMID ===")
    if not zip_path.exists():
        log(f"  ZIP not found: {zip_path} — skip")
        return

    prefix = "hbfmid_"

    with zipfile.ZipFile(zip_path) as zf:
        all_names = zf.namelist()

        for split in SPLITS:
            img_prefix = f"{inner_prefix}/{split}/images/"
            lbl_prefix = f"{inner_prefix}/{split}/labels/"

            img_names = [n for n in all_names
                         if n.startswith(img_prefix)
                         and PurePosixPath(n).suffix.lower() in IMG_EXTS]
            lbl_map = {
                PurePosixPath(n).stem: n
                for n in all_names
                if n.startswith(lbl_prefix) and n.endswith(".txt")
            }

            count_img = count_lbl = count_neg = 0
            for img_member in sorted(img_names):
                pp    = PurePosixPath(img_member)
                stem  = pp.stem
                fname = pp.name

                dst_img = output / split / "images" / (prefix + fname)
                dst_lbl = output / split / "labels" / (prefix + stem + ".txt")

                extract_image(zf, img_member, dst_img, dry_run)
                count_img += 1

                lbl_member = lbl_map.get(stem)
                if lbl_member:
                    raw     = zf.read(lbl_member).decode("utf-8")
                    remapped = remap_label_content(raw, HBFMID_REMAP, HBFMID_NEGATIVE_CLASSES)
                    write_label(dst_lbl, remapped, dry_run)
                    if remapped.strip():
                        count_lbl += 1
                    else:
                        count_neg += 1
                else:
                    write_label(dst_lbl, "", dry_run)
                    count_neg += 1

            log(f"  [{split}] images={count_img}  annotated={count_lbl}  negatives={count_neg}")
            stats.setdefault("hbfmid", {})[split] = {
                "images": count_img, "annotated": count_lbl, "negatives": count_neg
            }


# ============================================================
# Source 3: BoneFractureYolo8 (ZIP-based)
# ============================================================

def process_bonefrac2(
    zip_path: Path, inner_prefix: str, output: Path, stats: dict, dry_run: bool
) -> None:
    log("=== SOURCE 3: BoneFractureYolo8 (wrist+fingers anatomy only) ===")
    if not zip_path.exists():
        log(f"  ZIP not found: {zip_path} — skip")
        return

    prefix = "bonefrac2_"

    with zipfile.ZipFile(zip_path) as zf:
        all_names = zf.namelist()

        for split in SPLITS:
            img_prefix = f"{inner_prefix}/{split}/images/"
            lbl_prefix = f"{inner_prefix}/{split}/labels/"

            img_names = [n for n in all_names
                         if n.startswith(img_prefix)
                         and PurePosixPath(n).suffix.lower() in IMG_EXTS]
            lbl_map = {
                PurePosixPath(n).stem: n
                for n in all_names
                if n.startswith(lbl_prefix) and n.endswith(".txt")
            }

            count_img = count_lbl = count_neg = 0
            for img_member in sorted(img_names):
                pp    = PurePosixPath(img_member)
                stem  = pp.stem
                fname = pp.name

                dst_img = output / split / "images" / (prefix + fname)
                dst_lbl = output / split / "labels" / (prefix + stem + ".txt")

                extract_image(zf, img_member, dst_img, dry_run)
                count_img += 1

                lbl_member = lbl_map.get(stem)
                if lbl_member:
                    raw      = zf.read(lbl_member).decode("utf-8")
                    remapped = remap_label_content(raw, BONEFRAC2_REMAP, BONEFRAC2_NEGATIVE_CLASSES)
                    write_label(dst_lbl, remapped, dry_run)
                    if remapped.strip():
                        count_lbl += 1
                    else:
                        count_neg += 1
                else:
                    write_label(dst_lbl, "", dry_run)
                    count_neg += 1

            log(f"  [{split}] images={count_img}  annotated={count_lbl}  negatives={count_neg}")
            stats.setdefault("bonefrac2", {})[split] = {
                "images": count_img, "annotated": count_lbl, "negatives": count_neg
            }


# ============================================================
# data.yaml writer
# ============================================================

def write_data_yaml(output: Path, dry_run: bool) -> None:
    content = f"""# Wrist fracture merged dataset v1
# Sources: wrist_dataset + HBFMID + BoneFractureYolo8 (wrist/fingers only)
# Built by build_wrist_dataset_merged.py

path: {output.as_posix()}
train: train/images
val:   valid/images
test:  test/images

nc: 1
names: ['fracture']
"""
    if not dry_run:
        (output / "data.yaml").write_text(content, encoding="utf-8")
    log(f"  data.yaml → {output / 'data.yaml'}")


# ============================================================
# Summary
# ============================================================

def print_summary(stats: dict) -> None:
    print("\n" + "=" * 60)
    print("MERGE SUMMARY")
    print("=" * 60)

    totals: dict[str, dict[str, int]] = {}
    for src, splits in stats.items():
        for split, counts in splits.items():
            t = totals.setdefault(split, {"images": 0, "annotated": 0, "negatives": 0})
            for k in ("images", "annotated", "negatives"):
                t[k] += counts.get(k, 0)

    for split in SPLITS:
        t = totals.get(split)
        if not t:
            continue
        neg_pct = 100 * t["negatives"] / max(t["images"], 1)
        print(f"\n[{split}]  total={t['images']}  "
              f"annotated={t['annotated']}  "
              f"negatives={t['negatives']} ({neg_pct:.1f}%)")

    print("\nPer source:")
    for src, splits in stats.items():
        row = {s: splits.get(s, {}).get("images", 0) for s in SPLITS}
        print(f"  {src:<20} train={row['train']}  valid={row['valid']}  test={row['test']}")
    print()


# ============================================================
# Main
# ============================================================

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build merged wrist fracture YOLO dataset.")
    p.add_argument("--output", default=str(DEFAULT_OUTPUT),
                   help="Output folder (default: datasets/wrist_merged_v1)")
    p.add_argument("--dry-run", action="store_true",
                   help="Count and report only — do not write files")
    p.add_argument("--skip-wrist-dataset",  action="store_true")
    p.add_argument("--skip-hbfmid",         action="store_true")
    p.add_argument("--skip-bonefrac2",       action="store_true")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    output = Path(args.output)
    dry_run = args.dry_run

    if dry_run:
        log("DRY RUN — no files will be written")
    else:
        log(f"Output: {output}")
        if output.exists():
            log("Output folder exists — clearing...")
            shutil.rmtree(output)
        make_dirs(output)

    stats: dict = {}
    t0 = datetime.now()

    if not args.skip_wrist_dataset:
        process_wrist_dataset(SOURCE_WRIST_DATASET, output, stats, dry_run)

    if not args.skip_hbfmid:
        process_hbfmid(SOURCE_HBFMID_ZIP, HBFMID_INNER_PREFIX, output, stats, dry_run)

    if not args.skip_bonefrac2:
        process_bonefrac2(SOURCE_BONEFRAC2_ZIP, BONEFRAC2_INNER_PREFIX, output, stats, dry_run)

    if not dry_run:
        write_data_yaml(output, dry_run=False)
        report = {
            "built_at": datetime.now().isoformat(),
            "output": str(output),
            "sources": {
                "wrist_dataset": str(SOURCE_WRIST_DATASET),
                "hbfmid_zip": str(SOURCE_HBFMID_ZIP),
                "bonefrac2_zip": str(SOURCE_BONEFRAC2_ZIP),
            },
            "class_mapping": {
                "hbfmid": "Comminuted/Greenstick/Linear/OblDisp/Oblique/Segmental/Spiral/TransDisp/Transverse→fracture(0); Healthy→negative",
                "bonefrac2": "wrist_pos(6)/fingers_pos(1)→fracture(0); elbow/forearm/humerus/shoulder→negative",
            },
            "stats": stats,
        }
        (output / "build_report.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )

    elapsed = (datetime.now() - t0).total_seconds()
    print_summary(stats)
    log(f"Done in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
