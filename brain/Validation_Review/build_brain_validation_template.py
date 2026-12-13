"""Build or refresh the real-case validation CSV template for MedAI brain.

This script scans the current brain input folder and creates a CSV the user can fill.
Existing labels or notes are preserved when possible.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build the brain real-case validation CSV template.')
    parser.add_argument('--input-folder', default=str(BRAIN_ROOT / 'inputs' / 'brain_images'))
    parser.add_argument('--output-file', default=str(BRAIN_ROOT / 'validation' / 'brain_real_case_template.csv'))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_folder = Path(args.input_folder)
    output_file = Path(args.output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    valid_ext = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
    filenames = sorted(path.name for path in input_folder.iterdir() if path.suffix.lower() in valid_ext) if input_folder.exists() else []

    existing = None
    if output_file.exists():
        try:
            existing = pd.read_csv(output_file)
        except Exception:
            existing = None

    rows = []
    existing_map = {}
    if existing is not None and 'Filename' in existing.columns:
        existing_map = {str(row['Filename']): row for _, row in existing.iterrows()}

    for filename in filenames:
        old = existing_map.get(filename)
        rows.append({
            'Filename': filename,
            'Has Tumor GT': '' if old is None else old.get('Has Tumor GT', ''),
            'Expected Primary Class': '' if old is None else old.get('Expected Primary Class', ''),
            'Notes': '' if old is None else old.get('Notes', ''),
            'Reviewed By': '' if old is None else old.get('Reviewed By', ''),
            'Case Group': '' if old is None else old.get('Case Group', ''),
        })

    df = pd.DataFrame(rows, columns=['Filename', 'Has Tumor GT', 'Expected Primary Class', 'Notes', 'Reviewed By', 'Case Group'])
    df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f'Saved validation template: {output_file}')
    print(f'Cases listed: {len(df)}')


if __name__ == '__main__':
    main()
