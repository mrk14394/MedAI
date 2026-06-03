# Wrist Baseline Run Note

## Run Type
Quick-start baseline sanity training

## Command Style
- target: wrist
- device: cpu
- epochs: 1
- batch: 4
- workers: 0
- amp: off

## Result
Training completed successfully on CPU.

## Output Folder
`D:\MedAI_Workspace\MedAI\runs\detect\MedAI_Wrist_Baseline`

## Validation Snapshot
- precision: 0.522
- recall: 0.479
- mAP50: 0.456
- mAP50-95: 0.184

## Interpretation
This is not a final accuracy result.
It is a baseline sanity pass to confirm that:
- the quick-start wrist training path works
- the dataset resolves correctly
- the baseline path can produce weights and metrics without GPU dependence

## Next Practical Step
- inspect wrist prediction outputs for clutter and duplicate boxes
- compare confidence readability against previous wrist workflows
- decide whether a multi-epoch CPU run or a cautious GPU pass is worth trying next
