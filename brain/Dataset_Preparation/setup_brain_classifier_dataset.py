r"""Prepare the 4-class brain MRI classification dataset inside MedAI datasets.

Expected source:
- C:\Users\USER\Downloads\archive.zip

Output:
- D:\MedAI_Workspace\MedAI\datasets\brain_mri_classification
"""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent


def prepare_dataset(zip_path: Path, target_root: Path) -> Path:
    if target_root.exists():
        shutil.rmtree(target_root)
    target_root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, 'r') as archive:
        archive.extractall(target_root)
    return target_root


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Extract the brain MRI classification dataset for MedAI.')
    parser.add_argument('--zip', default=str(Path.home() / 'Downloads' / 'archive.zip'))
    parser.add_argument('--target', default=str(MEDAI_ROOT / 'datasets' / 'brain_mri_classification'))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    target = prepare_dataset(Path(args.zip), Path(args.target))
    print(f'Brain classification dataset prepared at: {target}')
    for child in sorted(target.iterdir()):
        print(child.name)


if __name__ == '__main__':
    main()
