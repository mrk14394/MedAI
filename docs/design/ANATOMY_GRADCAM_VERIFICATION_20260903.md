# Anatomy Grad-CAM deployment verification

Verified: 2026-09-03, approximately 02:30 ICT. Engineering verification only.

## Result

The local Anatomy application now uses native detection-specific Grad-CAM by
default, with explicit no-detection/empty/failure states. The user-authorized
V10 natural checkpoint and its frozen inference settings are unchanged. V9
remains the comparison reference. No training, clinical promotion, commit, or
push was performed in this change.

Method, limits, files, and citations:
[Anatomy Grad-CAM](ANATOMY_GRADCAM_20260903.md).

## Checks completed

- Anatomy: **95/95**, with `MEDAI_LOADER_REGRESSION=1`; no skipped tests.
- Dashboard: **17/17**, including existing DICOM/TIFF decoder tests.
- Shared: **17/17**. Combined: **129/129 passed**.
- New Grad-CAM tests: 17, included in the Anatomy total.
- Three explicitly selected local development images: 2 generated maps,
  1 no-detection status. Detection tensors before/after explanation were exactly
  equal. Repeated raw maps were exactly equal; checkpoint, training flags,
  parameter flags, and parameter gradients were unchanged.
- Both local app paths accepted synthetic DICOM, synthetic 16-bit TIFF, and
  an original 16-bit public GRAZPEDWRI-DX PNG: 3 processed, 0 failed per path.
  Each run produced 1 real Grad-CAM and 2 explicit no-detection outputs.
  Raw float32 maps, labelled PNG overlays, and provenance JSON were fetched
  successfully through the application's artifact API.
- Scoped Git whitespace checks passed. The executable was not rebuilt: the
  existing verified binary reads the updated external Anatomy runtime/config.

| Path | Job | Added Grad-CAM time on the detection case |
| --- | --- | --- |
| Web, port 8765 | `e12880e4-0439-4d73-806f-51ee498cc602` | 864.45 ms |
| Actual MedAI.exe, test port 8791 | `6dd57c1c-7b08-4e62-b3b7-a97748a5484d` | 376.91 ms |

These are individual CPU observations, not latency guarantees. Tests establish
software wiring and math/state invariants, not localization accuracy or clinical
suitability. Per-case perturbation stability is still `NOT_EVALUATED`.

## Test fixture correction

An initial app test (`16014ca7-43ce-4f79-a91e-1c98fe918fa4`) failed the verifier's
requirement for a positive-map case. The verifier had used PIL `convert('RGB')`
on a 16-bit PNG and clipped values above 255, making 93.64% of its pixels white.
The app correctly produced no retained detection and no fabricated heatmap for
that malformed fixture. The verifier was corrected to upload original PNG bytes;
the two successful runs above used the original file. No app decoder change
was made to work around the faulty test.

## Provenance and rollback

- V10 SHA256:
  `8e896b70dc91e0775d08a3793cdc326000da06f8cad3e36c894602856f1b0bfb`.
- V9 SHA256:
  `78cf62897557c331996642396bf6f4dc4966a92faf9e4e0e7a86243a5c7d523b`.
- Grad-CAM implementation SHA256:
  `b8c5cee966aca318cb1571404cb22fd95e2411acfd121ec6a776f236304738ae`.
- Existing MedAI.exe SHA256:
  `f742627274a838771c8704c46c26be91a20c224bdbb0b3aa5232a58db16fca94`.

Original source/config files and a guarded deployment manifest are retained in
`shared/runs/anatomy/deployment_backups/gradcam_20260903/`. Restore only those
scoped originals after checking for newer edits; this returns the V10-era
box-derived renderer, not a different model version. Set `heatmap.method` to
`disabled` to skip attribution without altering predictions.

The separate test desktop instance was shut down through its own API. The
existing web service on port 8765 remained running. Other modules and V11
training state were not changed.

Local proof files under
`C:/Users/USER/Documents/Project MedAI,CHIRON,ORNCHORN/outputs/anatomy_gradcam/`:

- `engineering/engineering_verification.json`
- `web_verification.json`
- `desktop_verification.json`
- `staged_pipeline/` and `desktop_runtime/`: panels, logs, manifests and maps.

The local API verifier is
`C:/Users/USER/Documents/Project MedAI,CHIRON,ORNCHORN/tools/verify_anatomy_gradcam_app.py`.
No restricted data, images, credentials, or model checkpoints were uploaded to
an external service or Git by this change.

Source of the public app fixture:
[GRAZPEDWRI-DX](https://doi.org/10.6084/m9.figshare.14825193).
