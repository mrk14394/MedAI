# MedAI Notes

## 2026-05-08 Runtime Usability Update

Changed:

- `wrist/scripts/wrist_local_assistant.py`
  - Added bootstrap section that auto re-launches with the known Python 3.12 runtime if VS/VS Code starts it with another Python.
  - Kept NumPy/OpenCV/Pandas loading from `shared/pydeps`.
  - Kept CUDA Torch/Ultralytics loading from `shared/pydeps_cuda`.
  - Added clear code section headers: Bootstrap, Configuration, Logging, Helpers, Inference, Metrics, Pipeline/CLI.
  - Added per-run log files under `wrist/outputs/.../run_logs`.

- `tumor/scripts/tumor_local_assistant.py`
  - Added the same bootstrap behavior for direct VS/VS Code runs.
  - Added section headers for easier debugging.
  - Added per-run log files under `tumor/outputs/.../run_logs`.

- `wrist/run_wrist_assistant.ps1` and `tumor/run_tumor_assistant.ps1`
  - Set `PYTHONPATH` with `shared/pydeps` before `shared/pydeps_cuda` so OpenCV finds the stable NumPy install first.

Why:

- VS/VS Code sometimes runs scripts with the Microsoft Store Python 3.11.
- The MedAI dependencies were installed for the Python 3.12 runtime used during training.
- Running Python 3.11 against those package folders can trigger misleading errors such as `pip install numpy` even though NumPy is present.

Expected behavior now:

- Running the assistant Python files directly should auto-switch to:
  `C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`
- Runtime logs are written for each run so debugging can start from the latest file in `run_logs`.

## Current Recommended Entry Points

Wrist:

```powershell
C:\Users\USER\Desktop\MedAI\wrist\run_wrist_assistant.ps1
```

Tumor:

```powershell
C:\Users\USER\Desktop\MedAI\tumor\run_tumor_assistant.ps1
```

Direct Python files are also supported:

```text
C:\Users\USER\Desktop\MedAI\wrist\scripts\wrist_local_assistant.py
C:\Users\USER\Desktop\MedAI\tumor\scripts\tumor_local_assistant.py
```
