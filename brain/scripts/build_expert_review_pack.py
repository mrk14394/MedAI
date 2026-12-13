"""Build a lightweight expert review pack from the latest MedAI brain run."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

BRAIN_ROOT = Path(__file__).resolve().parent.parent


def latest_session(base: Path) -> Path:
    sessions = sorted([path for path in base.iterdir() if path.is_dir()], key=lambda p: p.name, reverse=True)
    if not sessions:
        raise FileNotFoundError(f'No sessions found under {base}')
    return sessions[0]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build expert review pack from a MedAI brain output session.')
    parser.add_argument('--session', default='')
    parser.add_argument('--patient-id', default='BRAIN-LOCAL-DEMO')
    parser.add_argument('--output', default=str(BRAIN_ROOT / 'validation' / 'expert_review_pack'))
    return parser.parse_args()


def copy_if_exists(src: Path, dst: Path) -> None:
    if src.exists() and src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def main() -> None:
    args = parse_args()
    if args.session:
        session = Path(args.session)
    else:
        base = BRAIN_ROOT / 'outputs' / 'brain_results_upgraded' / 'scan_history' / args.patient_id
        session = latest_session(base)

    pack_root = Path(args.output)
    if pack_root.exists():
        shutil.rmtree(pack_root)
    pack_root.mkdir(parents=True, exist_ok=True)

    for image_path in session.glob('*'):
        if image_path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}:
            copy_if_exists(image_path, pack_root / 'annotated' / image_path.name)

    for subfolder in ['heatmaps', 'raw_heatmaps', 'classifier_gradcam', 'summaries', 'run_logs']:
        src_dir = session / subfolder
        if src_dir.exists():
            shutil.copytree(src_dir, pack_root / subfolder)

    for report in session.glob('*.xlsx'):
        copy_if_exists(report, pack_root / report.name)
    for metrics in session.glob('*.json'):
        copy_if_exists(metrics, pack_root / metrics.name)

    readme_text = (
        '# Expert Review Pack\n\n'
        f'Source session:\n{session}\n\n'
        'This pack contains MedAI outputs for review.\n'
        'It is not a diagnosis and does not contain clinical ground truth unless filled by an expert later.\n\n'
        'Suggested review order:\n'
        '1. Open annotated images.\n'
        '2. Compare heatmaps.\n'
        '3. Check summaries.\n'
        '4. Review spreadsheet report.\n'
        '5. Mark findings in the QA template or an expert-reviewed ground truth file.\n\n'
        'Important:\n'
        'MedAI output is AI-assisted only. Human clinical review is required.\n'
    )
    (pack_root / 'README_FOR_EXPERT_REVIEW.md').write_text(readme_text, encoding='utf-8')

    print(f'Expert review pack created: {pack_root}')
    print(f'Source session: {session}')


if __name__ == '__main__':
    main()
