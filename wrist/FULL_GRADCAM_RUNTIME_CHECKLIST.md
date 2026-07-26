# Wrist Full Grad-CAM Runtime Checklist

## Purpose

This checklist is for the day we test a fuller Grad-CAM style runtime for the wrist workflow.

Current status:
- wrist workflow already runs now
- non-GradCAM explainability already exists
- this checklist is only for an explainability quality upgrade

## Important Note

Full Grad-CAM is not required to start using the wrist workflow.
The upgraded wrist assistant is already usable today.

## Start Condition

You are ready to use this checklist when:
- the upgraded wrist assistant already runs
- you want to compare a gradient-based explanation against the current non-GradCAM overlay
- you can do the comparison without blocking the main detector workflow

## Main Goal

Compare:
- current non-GradCAM wrist overlay
- future Grad-CAM style overlay

and keep the option that is more clinically readable and trustworthy.

## Step 1: Confirm Current Workflow Still Runs

Run:
- wrist\run_wrist_assistant_upgraded.ps1

Expected:
- detector works
- report works
- current explainability works

## Step 2: Confirm Python Runtime

Check the Python runtime used by wrist scripts.
Current expected runtime:
- C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe

## Step 3: Install The Needed Package Only If Necessary

If a future Grad-CAM runtime is tested, install it into the same runtime actually used by the wrist scripts.
Do not install into a different Python by accident.

## Step 4: Compare On The Same Wrist Cases

Use the same small wrist case pack for both modes.
Do not compare across different images.

Look for:
- cleaner fracture-region emphasis
- less misleading background attention
- better clinical readability
- stable runtime behavior

## Step 5: Keep Safety Behavior

Even after a future Grad-CAM runtime is added:
- detector remains the main workflow
- report still says AI-assisted only
- human review remains required

## Rollback Plan

If the new explainability mode is unstable or confusing:
1. switch back to non-GradCAM
2. keep the same wrist detector workflow
3. do not block the main assistant path

## Practical Success Criteria

The upgrade is successful if:
- the wrist workflow still runs
- outputs are easier to interpret clinically
- runtime remains practical on local hardware
- no workflow-breaking issue appears

## Current Truth

Right now MedAI wrist can already be used without full Grad-CAM runtime.
This checklist is for future explainability comparison, not for unlocking the first usable version.
