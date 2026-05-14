# Run Checklist

## 1. Install dependencies

```bash
pip install -r requirements.txt
```

## 2. Run smoke test

```bash
python smoke_test.py
```

You want to see:
- imports pass
- required files found
- JSON configs load correctly

## 3. Prepare input folders

### Wrist
- Put X-ray images in `./wrist_images`

### Brain
- Put MRI images in `./images`

## 4. Check configs

### Wrist pipeline config
- [pipeline_config.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/pipeline_config.json)

### Brain pipeline config
- [brain_tumor_config.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/brain_tumor_config.json)

### MedAI feature flags
- [configs/medai_features.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/configs/medai_features.json)

## 5. Run the wrist pipeline

```bash
python wrist_fracture_pipeline.py
```

## 6. Run the brain pipeline

```bash
python brain_tumor_pipeline.py
```

## 7. Expected outputs

### Wrist
- annotated images in `./wrist_results`
- heatmaps in `./wrist_results/heatmaps`
- report `.xlsx`
- optional metrics `.json`

### Brain
- annotated images in `./brain_results`
- heatmaps in `./brain_results/heatmaps`
- report `.xlsx`
- optional metrics `.json`

## 8. If something fails

Check in this order:
1. `python smoke_test.py`
2. API key / model id / workflow id
3. input directory exists
4. dependencies installed
5. config JSON syntax

## 9. Fast rollback

If you want near-legacy behavior:

Edit [configs/medai_features.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/configs/medai_features.json) and set:

```json
"hard_nms": false,
"soft_nms": false,
"weighted_box_fusion": false,
"calibration": false
```

