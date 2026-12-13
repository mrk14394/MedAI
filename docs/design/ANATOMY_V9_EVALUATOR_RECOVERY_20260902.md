# Anatomy v9 evaluation recovery — 2 September 2026

## Scope and status

**Execution recovered and completed; candidate decision: `reject_or_revise`.**
Both cohorts miss one predeclared operating-point criterion. No model promotion
or additional training was performed.

Recover evaluation of the already-completed 100-epoch candidate; do not retrain,
change weights, change cohort membership, or activate a clinical model. This is
an engineering recovery and retrospective internal evaluation, not clinical
validation or proof of state-of-the-art performance.

Run: `shared/runs/anatomy/fracture_detection/anatomy_multisource_v9_yolo/20260901T072658Z_yolo11s_img768`.

- Best checkpoint SHA256: `78cf62897557c331996642396bf6f4dc4966a92faf9e4e0e7a86243a5c7d523b`.
- Dataset build-audit SHA256: `572edaf703228536da9663029e81364ad4971ba595de4dbfaa5a937475cca65e`.
- Evaluator SHA256 during calibration: `28d338efbe5a40af5c07ccdb772061cdb5960399ee137d91b947da8cbdd6a756`.
- Runtime: Python 3.12.13, PyTorch 2.11.0+cu126, Ultralytics 8.4.43,
  RTX 4050 Laptop GPU (6 GB), NVIDIA driver 596.36. No dependency or driver upgrade performed.

## Confirmed defects and repair

1. **The effective prediction batch was the entire Python path list.** Installed
   Ultralytics converts a list through `autocast_list` and `LoadPilAndNumpy`;
   its batch size becomes the number of list elements, ignoring the requested
   prediction batch. `stream=True` streams results, but does not bound that input
   batch. Thus changing batch 8 to 1 did not address 513/3,775-image allocations.
   The replacement uses a text file manifest and `LoadImagesAndVideos`, with a
   callback verifying the actual batch before inference.
2. **PIL transformations could lose source identity.** Transformed images became
   `image0.jpg` instead of their original source names. Prediction now retains
   canonical disk paths, rejects unexpected/duplicate results, and requires
   exactly one result for every expected image.
3. **The PIL route did not preserve GRAZ 16-bit grayscale scaling.** Converting
   `I;16` PNG directly to RGB clamps values. In one real input, PIL RGB mean was
   approximately 239 versus 82 with OpenCV. Disk loading now uses the same OpenCV
   `IMREAD_COLOR` decoder as validation. A synthetic uint16 regression checks
   this behavior. This repair does not alter the application's DICOM/TIFF upload
   support or preprocess source datasets.
4. **Operating-point selection previously examined test thresholds.** The new
   launcher first selects a threshold on all 3,553 validation images, then binds
   the artifact to checkpoint, dataset audit, ordered validation paths, evaluator
   source hash, and prediction configuration. Test cohorts use that frozen
   threshold; their saved threshold sweeps are exploratory, never used for
   the candidate decision. A limited smoke test cannot issue an operating point.

The original specificity-constrained selection rule, threshold grid, cohort
definitions, and numeric candidate gates are unchanged. Detection precision and
recall from Ultralytics are distinct from image-level operating-point sensitivity
and specificity; they must not be reported interchangeably. Normal images here
mean absence of the annotated fracture target, not absence of all pathology.

## Verification and artifacts

- All 33 Anatomy tests passed, including 15 evaluator-recovery regressions and
  real installed-loader tests (`MEDAI_LOADER_REGRESSION=1`). Configure
  `PYTHONPATH` with `shared/pydeps_cuda`, `shared/pydeps`, repository root, and
  `shared` before full unittest discovery. An initial discovery without these
  paths failed importing `cv2`; the configured rerun passed.
- All three PowerShell launchers parsed without errors. A manual guard check
  confirmed that the evaluation launcher refuses a nonempty output directory
  before starting Python, including while an evaluation is running.
- Corrected 64-image engineering smoke:
  `validation_preflight/20260902T155735616707Z`.
  Actual maximum batch 8, CUDA peak allocation 643.05 MiB, prediction-phase
  RSS 1,537.26 MiB. These are smoke-run measurements, not worst-case guarantees.
- Earlier failed/incorrect-decoder smoke outputs remain under
  `validation_preflight`; none produced an eligible operating-point artifact.
  In particular `20260902T155130632340Z` is an engineering-only PIL-decoder
  attempt and must not be used as model-performance evidence.
