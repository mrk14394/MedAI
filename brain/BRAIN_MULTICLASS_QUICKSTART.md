# Medical 5 Quickstart

## Purpose
This folder adds a multi-class brain finding workflow for the `medical 5` dataset without replacing the existing tumor pipeline.

## Files
- `scripts/setup_medical5_dataset.py`: extract and fix the dataset layout
- `scripts/train_medical5_multiclass.py`: lightweight YOLO training entrypoint
- `scripts/brain_medical5_local_assistant.py`: local inference with clinical-style output
- `scripts/export_medical5_onnx.py`: ONNX export with optional dynamic quantization
- `medical5_local_assistant_config.json`: runtime tuning for heatmap, performance, and workflow

## Recommended flow
1. Prepare dataset
2. Train model
3. Run local assistant
4. Export ONNX if CPU deployment is needed

## Commands
```powershell
python scripts/setup_medical5_dataset.py
python scripts/train_medical5_multiclass.py --device 0
python scripts/brain_medical5_local_assistant.py
python scripts/export_medical5_onnx.py --quantize
```

## Clinical notes
- Output is always AI-assisted only
- Human review is always recommended
- Confidence and attention stability are reported separately
