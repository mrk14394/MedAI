# Wrist v6 training environment

Recorded: 2026-07-22

## Reproducible environment for the candidate run

- Python 3.11.9
- PyTorch 2.5.1+cu121
- CUDA runtime 12.1
- Ultralytics 8.4.46
- GPU: NVIDIA GeForce RTX 4050 Laptop GPU, 6 GB
- Rejected run: `shared/runs/detect/wrist_v5_clean_yolo11s`
- Approved candidate run: `shared/runs/detect/wrist_v6_group_clean_yolo11s`

The training run is pinned to the environment that created its optimizer and checkpoint state. Do not upgrade packages inside this venv while the run is active.

## Upstream version check

On 2026-07-22, PyPI reported Ultralytics 8.4.102 and PyTorch 2.13.0 as current releases. These versions must be tested in an isolated environment after the group-clean v6 checkpoint is accepted. Required compatibility checks:

1. Load the accepted `.pt` file without conversion warnings.
2. Reproduce test metrics within declared tolerance.
3. Run one-image and folder assistant smoke tests.
4. Verify CPU and RTX 4050 inference.
5. Compare exported ONNX output before changing the production environment.

No package update should be promoted solely because its version number is newer.
