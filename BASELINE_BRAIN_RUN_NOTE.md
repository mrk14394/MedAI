# Brain Baseline Run Note

## Run Type
Quick-start baseline sanity training

## Command Style
- target: brain
- device: cpu
- epochs: 1
- batch: 4
- workers: 0
- amp: off

## Result
Training completed successfully on CPU.

## Output Folder
`D:\MedAI_Workspace\MedAI\runs\detect\MedAI_Brain_Baseline-4`

## Validation Snapshot
- precision: 0.460
- recall: 0.347
- mAP50: 0.315
- mAP50-95: 0.198

### Per-Class Snapshot
- glioma: P 0.194 | R 0.389 | mAP50 0.200 | mAP50-95 0.105
- meningioma: P 0.505 | R 0.380 | mAP50 0.368 | mAP50-95 0.249
- pituitary: P 0.681 | R 0.270 | mAP50 0.376 | mAP50-95 0.241

## Interpretation
This is not a final accuracy result.
It is a baseline sanity pass to confirm that:
- the quick-start training path works
- the dataset resolves correctly
- the baseline path can produce weights and metrics without GPU dependence

## Next Practical Step
- inspect sample predictions from this run
- compare readability and failure patterns against prior outputs
- decide whether a small multi-epoch CPU run or a carefully controlled GPU run is worth the next pass
