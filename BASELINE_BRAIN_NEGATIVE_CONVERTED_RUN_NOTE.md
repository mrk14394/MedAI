# Brain Baseline Run Note - Negative Converted Dataset

## Run Type
Quick-start baseline sanity training on the MedAI-prepared negative-converted brain detector dataset.

## Dataset Used
`D:\MedAI_Datasets\prepared\brain_bbox_negative_converted_20260605_155545`

## Key Dataset Preparation Changes
- `No Tumor` label files converted to empty-label negatives
- `Pituitary` labels remapped from class `3` to class `2` in the 3-class detector branch
- label consistency cleanup applied by folder class

## Command Style
- target: brain
- device: cpu
- epochs: 1
- batch: 4
- workers: 0
- amp: off

## Output Folder
`C:\Users\USER\Documents\Codex\2026-04-23-ai-core-logic-risk-bounding-box\runs\detect\MedAI_Brain_Baseline-3`

## Validation Snapshot
- precision: 0.72355
- recall: 0.63519
- mAP50: 0.75984
- mAP50-95: 0.54405

## Comparison vs Original Brain Baseline
Original baseline:
- precision: 0.460
- recall: 0.347
- mAP50: 0.315
- mAP50-95: 0.198

Negative-converted cleaned baseline:
- precision: 0.72355
- recall: 0.63519
- mAP50: 0.75984
- mAP50-95: 0.54405

## Interpretation
The dataset restructuring materially improved baseline behavior.
This strongly suggests that the previous low precision was not only a model issue, but also a dataset-definition issue.

In particular:
- teaching the detector to draw a `No Tumor` box was harmful to the current suspicious-region localization goal
- label consistency cleanup reduced avoidable corruption during training
- the detector behaves more like a lesion localizer after conversion than in the original quick-start branch

## Remaining Caution
The source dataset still appears to contain at least one positive-folder label that is empty at source level.
That is now a minor source-quality issue rather than the main blocker.

## Practical Next Step
- inspect prediction images from `MedAI_Brain_Baseline-3`
- decide whether to run a small multi-epoch follow-up on the cleaned branch
- only then consider moving upward toward more serious training
