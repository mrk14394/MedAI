# Anatomy V10 selected for local application inference

Date: 2026-09-03, verified at 01:56 ICT.

## User-authorized outcome

The user explicitly requested using V10 in the application now, in addition to
using it as the next training starting point. The Anatomy application default is
now `anatomy_multisource_v10_natural`. This supersedes the earlier statement in
`ANATOMY_V11_IMPLEMENTATION_STATUS_20260903.md` that the app default was unchanged.
V11 training itself has not started; its resource blocker remains a separate task.

The existing web service and `release/MedAI.exe` both resolve their inference
script, configuration and model registry from this local MedAI checkout. No
executable rebuild was necessary, and the existing web server was not restarted.
This is a local installation change, not a remote/public deployment.

| Setting | Selected value |
|---|---|
| Application module | Anatomy, experimental |
| Registry role | `anatomy_detection_experimental` |
| Selected checkpoint | V10 natural, evaluated epoch 1 |
| Checkpoint SHA256 | `8e896b70dc91e0775d08a3793cdc326000da06f8cad3e36c894602856f1b0bfb` |
| Global confidence threshold | 0.07 |
| Input size | 768 |
| NMS IoU | 0.70 |
| Maximum detections / rectangular inference | 300 / false |
| Clinical approval | false |

The PowerShell Anatomy launcher no longer silently overrides configuration with
the old V8 threshold 0.05 and image size 640. Explicit command-line overrides are
still possible, but their manifests do not inherit the evaluated operating-point
claim. The default selection checks the model name, checkpoint hash and settings
against the registry/config before loading the model.

V9 is registered separately as `anatomy_multisource_v9_reference`, with role
`anatomy_detection_reference_v9` and checkpoint SHA256
`78cf62897557c331996642396bf6f4dc4966a92faf9e4e0e7a86243a5c7d523b`.
Both V9 and V10 weights remain unchanged. The original V8 entry and weight also
remain available. Brain/Wrist/Tumor model roles and existing user changes were
preserved. No clinical active-model role was added for Anatomy.

## Engineering verification

- Anatomy: 78/78 tests passed, including actual loader regressions and new
  default-selection/hash/override safeguards.
- Dashboard: 17/17 tests passed, including DICOM/TIFF and compressed DICOM paths.
- Shared: 17/17 tests passed. Total: 112/112.
- Web end-to-end job `7d4f7ba4-b755-443a-8a16-2cf6d72c2bed`: synthetic DICOM and
  16-bit TIFF both normalized and inferred on CPU; 2 processed, 0 failed.
- Desktop end-to-end job `d542c270-31f4-4e8f-8043-a85cc263e3f1`: the unchanged
  executable reported desktop mode and inferred both synthetic inputs using the
  exact V10 hash, threshold 0.07, size 768; 2 processed, 0 failed.
- Both run manifests recorded experimental status, human review required and
  clinical approval false. Synthetic identifiers were absent from normalization
  manifests and raw staging was removed by the existing upload workflow.
- PowerShell launcher syntax and scoped Git whitespace checks passed.

The executable remains SHA256
`f742627274a838771c8704c46c26be91a20c224bdbb0b3aa5232a58db16fca94`.
The separate hidden desktop verification instance is shut down after testing;
the user's existing web application remains running.

Proof artifacts are local under
`C:/Users/USER/Documents/Project MedAI,CHIRON,ORNCHORN/outputs/anatomy_v10_app/`.
These tests use synthetic images and establish software/model wiring only, not
diagnostic accuracy, new model-quality evidence, or clinical suitability.

## Safety and rollback

V10 has not met every development validation criterion and has no independent
clinical validation. The application continues to show experimental/human-review
warnings. No model finding is not evidence that a fracture is absent. Scores are
uncalibrated. Existing DICOM/TIFF rendering remains supported, but uploaded-file
rendering is not automatically equivalent to the research evaluation distribution.

Original source/config/audit files were copied and SHA-verified before deployment
under `shared/runs/anatomy/deployment_backups/v10_app_20260903/`, with the exact
original targets/hashes in `deployment_targets.json`. Restoring that snapshot
would restore the previous V8 app selection, not select V9. Switching to V9 would
require an explicit, matching registry/config selection and its own wiring check.
Do not overwrite newer user edits during any rollback. No commit/push was made.

## Sources

- [FracAtlas dataset](https://doi.org/10.6084/m9.figshare.22363012).
- [GRAZPEDWRI-DX dataset](https://doi.org/10.6084/m9.figshare.14825193).
- V10 evaluation: `shared/runs/anatomy/fracture_detection/anatomy_v10_balanced_pilot/20260902T172427678814Z_paired_3epoch_4096draws/PILOT_REPORT.md`.
- Fixed development protocol: `docs/design/ANATOMY_V10_PILOT_PROTOCOL_20260903.md`.
