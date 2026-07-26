# Explainability Modes

## Purpose
MedAI now exposes two explainability modes in the active `wrist/` and `tumor/` workflows.

## Available Modes
- `non_gradcam`: stable MedAI box-derived heatmap
- `gradcam`: requests Grad-CAM mode

## Important Current Behavior
The active detector runtime currently does not provide a stable true Grad-CAM path.
So when `gradcam` is selected, MedAI logs a warning and falls back to the stable non-GradCAM heatmap.
This is intentional to keep the pipeline honest and reliable.

## Config Example
```json
"heatmap": {
  "explainability_mode": "non_gradcam",
  "render_mode": "classic_overlay"
}
```

Or:
```json
"heatmap": {
  "explainability_mode": "gradcam",
  "render_mode": "classic_overlay"
}
```

## Rendering Style Still Separate
Explainability mode and render style are different:
- `explainability_mode` decides Grad-CAM vs non-GradCAM logic
- `render_mode` decides visual style such as `classic_overlay` or `clinical_segments`

## Current Recommendation
- Use `non_gradcam` for real work right now
- Use `gradcam` only as an experimental request mode until the detector Grad-CAM path is implemented fully
