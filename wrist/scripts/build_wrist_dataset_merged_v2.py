"""Build merged wrist fracture detection dataset v2 — includes GRAZPEDWRI-DX.

Sources merged:
  1. wrist_dataset        — current production dataset (1,742 train, class 0 = fracture)
  2. HBFMID               — 10-class fracture types from ZIP (fracture→0, Healthy→negative)
  3. BoneFractureYolo8    — 7-class multi-anatomy from ZIP (wrist/fingers→0, others→negative)
  4. GRAZPEDWRI-DX        — 20,327 clinical pediatric wrist X-rays (9-class, fracture/periosteal/pronator→0)
                            Uses dataset.csv for patient-stratified split to prevent leakage.

Output: datasets/wrist_merged_v2/
  train/images/  train/labels/
  valid/images/  valid/labels/
  test/images/   test/labels/
  data.yaml
  build_report.json

Usage:
  python build_wrist_dataset_merged_v2.py
  python build_wrist_dataset_merged_v2.py --dry-run
  python build_wrist_dataset_merged_v2.py --skip-graz   # skip GRAZPEDWRI-DX if not extracted yet
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import random
import shutil
import sys
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Optional

# ============================================================
# Paths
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

SOURCE_GRAZ_DIR   = Path(r"D:\Medical dataset\GRAZPEDWRI-DX")
GRAZ_IMAGES_PARTS = ["images_part1", "images_part2", "images_part3", "images_part4"]
GRAZ_LABELS_DIR   = SOURCE_GRAZ_DIR / "folder_structure" / "yolov5" / "labels"
GRAZ_CSV          = SOURCE_GRAZ_DIR / "dataset.csv"

DEFAULT_OUTPUT = DATASETS / "wrist_merged_v2"

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS   = ("train", "valid", "test")

# ============================================================
# Class remaps
# ============================================================

# HBFMID nc=10: Comminuted=0 Greenstick=1 Healthy=2 Linear=3
#               OblDisp=4 Oblique=5 Segmental=6 Spiral=7 TransDisp=8 Transverse=9
HBFMID_REMAP          = {0: 0, 1: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0}
HBFMID_NEGATIVE_CLASSES = {2}   # Healthy

# BoneFractureYolo8 nc=7: elbow=0 fingers=1 forearm=2 humerus_frac=3 humerus=4 shoulder=5 wrist=6
BONEFRAC2_REMAP          = {1: 0, 6: 0}   # fingers_pos, wrist_pos -> fracture
BONEFRAC2_NEGATIVE_CLASSES = {0, 2, 3, 4, 5}

# GRAZPEDWRI-DX nc=9: boneanomaly=0 bonelesion=1 foreignbody=2 fracture=3
#                      metal=4 periostealreaction=5 pronatorsign=6 softtissue=7 text=8
# fracture(3), periostealreaction(5), pronatorsign(6) -> fracture (class 0)
# text(8) -> skip box entirely (don't make negative, just drop the box)
# others (0,1,2,4,7) -> drop box; if only these remain -> empty label = negative
GRAZ_REMAP          = {3: 0, 5: 0, 6: 0}
GRAZ_SKIP_CLASSES   = {8}       # text annotation — ignore box, don't count as negative trigger


# ============================================================
# Helpers
# ============================================================

def make_dirs(output: Path) -> None:
    for split in SPLITS:
        (output / split / "images").mkdir(parents=True, exist_ok=True)
        (output / split / "labels").mkdir(parents=True, exist_ok=True)


def remap_label_content(
    raw: str,
    remap: dict[int, int],
    negative_classes: set[int],
    skip_classes: set[int] | None = None,
) -> str:
    """Remap YOLO label string.

    - remap[cls]  -> mapped class id (kept)
    - skip_classes -> box dropped silently (not counted for negative decision)
    - negative_classes or unknown -> box dropped (image may become negative)
    Returns empty string if no kept boxes.
    """
    skip_classes = skip_classes or set()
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
        # else: skip or negative — just drop the box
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


def extract_image_from_zip(zf: zipfile.ZipFile, member: str, dst: Path, dry_run: bool) -> None:
    if dry_run:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zf.open(member) as src_f, open(dst, "wb") as dst_f:
        shutil.copyfileobj(src_f, dst_f)


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


# ============================================================
# Source 1: wrist_dataset
# ============================================================

def process_wrist_dataset(src: Path, output: Path, stats: dict, dry_run: bool) -> None:
    log("=== SOURCE 1: wrist_dataset ===")
    prefix = "wrist_"
    for split in SPLITS:
        img_dir = src / split / "images"
        lbl_dir = src / split / "labels"
        if not img_dir.exists():
            continue
        count_img = count_lbl = count_neg = 0
        for img_path in sorted(img_dir.iterdir()):
            if img_path.suffix.lower() not in IMG_EXTS:
                continue
            lbl_path = lbl_dir / (img_path.stem + ".txt")
            copy_image(img_path, output / split / "images" / (prefix + img_path.name), dry_run)
            count_img += 1
            raw = lbl_path.read_text(encoding="utf-8").strip() if lbl_path.exists() else ""
            write_label(output / split / "labels" / (prefix + img_path.stem + ".txt"), raw, dry_run)
            if raw:
                count_lbl += 1
            else:
                count_neg += 1
        log(f"  [{split}] images={count_img}  annotated={count_lbl}  negatives={count_neg}")
        stats.setdefault("wrist_dataset", {})[split] = {"images": count_img, "annotated": count_lbl, "negatives": count_neg}


# ============================================================
# Source 2: HBFMID
# ============================================================

def process_hbfmid(zip_path: Path, inner_prefix: str, output: Path, stats: dict, dry_run: bool) -> None:
    log("=== SOURCE 2: HBFMID ===")
    if not zip_path.exists():
        log(f"  ZIP not found: {zip_path} — skip")
        return
    prefix = "hbfmid_"
    with zipfile.ZipFile(zip_path) as zf:
        all_names = zf.namelist()
        for split in SPLITS:
            img_names = [n for n in all_names
                         if n.startswith(f"{inner_prefix}/{split}/images/")
                         and PurePosixPath(n).suffix.lower() in IMG_EXTS]
            lbl_map = {PurePosixPath(n).stem: n for n in all_names
                       if n.startswith(f"{inner_prefix}/{split}/labels/") and n.endswith(".txt")}
            count_img = count_lbl = count_neg = 0
            for img_member in sorted(img_names):
                pp = PurePosixPath(img_member)
                stem = pp.stem
                extract_image_from_zip(zf, img_member,
                    output / split / "images" / (prefix + pp.name), dry_run)
                count_img += 1
                raw = zf.read(lbl_map[stem]).decode("utf-8") if stem in lbl_map else ""
                remapped = remap_label_content(raw, HBFMID_REMAP, HBFMID_NEGATIVE_CLASSES)
                write_label(output / split / "labels" / (prefix + stem + ".txt"), remapped, dry_run)
                if remapped.strip():
                    count_lbl += 1
                else:
                    count_neg += 1
            log(f"  [{split}] images={count_img}  annotated={count_lbl}  negatives={count_neg}")
            stats.setdefault("hbfmid", {})[split] = {"images": count_img, "annotated": count_lbl, "negatives": count_neg}


# ============================================================
# Source 3: BoneFractureYolo8
# ============================================================

def process_bonefrac2(zip_path: Path, inner_prefix: str, output: Path, stats: dict, dry_run: bool) -> None:
    log("=== SOURCE 3: BoneFractureYolo8 (wrist+fingers) ===")
    if not zip_path.exists():
        log(f"  ZIP not found: {zip_path} — skip")
        return
    prefix = "bonefrac2_"
    with zipfile.ZipFile(zip_path) as zf:
        all_names = zf.namelist()
        for split in SPLITS:
            img_names = [n for n in all_names
                         if n.startswith(f"{inner_prefix}/{split}/images/")
                         and PurePosixPath(n).suffix.lower() in IMG_EXTS]
            lbl_map = {PurePosixPath(n).stem: n for n in all_names
                       if n.startswith(f"{inner_prefix}/{split}/labels/") and n.endswith(".txt")}
            count_img = count_lbl = count_neg = 0
            for img_member in sorted(img_names):
                pp = PurePosixPath(img_member)
                stem = pp.stem
                extract_image_from_zip(zf, img_member,
                    output / split / "images" / (prefix + pp.name), dry_run)
                count_img += 1
                raw = zf.read(lbl_map[stem]).decode("utf-8") if stem in lbl_map else ""
                remapped = remap_label_content(raw, BONEFRAC2_REMAP, BONEFRAC2_NEGATIVE_CLASSES)
                write_label(output / split / "labels" / (prefix + stem + ".txt"), remapped, dry_run)
                if remapped.strip():
                    count_lbl += 1
                else:
                    count_neg += 1
            log(f"  [{split}] images={count_img}  annotated={count_lbl}  negatives={count_neg}")
            stats.setdefault("bonefrac2", {})[split] = {"images": count_img, "annotated": count_lbl, "negatives": count_neg}


# ============================================================
# Source 4: GRAZPEDWRI-DX
# ============================================================

GRAZ_SPLIT_RATIO = {"train": 0.70, "valid": 0.15, "test": 0.15}


def build_graz_patient_split(csv_path: Path, seed: int = 42) -> dict[str, str]:
    """Return {filestem: split} using patient-level stratified split.

    Patient-level split: all images of a patient go to the same split
    to prevent data leakage. Stratified by fracture_visible.
    Excludes diagnosis_uncertain=1 from train/valid (goes to test only).
    """
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # Group by patient_id
    patient_stems: dict[str, list[str]] = defaultdict(list)
    patient_fracture: dict[str, int] = {}
    patient_uncertain: dict[str, int] = {}

    for r in rows:
        pid = r["patient_id"].strip()
        patient_stems[pid].append(r["filestem"].strip())
        patient_fracture[pid] = int(r.get("fracture_visible", "0") == "1")
        if r.get("diagnosis_uncertain", "").strip() == "1":
            patient_uncertain[pid] = 1

    # Separate uncertain patients -> force to test
    uncertain_pids = {pid for pid, v in patient_uncertain.items() if v == 1}
    positive_pids  = [pid for pid, v in patient_fracture.items()
                      if v == 1 and pid not in uncertain_pids]
    negative_pids  = [pid for pid, v in patient_fracture.items()
                      if v == 0 and pid not in uncertain_pids]

    rng = random.Random(seed)
    rng.shuffle(positive_pids)
    rng.shuffle(negative_pids)

    def split_list(lst: list, ratios: dict) -> dict[str, list]:
        n = len(lst)
        n_train = int(n * ratios["train"])
        n_valid = int(n * ratios["valid"])
        return {
            "train": lst[:n_train],
            "valid": lst[n_train:n_train + n_valid],
            "test":  lst[n_train + n_valid:],
        }

    pos_splits = split_list(positive_pids, GRAZ_SPLIT_RATIO)
    neg_splits = split_list(negative_pids, GRAZ_SPLIT_RATIO)

    assignment: dict[str, str] = {}
    for split in SPLITS:
        for pid in pos_splits[split] + neg_splits[split]:
            for stem in patient_stems[pid]:
                assignment[stem] = split
    # Uncertain -> test
    for pid in uncertain_pids:
        for stem in patient_stems[pid]:
            assignment[stem] = "test"

    counts = defaultdict(int)
    for stem, split in assignment.items():
        counts[split] += 1
    log(f"  GRAZ patient split: train={counts['train']} valid={counts['valid']} test={counts['test']}")
    return assignment


def build_graz_image_map(graz_dir: Path) -> dict[str, Path]:
    """Return {stem: image_path} scanning all images_part* folders."""
    img_map: dict[str, Path] = {}
    for part in GRAZ_IMAGES_PARTS:
        part_dir = graz_dir / part
        if not part_dir.exists():
            continue
        for img_path in part_dir.iterdir():
            if img_path.suffix.lower() in IMG_EXTS:
                img_map[img_path.stem] = img_path
    return img_map


def process_grazpedwri(graz_dir: Path, output: Path, stats: dict, dry_run: bool) -> None:
    log("=== SOURCE 4: GRAZPEDWRI-DX ===")
    csv_path    = graz_dir / "dataset.csv"
    labels_dir  = graz_dir / "folder_structure" / "yolov5" / "labels"

    if not csv_path.exists():
        log(f"  dataset.csv not found at {csv_path} — skip")
        return
    if not labels_dir.exists():
        log(f"  Labels dir not found at {labels_dir} — skip (still extracting?)")
        return

    log("  Building patient-stratified split...")
    stem_to_split = build_graz_patient_split(csv_path)

    log("  Building image map from images_part1-4...")
    img_map = build_graz_image_map(graz_dir)
    log(f"  Found {len(img_map):,} images on disk")

    prefix = "graz_"
    split_counts: dict[str, dict] = {s: {"images": 0, "annotated": 0, "negatives": 0} for s in SPLITS}

    for stem, split in stem_to_split.items():
        img_path = img_map.get(stem)
        if img_path is None:
            continue  # image not extracted yet

        lbl_path = labels_dir / (stem + ".txt")
        dst_img  = output / split / "images" / (prefix + img_path.name)
        dst_lbl  = output / split / "labels"  / (prefix + stem + ".txt")

        copy_image(img_path, dst_img, dry_run)
        split_counts[split]["images"] += 1

        raw = lbl_path.read_text(encoding="utf-8").strip() if lbl_path.exists() else ""
        remapped = remap_label_content(raw, GRAZ_REMAP, set(), GRAZ_SKIP_CLASSES)
        write_label(dst_lbl, remapped, dry_run)
        if remapped.strip():
            split_counts[split]["annotated"] += 1
        else:
            split_counts[split]["negatives"] += 1

    for split in SPLITS:
        c = split_counts[split]
        log(f"  [{split}] images={c['images']}  annotated={c['annotated']}  negatives={c['negatives']}")
        stats["grazpedwri"] = split_counts


# ============================================================
# data.yaml
# ============================================================

def write_data_yaml(output: Path, dry_run: bool) -> None:
    content = f"""# Wrist fracture merged dataset v2
