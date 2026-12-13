"""Run the upgraded MedAI brain detector against a labeled real-case validation pack."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
EXPECTED_PYTHON = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'


def relaunch_with_expected_python() -> None:
    if os.environ.get('MEDAI_BOOTSTRAPPED') == '1':
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ['MEDAI_BOOTSTRAPPED'] = '1'
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


relaunch_with_expected_python()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run brain real-case validation using the upgraded detector assistant.')
    parser.add_argument('--config', default=str(BRAIN_ROOT / 'brain_local_assistant_config.json'))
    parser.add_argument('--input-folder', default=str(BRAIN_ROOT / 'inputs' / 'brain_images'))
    parser.add_argument('--ground-truth', default=str(BRAIN_ROOT / 'validation' / 'brain_real_case_template.csv'))
    parser.add_argument('--output-folder', default=str(BRAIN_ROOT / 'outputs' / 'brain_validation_runs'))
    parser.add_argument('--device', default='cpu')
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    assistant = BRAIN_ROOT / 'scripts' / 'brain_local_assistant_upgraded.py'
    command = [
        str(EXPECTED_PYTHON if EXPECTED_PYTHON.exists() else Path(sys.executable)),
        str(assistant),
        '--config', str(args.config),
        '--input', str(args.input_folder),
        '--output', str(args.output_folder),
        '--ground-truth', str(args.ground_truth),
        '--device', str(args.device),
    ]
    print('Running brain validation:')
    print(' '.join(command))
    completed = subprocess.run(command, check=False)
    raise SystemExit(completed.returncode)


if __name__ == '__main__':
    main()