- Interrupted historical attempts are retained under `evaluation_attempts`,
  not overwritten. Logs are under `logs`; cohort graphs remain inside each
  cohort's `ultralytics` directory. Patient images and prediction-level records
  remain local and are not intended for Git publication.

Full validation completed at 23:04:40 ICT, about 172 seconds after protocol start,
under `validation_preflight/20260902T160148441418Z`. All 3,553 images were processed;
the largest actual prediction batch was 8. Peak CUDA allocation was 643.93 MiB.
The operating point was frozen at confidence **0.10** before the recovered test
run. Validation image-level sensitivity was 0.964165 and specificity 0.905914;
detection mAP50 was 0.884244 and mAP50-95 was 0.502303. These are validation results,
not held-out test or clinical accuracy estimates.

The recovered test completed at **23:08:57 ICT**, about **214 seconds** after
protocol start. All **4,288** test images completed without OOM. Its summary is
`evaluation/evaluation_summary.json`; operating-point artifact SHA256 is
`d1c5ff05d3d1b94425050e126deb7dfc20cea8f0ac8b1b63553d462725e585ac`.

| Cohort | Images | mAP50 | mAP50-95 | Image sensitivity | Image specificity | Failed criterion |
|---|---:|---:|---:|---:|---:|---|
| FracAtlas | 513 | 0.375178 | 0.155838 | 0.555556 | 0.960000 | Sensitivity < 0.72 |
| GRAZPEDWRI-DX | 3,775 | 0.881161 | 0.501115 | 0.959684 | 0.860013 | Specificity < 0.90 |

At the validation-frozen threshold 0.10, FracAtlas missed 28 of 63 fracture-positive
images, while GRAZ produced positive predictions in 209 of 1,493 images without an
annotated fracture. These are **image-level**, not patient-level, counts. Both
cohorts passed their existing detection-recall and mAP50-95 minimum checks; neither
passed all four candidate checks. The aggregate decision is `reject_or_revise`,
not an approval to deploy or a completed clinical gate.

Maximum actual prediction batch was 8 for both cohorts. Prediction elapsed times
were 10.03 seconds (FracAtlas) and 83.19 seconds (GRAZ). Peak PyTorch CUDA allocation
reported by the test process was 643.93 MiB; reserved CUDA memory was 1,034 MiB.
These are allocator measurements, not total GPU/driver usage. Prediction-phase RSS
at cohort completion was approximately 1,615 and 1,672 MiB. Model and build-audit
hashes were unchanged after evaluation. Framework label caches may be refreshed;
no source image or annotation was edited.

Next development should investigate errors and source/body-region imbalance on
training/validation data, define a new candidate protocol in advance, and arrange
new independent evaluation data. Do not turn the now-observed test thresholds into
a tuning set while continuing to describe the result as an untouched final test.

## Interpretation limits

Partial test detection metrics had already been observed in earlier technical
attempts. The protocol repair is disclosed in every new run; this must not be
described as a prospectively preregistered independent test. No model tuning or
cohort reassignment was performed as part of this recovery. Any future tuning
informed by these results needs a new independent evaluation before an unbiased
generalization or deployment claim.

The dataset's existing leakage/label limitations and split mismatch with published
benchmarks still apply. Passing engineering execution does not pass a clinical
gate; failing the predeclared candidate checks must not be fixed by lowering them.

## Separate workstation incident

The Windows event log reports `0x116` (`VIDEO_TDR_FAILURE`) at 18:41:49 ICT on
2 September 2026; an associated report identified `nvlddmkm.sys`. This establishes
a display-driver timeout/recovery failure, not whether software, power, thermals,
or hardware was the underlying cause. The minidump could not be inspected because
Windows denied access. The prediction-list allocation defect is independently
reproducible and must not be asserted to be the proven cause of the blue screen.

No additional bugcheck event was observed during the recovered validation/test
sequence. This bounded successful workload does not certify GPU stability or
resolve the inaccessible dump investigation.

Optional user startup changes and their reversible backup are documented separately
in the local maintenance workspace. NVIDIA/CUDA, MedAI weights, datasets, and
shared runtimes were preserved. No measured claim of restoring 40% workstation
performance is made.

## References

- [Ultralytics prediction: batching and supported input sources](https://docs.ultralytics.com/modes/predict/).
  Behavior was additionally verified against the installed 8.4.43 loader source
  and executable regression tests; online documentation may describe newer versions.
- [Scikit-learn: data leakage and separation of training/validation/test](https://scikit-learn.org/stable/common_pitfalls.html).
- [Microsoft: bug check 0x116, VIDEO_TDR_FAILURE](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/bug-check-0x116---video-tdr-failure).
