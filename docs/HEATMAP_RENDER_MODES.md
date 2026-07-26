# Heatmap Render Modes

## Purpose
MedAI supports two non-GradCAM heatmap render styles.
This keeps the same box-derived attention logic while improving clinical readability.

## Modes
- `classic_overlay`: original smooth overlay style
- `clinical_segments`: segmented attention map with quantized regions, darker background, and contour emphasis

## Current Tuned Clinical Setting
```json
"heatmap": {
  "render_mode": "clinical_segments",
  "quantize_levels": 5,
  "min_visible_intensity": 0.18,
  "background_dimming": 0.58,
  "contour_threshold": 0.66,
  "contour_thickness": 2,
  "color_map": "turbo"
}
```

## Why This Looks Closer To The Reference
- fewer levels make the attention regions more block-like
- stronger background dimming makes hotspots stand out faster
- higher visibility threshold cuts weak noisy spread
- thicker contour gives a clearer clinical boundary
- `turbo` gives a brighter segmented appearance similar to the reference direction

## Quick Tweaks
If you want a darker look like the second sample:
- set `color_map` to `inferno`

If you want an even cleaner segmented look:
- reduce `quantize_levels` to `4`
- raise `min_visible_intensity` to `0.20`

If you want a softer map:
- increase `quantize_levels` to `6` or `7`
- reduce `background_dimming` to `0.45`
```
