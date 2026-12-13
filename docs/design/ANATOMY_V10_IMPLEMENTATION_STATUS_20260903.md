# Anatomy v10 implementation and run handoff — 3 September 2026

## Implemented and verified

- Validation-stratified, eight-criterion checkpoint selection with one global
  threshold; no dataset-name inference routing or pooled-score-only selection.
- Matched natural and 50:50 source-balanced fine-tuning arms, starting from the
  same immutable v9 weights. Planned and actual image exposures are checked.
- Train/validation membership, source image hashes, label hashes, and GRAZ
  patient isolation checks. The pilot has no test-evaluation entry point.
- AC/RAM checks, fixed single-GPU batches, per-epoch checkpoints, separate arm
  logs, grouped validation figures, review queues, and automatic paired summary.
- **50 Anatomy tests passed**, including a real two-epoch InfiniteDataLoader
  integration test and existing uint16 decoder/bounded prediction regressions.
- Full engineering workflow completed in
  `20260902T172219352486Z_engineering_smoke`: baseline, both 32-draw arms, grouped
  evaluation, selected-checkpoint hash verification, graph rendering, and report.
  Every stage stderr log was empty. Balanced exposures were exactly 16:16.
  Smoke scores are not model-quality or deployment evidence.

The first engineering attempt also completed its numeric workflow but exposed a
stock graph-renderer assumption about column names. A dedicated grouped renderer
fixed it. That earlier attempt remains preserved. Redundant filesystem path
resolution was removed: the same 20,035-record index and label hashes were
reproduced in about 8 seconds instead of about 206 seconds during smoke preparation.
This is a specific preparation-step measurement, not a claim about overall PC speed.

## Real pilot started

Experiment (local, generated artifacts are not for Git publication):

`shared/runs/anatomy/fracture_detection/anatomy_v10_balanced_pilot/20260902T172427678814Z_paired_3epoch_4096draws`

The launcher started at approximately **00:24 ICT, 3 September 2026**. Unlike the
smoke, this run rehashes all development source images before training. The pipeline
then runs v9 baseline validation, natural sampling, balanced sampling, and comparison
in separate processes so resources are released between stages.

Verified milestones (ICT): all 20,035 development image hashes and label snapshots
passed at approximately 00:31; baseline completed at 00:34:51; the natural arm
entered gradient training thereafter. At 00:36:37, epoch 1 had consumed 1,408 of
4,096 draws. This is a dated progress snapshot, not a completion claim.

Baseline selected the global validation threshold 0.07, with a worst metric/gate
ratio of 0.945651 (below 1, therefore not passing). Baseline FracAtlas image
sensitivity/specificity were 0.719512/0.925144, and GRAZ 0.981341/0.851086.
These development results must not replace or overwrite the historical v9 test.

Windows had a 15-minute AC idle-sleep timeout. A separate temporary
`SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` helper was attached
to the exact pilot launcher process and its start time. It releases its request
when that launcher exits, does not change the power plan, does not require the
display to remain on, and cannot override manual sleep/lid-close behavior.
Keep AC connected. The helper and its activation/release log are in the local
maintenance workspace, not the MedAI model code. See
[Microsoft's execution-state documentation](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate).

Each arm is limited to 3 sampled epochs of 4,096 draws, with full 3,553-image
validation after each epoch. No automatic longer training or model activation
follows. Status must be read from the live artifacts; this note alone does not
assert that training completed or that any model passed.

- Overall stage: `progress.json`; technical failure: `failure.json`.
- Per-arm stage and batch progress: `arms/<arm>/progress.json`.
- Stage stdout/stderr: `logs/<stage>.stdout.log` and `.stderr.log`.
- Frozen protocol and membership: `config/protocol.json` and
  `provenance/development_index.json`.
- Authoritative per-arm choice: `arms/<arm>/selection.json` and
  `arms/<arm>/checkpoints/selected.pt`.
- Final results, only when present: `PILOT_REPORT.md`, `metrics/comparison.json`,
  and `figures/grouped_validation_comparison.png`.

Implementation hashes frozen for this pilot:

- `train_anatomy_v10_pilot.py`: `0f8663a1a42307603ef355b853cb9646d6fb5b66f95592d4c8a8b3a75b99e84c`
- `anatomy_v10_protocol.py`: `181d3ac5b4f3d0602b516521eb6574181ff18acddf8979aa64301497316cbc76`
- Reused v9 prediction helpers: `28d338efbe5a40af5c07ccdb772061cdb5960399ee137d91b947da8cbdd6a756`

Do not edit these implementations while a frozen pilot is running. A new design
must use a new run. Existing v9 results, checkpoint, and model registry were not
changed. Other dirty repository work was left alone.

## Remaining human/data-dependent work

Review queues contain **validation-only diagnostic cases**, not eligible training
data. No labels were automatically corrected and no reviewer approval was invented.
Clinician-adjudicated training-only hard negatives and independently held-out new
patients remain follow-up requirements. Even all validation point estimates passing
does not establish generalization, clinical readiness, or Gate 1 completion.

Full design and references: [pilot protocol](ANATOMY_V10_PILOT_PROTOCOL_20260903.md).
