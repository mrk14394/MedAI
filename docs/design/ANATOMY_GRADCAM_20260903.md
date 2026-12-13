# Anatomy V10 detector Grad-CAM

Date: 2026-09-03. Scope: local Anatomy experimental inference, web and desktop.

## Method and interpretation

Anatomy replaces its blurred-box review heatmap with native Grad-CAM. The
detector, checkpoint, operating threshold (0.07), input size (768), NMS IoU
(0.70), and maximum detections (300) are unchanged. No training or promotion
is performed. This adds attribution, not demonstrated diagnostic accuracy.

The explanation targets ONLY the highest-confidence retained detection,
numbered in the annotated image. It is the positive Grad-CAM of that anchor's
pre-sigmoid fracture-class logit, with respect to the matching final neck
feature level feeding the YOLO classification branch. It does not explain all
boxes, bounding-box regression, NMS, or why an image has no finding.

Implementation: `anatomy/scripts/anatomy_gradcam.py`, version
`anatomy-native-gradcam-v1`. The verified adapter targets native FP32 PyTorch
YOLO11 with the Ultralytics 8.4.43 scores-dictionary output. Unsupported backends
or output formats report failure explicitly rather than substitute another map.

1. Run ordinary detection unchanged.
2. Recreate the same RGB / 255, square letterboxed input with `rect=False`.
3. Match the retained detection to its pre-NMS anchor using class score delta
   <= 0.0001 AND original-coordinate box IoU >= 0.98.
4. Replay the matched classification branch from its detached neck activation.
   Check that its class logit equals the full forward logit. This preserves the
   exact derivative with respect to this activation without a backbone backward
   graph. Parameter values, parameter gradients and training flags are untouched.
5. Spatially average the gradients, channel-weight the activation and apply ReLU.
6. Upsample to the letterboxed canvas, remove padding, and resize to original
   raster dimensions. Normalize by positive maximum for display only.

There is NO box-shaped mask, Gaussian spatial prior, connected-component
selection, absolute-value rescue, or forced hotspot. Off-box attribution is
retained. Red means relatively high positive attribution in this map; it is
not a disease probability. The coarse map is not a segmentation boundary and
does not prove that the model's prediction is correct.

## Output and failure behavior

The review panel shows original, numbered detections, then labelled Grad-CAM.
Standalone overlays also display method, generation status, selected finding,
relative-intensity legend, and limitations. Every image has separate explanation
metadata with model/code/config/input hashes, source layer, target anchor/logit,
letterbox transform, time, references, and `stability_status: NOT_EVALUATED`.

- `GENERATED`: positive attribution was computed; this is NOT a quality pass.
- `NO_DETECTION`: no retained detection to explain; no synthetic target selected.
- `EMPTY_MAP`: the computed positive map is empty; no hotspot is manufactured.
- `GENERATION_FAILED`: unsupported runtime, unmatched anchor, numerical error,
  or other explanation error. The detection remains available with a visibly
  failed explanation, never a silent blurred-box replacement.
- `DISABLED`: intentionally disabled in the config.

Artifacts under each session:

```text
originals/                  original rendered images
annotated/                  numbered detections
heatmaps/*.gradcam.png       labelled attribution overlays or status-only images
explanations/*.gradcam.npy   raw positive maps, when computed; float32, no pickle
explanations/*.gradcam.json  per-image provenance and limitations
review_panels/              three-view panels, compatible with existing review packs
image_summary.csv           separate inference and explanation status
run_manifest.json           method/configuration/code hash
run_summary.json            explanation status counts
```

Use `"heatmap": {"method": "disabled"}` to skip attribution when needed.
Default is `gradcam`; target policy is `highest_confidence_detection` and overlay
alpha is 0.45. DICOM/TIFF remain supported by the upstream normalizer; attribution
explains the resulting rendered raster, not the entire original DICOM volume or
every original TIFF page as a single study. No private medical image is sent to
an external service by this implementation.

## Verification and limits

The unit suite covers formula correctness, exact target matching instead of
global maximum substitution, negative/zero attribution, padding inversion,
parameter sensitivity, state/gradient preservation, hook cleanup, inference-mode
compatibility, unsupported heads, no detections and failure display.

`anatomy/scripts/validate_anatomy_gradcam.py` runs a bounded CPU engineering check
on explicitly supplied local images. It checks exact equality of detections
before/after explanation, exact repeated maps, parameter flags and checkpoint
hash preservation. This is deterministic repeatability, NOT robustness to input
perturbation, model accuracy, or independent clinical validation.

Three development-image checks: FracAtlas `IMG0003007` (a previously recorded
false-positive review case), GRAZPEDWRI-DX `wrist_0014322664726b25`, and FracAtlas
`IMG0000000` (no retained detection). Both detection cases generated maps, and
the no-detection case generated no map. This tiny engineering sample is not a
localization benchmark or evidence of clinical readiness. Positive-map timings
were approximately 0.37-0.53 seconds on CPU in this run, not an end-to-end SLA.

Per-case stability remains untested. Full parameter-randomization studies,
perturbation controls, external localization assessment, and blinded expert
review remain future research work. Only the unit fixture has a zero-weight
negative control; do not describe that as full trained-model randomization.

## References and supplied reading

- Selvaraju et al., *Grad-CAM: Visual Explanations from Deep Networks via
  Gradient-based Localization*: https://arxiv.org/abs/1610.02391
  (method; https://doi.org/10.1007/s11263-019-01228-7).
- Adebayo et al., *Sanity Checks for Saliency Maps*:
  https://arxiv.org/abs/1810.03292 (why attractive maps alone are inadequate).
- Alzubaidi et al., *Trustworthy deep learning framework for the detection of
  abnormalities in X-ray shoulder images*, PLOS ONE 2024:
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0299545
  (supplied paper; Grad-CAM/LIME and off-ROI examples, Figures 16-19 and 23-28).
- Alammar et al., *Deep Transfer Learning with Enhanced Feature Fusion for
  Detection of Abnormalities in X-ray Images*, Cancers 2023:
  https://doi.org/10.3390/cancers15154007 (supplied `cancers-15-04007.pdf`).
- Supplied *A Modified VGG19-Based Framework for Accurate and Interpretable
  Real-Time Bone Fracture Detection*: local reference
  `D:/Medical dataset/05_REFERENCES_AND_PAPERS/A_Modified_VGG19-Based_Framework_for_Accurate_and_.pdf`,
  pages 4 and 6, Figure 8. No unverified publication URL is asserted.
- CheXNet: https://arxiv.org/abs/1711.05225, section 6 uses CAM, not this
  detector-specific Grad-CAM implementation.
- FracAtlas dataset source: https://doi.org/10.6084/m9.figshare.22363012.
- GRAZPEDWRI-DX dataset source: https://doi.org/10.6084/m9.figshare.14825193.
- Ultralytics native detection implementation:
  https://docs.ultralytics.com/reference/nn/modules/head/.

Existing Brain/Wrist/Tumor explainability code and model roles are not changed.
Local verification artifacts: `C:/Users/USER/Documents/Project MedAI,CHIRON,ORNCHORN/outputs/anatomy_gradcam/`.