# Sources: wrist_dataset + HBFMID + BoneFractureYolo8 + GRAZPEDWRI-DX
# Built by build_wrist_dataset_merged_v2.py

path: {output.as_posix()}
train: train/images
val:   valid/images
test:  test/images

nc: 1
names: ['fracture']
"""
    if not dry_run:
        (output / "data.yaml").write_text(content, encoding="utf-8")
    log(f"  data.yaml -> {output / 'data.yaml'}")


# ============================================================
# Summary
# ============================================================

def print_summary(stats: dict) -> None:
    print("\n" + "=" * 65)
    print("MERGE SUMMARY — wrist_merged_v2")
    print("=" * 65)
    totals: dict[str, dict] = {}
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
        print(f"\n[{split}]  total={t['images']:,}  "
              f"annotated={t['annotated']:,}  "
              f"negatives={t['negatives']:,} ({neg_pct:.1f}%)")

    print("\nPer source:")
    for src, splits in stats.items():
        row = {s: splits.get(s, {}).get("images", 0) for s in SPLITS}
        print(f"  {src:<20} train={row['train']:>6,}  valid={row['valid']:>5,}  test={row['test']:>5,}")
    print()


# ============================================================
# Main
# ============================================================

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build merged wrist fracture YOLO dataset v2.")
    p.add_argument("--output", default=str(DEFAULT_OUTPUT))
    p.add_argument("--dry-run", action="store_true",
                   help="Count only — do not write files")
    p.add_argument("--skip-wrist-dataset",  action="store_true")
    p.add_argument("--skip-hbfmid",         action="store_true")
    p.add_argument("--skip-bonefrac2",       action="store_true")
    p.add_argument("--skip-graz",            action="store_true",
                   help="Skip GRAZPEDWRI-DX (use if still extracting)")
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    output  = Path(args.output)
    dry_run = args.dry_run

    if dry_run:
        log("DRY RUN — no files written")
    else:
        log(f"Output: {output}")
        if output.exists():
            log("Clearing existing output...")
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
    if not args.skip_graz:
        process_grazpedwri(SOURCE_GRAZ_DIR, output, stats, dry_run)

    if not dry_run:
        write_data_yaml(output, dry_run=False)
        report = {
            "built_at": datetime.now().isoformat(),
            "output": str(output),
            "class_mapping": {
                "hbfmid": "all fracture types->0; Healthy->negative",
                "bonefrac2": "wrist_pos/fingers_pos->0; others->negative",
                "grazpedwri": "fracture(3)/periostealreaction(5)/pronatorsign(6)->0; text(8)->skip box; others->negative",
            },
            "graz_split": "patient-stratified 70/15/15; diagnosis_uncertain->test only",
            "stats": stats,
        }
        (output / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    elapsed = (datetime.now() - t0).total_seconds()
    print_summary(stats)
    log(f"Done in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
