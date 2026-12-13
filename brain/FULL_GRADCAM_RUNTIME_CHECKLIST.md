# Full Grad-CAM Runtime Checklist

## Purpose

This checklist is for the day we enable the full `jacobgil/pytorch-grad-cam` runtime in MedAI.

Current status:
- brain detection is already usable
- stage-2 classifier is already wired in
- native Grad-CAM fallback already works
- this checklist is only for upgrading explainability quality

## Important Note

Full Grad-CAM is not a blocker for starting brain workflow usage.
The current brain workflow can already run now.

## Start Condition

You are ready to use this checklist when:
- the brain detector workflow is already running
- the stage-2 classifier checkpoint already exists
- you want better classifier-side explainability than the native fallback

## Main Goal

Switch classifier explainability from:
- native_gradcam fallback

to:
- jacobgil pytorch-grad-cam

while keeping the detector workflow stable.

## Step 1: Confirm Current Workflow Still Runs

Run:
- brain\run_brain_assistant_upgraded.ps1
- brain\run_brain_classifier.ps1

Expected:
- detector works
- classifier works
- log may show `native_gradcam`

## Step 2: Confirm Python Runtime

Check which Python runtime is actually used by brain scripts.
Current expected runtime:
- `C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`

Do not install into a different Python by accident.

## Step 3: Install The Package

Target package:
- `grad-cam`

The import we want later is:
- `pytorch_grad_cam`

## Step 4: Run A Smoke Import Test

Goal:
- confirm `import pytorch_grad_cam` works in the same runtime used by MedAI

If this fails:
- do not change MedAI config yet
- keep using native fallback

## Step 5: Test Classifier First

Run:
- brain\run_brain_classifier.ps1

Check the log in:
- brain\outputs\brain_classifier_results\run_logs

Expected improvement:
- explainability changes from `native_gradcam` to `jacobgil_gradcam`

## Step 6: Test Detector + Stage 2

Run:
- brain\run_brain_assistant_upgraded.ps1

Check the log in the newest scan history folder.

Expected:
- detector still runs normally
- stage-2 classifier still runs normally
- classifier explainability uses jacobgil Grad-CAM when available

## Step 7: Compare Output Quality

Compare:
- old native Grad-CAM output
- new jacobgil Grad-CAM output

Look for:
- more localized lesion attention
- less blob-like heatmap spread
- easier clinician interpretation
- no strange runtime crashes

## Step 8: Keep Safety Behavior

Even after full Grad-CAM is installed:
- detector remains the main decision path
- classifier remains stage 2 support
- report must still say AI-assisted only
- clinical review remains required

## Rollback Plan

If anything looks unstable:
1. keep the same brain workflow
2. allow fallback back to native Grad-CAM
3. do not block detector usage

This is important because explainability upgrade should never stop the main workflow.

## Practical Success Criteria

The upgrade is successful if:
- the classifier still runs
- the detector still runs
- logs clearly show `jacobgil_gradcam`
- no workflow-breaking error appears
- heatmap output is visually more useful than the native fallback

## Current Truth

Right now MedAI can already start working.
This checklist is for improving explainability quality later, not for unlocking the first usable version.
