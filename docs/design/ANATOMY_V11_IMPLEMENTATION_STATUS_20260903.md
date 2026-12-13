# Anatomy V10 selection and next-pilot implementation status

Snapshot: 2026-09-03 01:43 ICT.

## Completed

- User-selected development starting point: V10 natural, selected epoch 1.
- V9 and V10 immutable checkpoint hashes verified against their exact saved files.
- Separate v11 source/label sampler, trainer, launcher, tests and protocol added.
  Existing V9/V10 source and checkpoint files were not modified.
- 70/70 Anatomy unit/regression tests passed, including installed Ultralytics
  CPU loader tests, two-epoch exact sampled image order, 16-bit image decoding,
  reference identity/hash checks, and frozen-protocol tampering rejection.
- A CPU-only schedule check against all 16,482 frozen training records verified
  all five proposed source/label epochs: 1,024 draws per stratum, 3,646 distinct
  images per epoch, 574 distinct FracAtlas positive images, maximum two repeats.
  This checks sampler construction; it is NOT an executed training epoch.
- Scope is two matched five-sampled-epoch arms, both initialized from V10,
  with fresh validation of fixed V9 and V10 references.

## Not yet run / operational blocker

No v11 GPU smoke test or training run has started. The user has an active
Roblox GPU workload (PID 11952 at this snapshot). Available RAM was about
2.93 GiB at 01:42:52, below this new pilot's 4 GiB startup requirement.
No game/application was closed, no system settings changed and no waiting
automation/background queue was created. Do not describe v11 as training.

After the user frees the GPU and sufficient RAM, recheck AC/resources and run:

```powershell
& 'D:\MedAI_Workspace\MedAI\anatomy\run_train_anatomy_v11_pilot.ps1'
```

The default launcher first runs a fresh engineering smoke, then the bounded
full pilot if the smoke succeeds. Launch hidden if started as a background
helper; capture stdout/stderr to unique timestamped local logs. Inspect actual
progress/consumed sampling counts before reporting training as started.

## Deliberately unchanged / still pending

The application/clinical model registry, upload support (including DICOM/TIFF),
raw datasets, annotations, old evaluation results and unrelated user edits stay
unchanged. No test cohort was opened. No commit or push was performed.

This round isolates source/label sampling. Clinician review of ambiguous labels,
training-only hard-negative mining, and new independent evaluation remain future
work; neither V9 nor V10 is represented as clinically approved.

See `ANATOMY_V11_V10_START_PROTOCOL_20260903.md` for the fixed design and references.
