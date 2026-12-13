"""Merge 'MRI for Brain tumor with Bounding Boxed' into the existing brain detection dataset.

Source zip class mapping:  glioma=0  meningioma=1  notumor=2  pituitary=3
Target (existing) mapping: glioma=0  meningioma=1  pituitary=2

Actions:
- Extract glioma / meningioma / pituitary images+labels only (skip notumor — large whole-brain boxes)
- Remap pituitary label class id 3 -> 2
- Copy into existing train/valid split folders without overwriting existing files
- Print a before/after count summary
"""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent

DEFAULT_ZIP = Path("D:/Medical dataset/01_QUICK_START_BASELINES/MRI for Brain tumor with Bounding Boxed.zip")
DEFAULT_DATASET = MEDAI_ROOT / "datasets" / "brain_detection_yolov11"

# zip folder -> (target split, source class id, target class id)
# notumor (class 2 in zip) is intentionally excluded
SPLIT_MAP = {
    "Train": "train",
    "Val":   "valid",
}
CLASS_MAP = {
    "Glioma":     (0, 0),
    "Meningioma": (1, 1),
    "Pituitary":  (3, 2),
}


def count_split(dataset: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for split in ("train", "valid", "test"):
        img_dir = dataset / split / "images"
        counts[split] = len(list(img_dir.glob("*"))) if img_dir.exists() else 0
    return counts


def remap_label(content: str, src_id: int, dst_id: int) -> str:
    lines = []
    for line in content.strip().splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        if int(parts[0]) == src_id:
            parts[0] = str(dst_id)
        lines.append(" ".join(parts))
    return "\n".join(lines)


def merge(zip_path: Path, dataset: Path, dry_run: bool = False) -> None:
    before = count_split(dataset)
    print(f"Before merge: {before}")

    added_images = 0
    added_labels = 0
    skipped = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        all_names = zf.namelist()

        for zip_split, ds_split in SPLIT_MAP.items():
            for cls_folder, (src_id, dst_id) in CLASS_MAP.items():
                img_prefix = f"{zip_split}/{cls_folder}/images/"
                lbl_prefix = f"{zip_split}/{cls_folder}/labels/"

                img_names = [n for n in all_names if n.startswith(img_prefix) and not n.endswith("/")]
                lbl_names = {Path(n).stem: n for n in all_names if n.startswith(lbl_prefix) and n.endswith(".txt")}

                out_img_dir = dataset / ds_split / "images"
                out_lbl_dir = dataset / ds_split / "labels"
                if not dry_run:
                    out_img_dir.mkdir(parents=True, exist_ok=True)
                    out_lbl_dir.mkdir(parents=True, exist_ok=True)

                for img_entry in img_names:
                    stem = Path(img_entry).stem
                    suffix = Path(img_entry).suffix
                    out_img = out_img_dir / f"bbox_{cls_folder.lower()}_{stem}{suffix}"
                    out_lbl = out_lbl_dir / f"bbox_{cls_folder.lower()}_{stem}.txt"

                    if out_img.exists():
                        skipped += 1
                        continue

                    if not dry_run:
                        out_img.write_bytes(zf.read(img_entry))

                    if stem in lbl_names:
                        raw = zf.read(lbl_names[stem]).decode("utf-8")
                        remapped = remap_label(raw, src_id, dst_id)
                        if not dry_run:
                            out_lbl.write_text(remapped, encoding="utf-8")
                        added_labels += 1
                    else:
                        if not dry_run:
                            out_lbl.write_text("", encoding="utf-8")

                    added_images += 1

    after = count_split(dataset)
    print(f"After merge:  {after}")
    print(f"Added images: {added_images}  labels: {added_labels}  skipped(already exist): {skipped}")
    if dry_run:
        print("[DRY RUN] no files written")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge bbox brain dataset into existing detection dataset.")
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
