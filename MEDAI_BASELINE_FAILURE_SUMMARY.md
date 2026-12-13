# MedAI Baseline Failure Summary

## Purpose
This note summarizes the current baseline state of MedAI before deeper retraining or major dataset escalation.
It is not a clinical evaluation.
It is a practical engineering summary to guide review and next-step decisions.

## Current Baseline Runs
### Brain baseline
- precision: 0.460
- recall: 0.347
- mAP50: 0.315
- mAP50-95: 0.198
- run note: `BASELINE_BRAIN_RUN_NOTE.md`

### Wrist baseline
- precision: 0.522
- recall: 0.479
- mAP50: 0.456
- mAP50-95: 0.184
- run note: `BASELINE_WRIST_RUN_NOTE.md`

## What Looks Usable
- the quick-start baseline path works end-to-end
- CPU-safe training runs complete successfully
- the project now has a repeatable baseline workflow
- MedAI outputs are organized well enough to be reviewed by clinicians
- the system is ready for plausibility and workflow feedback even though it is not clinically validated

## What Clearly Remains Weak
- brain localization performance is still limited at baseline level
- wrist performance is better than brain, but still not strong enough for confident workflow claims
- current metrics are useful as a starting point, not as a deployment argument
- baseline numbers alone do not show whether highlighted regions are clinically plausible
- false positive and false negative patterns still need human review, not just numeric review

## Main Risks
- over-reading baseline metrics as clinical usefulness
- pushing into serious retraining before clinician plausibility feedback arrives
- optimizing only for score improvement while ignoring workflow readability and failure modes
- treating dataset convenience as a substitute for expert ground truth

## Working Interpretation
At this stage, MedAI has crossed the threshold from idea to functioning prototype baseline.
It has not crossed the threshold into clinical trust.

The next high-value step is clinician review of outputs, not aggressive expansion of scope.
That feedback should help determine whether the next move is:
- threshold and output cleanup
- dataset refinement
- negative-case integration
- or more serious retraining

## Current Recommendation
Do not make bigger claims yet.
Use the current baseline outputs as discussion material.
Gather plausibility, workflow, wording, and failure-mode feedback first.
Then decide how to train smarter rather than simply training harder.
