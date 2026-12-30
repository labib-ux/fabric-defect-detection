# FYDP-2 Progress Log

Last updated: 2026-12-28. This file records what the team has actually done,
with verified numbers only. Pilot results are labelled as pilot results — they
are not final Detector v2 performance.

## 1. Lines label audit — complete (2026-12-19)

The suspect `lines` batch was audited before any annotation, because training
on mislabelled lines would poison the detector and the mask-based defect
density score (Ds).

- Suspect batch reviewed: **150 images**
- Human-checked outcome: **keep 110 / quarantine 33 / unsure 7**
  (unsure images stay out of training until resolved)
- Validation of the AI pre-sort: blind test v2 passed **12/12**
  clean-vs-lines after a first blind test failed and the labelling rule was
  corrected (a continuous straight line across the fabric is a line defect,
  even if it looks like a fold crease)
- Manifest v2: split total **2,513** images = **2,045 train / 468 test**
- Lines in split: **107** = 105 train / **2 test**
- Open question for the supervisor: with only 2 lines images in the test
  split, lines performance cannot be measured meaningfully — a stratified
  re-split or cross-validation decision is needed
- Evidence: `docs/lines-audit-2026-12/` (branch `fydp2-lines-audit`)

## 2. Pilot segmentation annotation — complete (2026-12-20 to 2026-12-26)

First segmentation masks for Detector v2, to prove the annotation pipeline
before scaling.

- **100 train images, 20 per class** (Vertical, hole, horizontal, lines,
  stain), selected from the train split only — no test images annotated
- Private Roboflow project `fabric-defect-seg`, data-sharing opt-out OFF
- Auto-label (Gemini + SAM) drafts, then team review by class block:
  Zahin (Vertical), Riya (hole), Niloy (horizontal), Amin (lines),
  Murad (stain). Team rule: mark/edit and Save only, never Approve
- Ground-truth rule: **filename prefix is the true class**; auto-label class
  names are drafts. 51/100 images initially carried wrong-class masks
  (e.g. cross-shaped lines split into horizontal + Vertical, stain specks
  on Vertical fabric)
- Final fix + visual audit of all 100: masks 135 → **120**, wrong-class
  images 15 → **0**
- **94 approved**: Vertical 20, hole 19, horizontal 18, lines 20, stain 17
- **6 exceptions held for redraw** (zero-mask, unapproved, excluded from
  export): `hole__13`, `horizontal__21`, `horizontal__24`, `stain__267`,
  `stain__320`, `stain__92`. Unsure stays out — no guessed masks

## 3. Export — done (2026-12-27)

- Roboflow version 1: **94 images, 100% train, no augmentation**
  (the training notebook does the train/val split, so augmented copies
  cannot leak into validation)
- Format: YOLO segmentation (`yolov11` export)
- Known mismatch, documented not hidden: 4 tiny masks exported as 5-value
  bbox rows instead of polygons (one each in `hole__15`, `hole__40`, a
  lines image, `stain__301`). Raw labels in git preserve them as exported;
  the training copy converts only those 4 to rectangle polygons
- Labels committed to git: `data/pilot94/` (94 label files + `data.yaml`
  + README, 120 label rows, no images), commit `f2dcbecd` on branch
  `fydp2-pilot-labels`. Annotations never live only in Roboflow

## 4. Pilot smoke-train — done (2026-12-28)

Run by Zahin in Colab from the prepared notebook. Purpose: prove the
annotation → export → train → compare pipeline, and get a first
YOLO11 vs YOLO26 signal on identical settings.

Setup: 94 pilot images split **75 train / 19 val**; both models identical
settings (50 epochs, imgsz 640, batch 16, seed 20261220, deterministic,
pretrained).

| Model | Mask mAP50 | Mask mAP50-95 | Box mAP50 | Box mAP50-95 |
|---|---|---|---|---|
| yolo11n-seg | 0.5839 | 0.3107 | 0.5002 | 0.2970 |
| yolo26n-seg | **0.7103** | **0.4152** | **0.7441** | **0.4058** |

