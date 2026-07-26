# Clinical evaluation protocol template

This template must be completed and approved before a clinical-performance
claim. Training, internal validation, and demo review do not count as a clinical
study.

## Pre-registration fields

- intended use, target population, setting, modality, exclusions;
- primary and secondary endpoints with direction and margin;
- unit of analysis: patient, study, image, lesion, or task;
- reference standard, number and qualification of readers, adjudication;
- sample-size/power calculation and confidence-interval method;
- locked model/version/configuration and predefined failure policy;
- site/device/time-period separation and duplicate/patient grouping;
- subgroup/error slices and missing-data handling;
- human-alone versus human-plus-AI comparison when workflow benefit is claimed.

## Minimum imaging metrics

Report patient/study sensitivity and specificity with confidence intervals,
precision/PPV and NPV at a locked threshold, calibration, abstention rate,
localization performance when claimed, false positives per image, and stratified
failure analysis. Include normal cases and clinically meaningful mimics.

## Visual review

Readers separately score localization usefulness, map fidelity, readability,
false reassurance risk, and whether the visualization changes or delays review.
Grad-CAM and box-derived maps are evaluated separately and are never treated as
ground-truth lesion segmentation.

## CHIRON evaluation

Use simulated cases first. Measure omission rate, incorrect completion,
handover completeness, escalation capture, task burden/time, alert fatigue,
privacy errors, and recovery from stale/contradictory orders. No medication task
is executed from prototype output.

## Stop rules

Stop the evaluation for suspected patient harm, PHI exposure, cross-patient
record association, order/identity interlock failure, irreproducible model
version, or unreviewed change to the locked protocol.
