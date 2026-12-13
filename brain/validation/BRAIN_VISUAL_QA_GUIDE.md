# Brain Visual QA Guide

## Purpose

This workflow is for engineering review, not clinical diagnosis.

Use this when a non-clinician wants to help improve MedAI safely by marking obvious model behavior issues.

## What You Can Safely Mark

You can mark visual/system issues such as:
- box is outside the brain
- box is on text or arrows
- box is on image border
- box is on chin/neck/background
- multi-panel image confused the model
- heatmap looks unrelated to the box
- output is hard to read
- image is a teaching/illustration screenshot

## What You Should Not Mark As Clinical Truth

Do not decide clinical ground truth unless a qualified expert provides it.

Avoid filling these columns by yourself unless expert-confirmed:
- Expert Has Tumor GT
- Expert Primary Class

## Recommended Values

### Review Type
Use values like:
- engineering_qa
- dataset_label_check
- expert_review_pending
- expert_review_done

### Visual QA Status
Use values like:
- good_case
- likely_false_positive_visual
- likely_missed_visual
- wrong_location_visual
- heatmap_issue
- domain_shift_image
- needs_expert_review

### Observed Issue
Use short notes like:
- outside_brain
- edge_box
- text_overlay
- multi_panel
- teaching_image
- heatmap_unstable
- no_obvious_issue

### Model Box Looks Plausible
Use:
- YES
- NO
- UNSURE

### Heatmap Looks Plausible
Use:
- YES
- NO
- UNSURE

## Main Rule

This QA file helps engineering and debugging.
It does not replace expert clinical ground truth.

## Expert Review Later

When a clinician or radiology expert is available, they can fill:
- Expert Has Tumor GT
- Expert Primary Class
- Notes

Then we can run stronger validation metrics from expert-confirmed labels.
