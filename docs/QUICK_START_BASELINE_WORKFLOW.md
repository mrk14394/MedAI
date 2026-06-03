# Quick Start Baseline Workflow

## Purpose
This document turns Priority 1 into a concrete workflow.

## Step 1
Use `datasets/quick_start_baselines/BASELINE_DATASET_MAP.csv` and `configs/quick_start_baselines.json` as the baseline source of truth.

## Step 2
Start with brain detection using the `MRI for Brain tumor with Bounding Boxed.zip` baseline.
Only use the smaller YOLO zip if you need a faster debug pass.

## Step 3
Run the wrist path only after the brain baseline path feels stable enough to:
- train
- infer
- save outputs
- produce readable review material

## Step 4
Use `medical5` only as a reference or stress-check dataset.
Do not let it become the main truth source for MedAI.

## Step 5
Move to `02_SERIOUS_TRAINING` only when the baseline path is repeatable and understandable.

## Practical Success Condition
A quick-start baseline is successful when it helps us learn fast without confusing the workflow, the outputs, or the next decision.