Per-class mask AP50 (yolo11n-seg → yolo26n-seg):

| Class | yolo11n-seg | yolo26n-seg |
|---|---|---|
| Vertical | 0.829 | 0.934 |
| hole | 0.752 | 0.752 |
| horizontal | 0.595 | 0.811 |
| lines | 0.396 | 0.530 |
| stain | 0.347 | 0.525 |

Reading: YOLO26's gain is broad-based, not one lucky class; hole is
identical. Weakest classes for both models are stain, then lines — thin
line masks are unforgiving at IoU 0.5, which is why the label audit mattered.

**Limits, stated plainly:** pilot data only, 19 validation images, one
split, one seed. The +0.126 mask mAP50 gap favours YOLO26 but does **not**
settle the final model switch. Ds (mask area-fraction) error and inference
latency were not measured in this run and must be added before the next
train — Ds is the number the lead-time model consumes.

## 5. Next steps

1. **Batch 2 annotation: 200 images, 40 per class.** Defect train pool is
   840 images; 740 remain unannotated plus the 6 redraw exceptions. Same
   person–class blocks, same quality gates, human final check before
   approval. Plan dated 2026-12-28.
2. Redraw the 6 pilot exceptions (only if the defect boundary can be
   placed accurately; otherwise they stay out).
3. Fix the training notebook to save per-class metrics, Ds area-fraction
   error, and inference latency.
4. Saturday supervisor progress: pilot results, batch 2 count, and the
   lines 2-test-images re-split/CV question.
5. Re-run yolo11n-seg vs yolo26n-seg on the larger annotated set, same
   split, with Ds + latency, before deciding the Detector v2 model.

## 6. Batch 2 annotation — in progress (2026-12-29/30)

- **Selection PASS (2026-12-29):** 200 train images, 40 per class
  (Vertical/hole/horizontal/lines/stain), seed 20261229, train-split only,
  zero overlap with pilot sources and zero test-split images. Originals and
  manifests untouched. Plan: `docs/batch2-annotation-plan-2026-12-28.md`.
- **Upload + auto-label (2026-12-29):** batch `batch2-200` uploaded to
  Roboflow `fabric-defect-seg` (200/200, 0 duplicates/errors) and
  auto-labeled with Gemini+SAM3 masks: 200/200 annotated, 294 masks,
  63/200 images carrying a wrong-class mask (filename prefix remains the
  true class), 2 zero-mask stain images (`stain__41`, `stain__273`).
  Nothing approved; per-image baseline snapshot saved for diffing.
- **Team review:** by class-prefix block (Zahin Vertical, Riya hole,
  Niloy horizontal, Amin lines, Murad stain), mark/save only, never
  approve; deadline Dec 31 22:00. Human final-check gate is back on:
  Nafiz final check Jan 1, supervisor progress Jan 2.
- **Amin (lines) early check:** renamed 23/40 images, wrong-class 23 → 0.
  Visual overlay audit of all 40: **29 correct / 11 fix-needed /
  0 unsure** — failures are mask geometry (whole-fabric masks, partial
  coverage, missing cross arm), which class counts alone hid. Fix list
  prepared for Amin; fixes pending.
- **Notebook v2 ready:** `notebooks/fydp2_smoke_train_v2_ds_latency.ipynb`
  adds Ds area-fraction error (mask-Ds vs bbox-Ds, MAE/RMSE/bias per class)
  and inference latency (mean/median/p95 ms, FPS) to the identical-settings
  yolo11n-seg vs yolo26n-seg comparison, with packaging checks so result
  files cannot go missing silently. Ds math unit-tested on synthetic cases;
  training itself runs on Colab.

- 2026-12-30: report draft updated with pilot annotation + smoke-train results and pushed as docs/report-draft.md.
