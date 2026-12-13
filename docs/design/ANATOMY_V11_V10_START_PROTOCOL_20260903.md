# Anatomy v11: V10-started source/label sampling pilot

## Authorized development choice

On 2026-09-03 the user selected V10 natural as the next development starting
point and requested that both V9 and V10 remain comparison references.
This is a development selection only: the application/clinical model registry
is not changed, and no readiness or independent-test claim is made.

| Reference | Immutable checkpoint SHA256 |
|---|---|
| V9 best checkpoint from completed 100-epoch run | `78cf62897557c331996642396bf6f4dc4966a92faf9e4e0e7a86243a5c7d523b` |
| V10 natural selected epoch 1, the new training base | `8e896b70dc91e0775d08a3793cdc326000da06f8cad3e36c894602856f1b0bfb` |

Both files are verified before launch and each phase. They are never overwritten.
The original V9/V10 source, runs and evaluations remain intact. The new source
files and shared run-layout implementation are hash-bound to the new protocol.

## Hypothesis and controlled comparison

V10 balanced the sources but not fracture-positive/negative images within each
source. The audited training counts are FracAtlas 574 positive / 2,306 negative
and GRAZ 9,328 positive / 4,274 negative. This is a candidate explanation for
the observed errors, not an established cause.

Two arms start independently from the same V10 selected weights:

- `natural`: original natural-source, natural-label sampling control.
- `source_label`: exactly 25% of draws from each source x binary label stratum.

Each arm has **5 sampled epochs x 4,096 draws**, batch 4, image size 768,
workers 0, seed 14394, AdamW LR 0.0001, cosine decay, and identical augmentations.
The full dataset has 16,482 training images; a sampled epoch is not a full pass.
Each source/label arm epoch contains 1,024 draws per stratum. FracAtlas positives
therefore repeat at most twice per epoch. Repetition is not new independent data.
Both planned and consumed image order are recorded and compared exactly, alongside
source/label counts, unique images, repeat counts and the actual loader membership.
Mosaic and mixup remain off so they cannot add unaccounted source images.

The two frozen references are evaluated on the same development validation cohort
before training. Every new epoch is evaluated on all 603 FracAtlas / 2,950 GRAZ
validation images. Both trained candidates and both frozen references appear in
the final report; improvement against each reference is recorded explicitly.

## Fixed selection and limitations

Retain V10's eight gates and one global threshold grid:
0.01, 0.02, 0.03, 0.05, 0.07, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50.
No per-dataset inference-time threshold routing.

| Metric | FracAtlas minimum | GRAZ minimum |
|---|---:|---:|
| Detection recall | 0.30 | 0.74 |
| mAP50-95 | 0.1231 | 0.44 |
| Image sensitivity | 0.72 | 0.91 |
| Image specificity | 0.90 | 0.90 |

Selection maximizes the worst metric/gate ratio, then macro image balanced
accuracy, then the higher global threshold; exact checkpoint ties keep the
earlier epoch. The selected checkpoint is the byte-identical evaluated snapshot,
not the native trainer's pooled-fitness artifact. A fixed reference can remain
preferred if neither new arm improves on it.

Single seed, short exposure budget, reused development validation, prior V9 test
exposure and absent FracAtlas patient identifiers limit inference. Validation
point estimates are not clinical acceptance thresholds. New independently held-out
evaluation is required before claiming generalization or clinical readiness.

## Data handling and human review

Only manifest-authorized train/valid records are opened. Initial non-smoke audit
rehashes images and labels and checks the upstream split/content audit.
No test images are opened. No labels or source images are modified. Validation
diagnostic review queues stay validation-only and are ineligible for training.
This experiment changes sampling only: training-only hard-negative mining,
clinician adjudication of ambiguous labels, new data acquisition, and image
preprocessing changes remain separate follow-up work. DICOM/TIFF upload support
is not changed by this training experiment.

## Execution and artifacts

Use `anatomy/run_train_anatomy_v11_pilot.ps1 -Smoke` for the engineering-only
end-to-end smoke: 32 draws / arm and 32 validation images / source. It must not
be counted as model-quality evidence. The default launcher (without `-Smoke`)
runs a fresh smoke first and only starts the full pilot if the smoke exits
successfully. No retry or resource-wait background job is installed.

Startup requires AC, at least 4 GiB available RAM and no other reported GPU
compute process. During execution stop if AC disconnects, available RAM falls
below 768 MiB, batch size changes, loss becomes nonfinite, or a technical stage
fails. No apps are closed automatically; no driver or permanent power settings
are changed. There is no automatic longer training, retry, resume or promotion.

Artifacts are under `shared/runs/anatomy/fracture_detection/anatomy_v11_stratified_pilot/`.
Each experiment has `config`, `provenance`, `logs`, `metrics`, `figures`,
`baseline/v9_reference`, `baseline/v10_reference`, and separate arm folders.
The final `PILOT_REPORT.md` / `metrics/comparison.json` compare all four models.
Graphs include grouped epoch metrics and a two-source comparison. Logs, images,
predictions and checkpoints remain local and excluded from Git.

## Sources and methodology references

- FracAtlas source: https://doi.org/10.6084/m9.figshare.22363012
- GRAZPEDWRI-DX source: https://doi.org/10.6084/m9.figshare.14825193
- Ultralytics custom trainers/loaders: https://docs.ultralytics.com/usage/engine/
- Threshold selection / separate calibration: https://scikit-learn.org/stable/modules/classification_threshold.html
- Prior frozen design: `ANATOMY_V10_PILOT_PROTOCOL_20260903.md`

Installed Ultralytics 8.4.43 integration is tested locally; no dependency upgrade.
