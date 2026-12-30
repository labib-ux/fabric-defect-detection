# Smoke-train notebook v2 — Ds + latency

Notebook: `fydp2_smoke_train_v2_ds_latency.ipynb` (original pilot notebook untouched).
Use this for the batch-2 scale run (~294 images) and later full-set run.
Same flow as pilot: validation gate → stratified 80/20 split (seed 20261220) →
yolo11n-seg vs yolo26n-seg, identical settings (50 epochs, imgsz 640, batch 16,
patience 15, deterministic seed). Training and validation cells are unchanged.

## What v2 adds

**Cell 7 — Ds measurement (the thesis number)**
- Ds = defect area / image area, measured on **every** val image against ground truth.
- GT mask-Ds: union of GT label polygons rasterized at native image size
  (longest side capped 1600 px); overlapping masks counted once.
- Pred mask-Ds: union of predicted mask polygons (`r.masks.xyn`), same raster method.
  All predicted classes count toward Ds; per-class breakdown groups by the
  filename-prefix (ground-truth) class.
- **Bbox-Ds** measured identically with bounding rectangles (GT from polygon
  min/max, pred from `r.boxes.xyxyn`) — mask-Ds MAE vs bbox-Ds MAE is the
  methodology gate comparison.
- Confidence threshold **0.25** primary; sensitivity at **0.50** from the same
  predictions (no second inference pass).
- Metrics per model: MAE, RMSE, bias (mean signed error), overall + per class,
  for mask-Ds, mask-Ds@0.5, bbox-Ds.
- Saves `ds_results.json` + `ds_per_image_<model>.csv`
  (filename, class, gt_ds, pred_ds, pred_ds_conf50, gt_ds_bbox, pred_ds_bbox,
  n_pred_masks, abs_error) into `/content/runs`, so they land in the results zip.

**Cell 8 — Latency**
- 5 warmup runs, then timed batch-1 `predict()` over all val images
  (2 passes if val < 30 images), imgsz 640, conf 0.25, CUDA synchronized.
- Mean / median / p95 ms per image + FPS per model, device name recorded.
- Includes Ultralytics pre/post-processing (image in → masks out), not pure
  model forward. Colab GPU number only — not Jetson/edge latency.
- Saves `latency.json` into `/content/runs`.

**Cell 9 — Summary table**: mAP + mask-Ds MAE + bbox-Ds MAE + bias + latency + FPS
side by side. Screenshot this.

**Cell 10 — Package**: verifies `comparison.json`, `ds_results.json`,
`latency.json`, both `ds_per_image_*.csv` exist **before** zipping; warns by name
if any are missing.

## Tested locally (2026-12-30, no torch/GPU)
- Ds math extracted from cell 7 and unit-tested on synthetic cases: shoelace
  square/triangle, raster union (square, triangle, identical overlap,
  partial overlap = 0.375, thin 1% line strip, non-square image, capped
  raster), empty pred/GT, rect union, MAE/RMSE/bias — **all pass**.
- Notebook JSON validated with nbformat; every code cell syntax-checked.
- Training + validation cells byte-identical to the pilot notebook.
- **Not proven locally:** actual training, `r.masks.xyn` shapes from the real
  models, Colab file upload/download. Only the Colab run proves those.

## Zahin checklist for the run
1. Colab runtime = T4 GPU. Run cells top to bottom, upload the **train-ready**
   export zip when asked.
2. Validation cell must print **PASS**. FAIL = stop, screenshot, send to Nafiz.
   Do not edit the notebook or labels.
3. Do not change epochs/imgsz/batch/seed/conf thresholds — identical settings
   is the whole point of the comparison.
4. Cell 9 summary table must print with Ds MAE and latency filled for both models.
5. Cell 10 must print "all required result files present" — if it warns about
   missing files, re-run cells 6–8, screenshot the warning, tell Nafiz.
6. Download `fydp2_results.zip`, send the whole zip to Nafiz (not just a
   screenshot). Inside must be: `comparison.json`, `ds_results.json`,
   `latency.json`, `ds_per_image_yolo11n-seg.csv`, `ds_per_image_yolo26n-seg.csv`.
