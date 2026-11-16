# Methodology — Unified Fabric Defect Detection and Lead Time Prediction

**Final Year Design Project · Department of Computer Science and Engineering · United International University · November 2026**

*Status: Phase 0 (dataset audit) and Phase 1 (honest reproduction) are complete. This document describes the full methodology and what the team does next. Companion document to `docs/report/FYDP_REPORT.md`.*

---

## 1. Where we stand (completed groundwork)

Before any v2 training, we audited the pilot corpus of 2,578 images: every image hashed (MD5), 17 exact duplicates removed, and 12 cross-labeled files quarantined after side-by-side visual verification (`data/quarantine.json`). A **group-aware split manifest is committed as proof** — train 2,081 / test 468, train∩test = 0 (`data/split.json`).

On top of that audited data, we retrained the v1 classifier from `yolo11n.pt` (50 epochs, seed 42) under two evaluation regimes. The honest number for v1-type accuracy is **94.0%**, not the 98% claimed in the course report — and the per-class metrics expose exactly the minority-class failures that motivate Phase 2 (Section 5).

**Governing rule: no model trains until its evaluation data is provably disjoint.**

---

## 2. Methodological approach

A closed-loop pipeline: camera frame → industrial preprocessing → YOLO defect detection → mask-based Defect Density Score (D_s) → Random Forest lead-time prediction → planner dashboard — with every reported number reproduced on disjoint data and against baselines.

```mermaid
flowchart LR
    A["Camera / Image Stream"] --> B["Industrial Preprocessing<br/>denoise · deblur · low-light norm"]
    B --> C["YOLOv11-seg Detector<br/>type + masks"]
    C --> D["Metadata Bridge<br/>mask-based D_s + rolling avg"]
    D --> E["Lead Time Predictor<br/>Random Forest"]
    E --> F["Planner Dashboard<br/>type · D_s · hours · grade"]
    F -. closed-loop feedback .-> A
    C -. few-shot anomaly branch .-> G["Unknown-defect scorer<br/>PatchCore / AnomalyDINO"]
    G --> D
```

---

## 3. Phase plan

| Phase | Weeks | Focus | Exit gate |
|---|---|---|---|
| 0 — Dataset audit | done | hash inventory, dedup, quarantine, group-aware split | manifests committed; overlap 0 |
| 1 — Honest reproduction | **done** | v1 retrained under naive vs honest splits | `docs/repro.json` committed |
| 2 — Detector v2 | 3–10 | YOLOv11-seg, mask-Ds, OBB, class weights | honest mAP beats v1 |
| 3 — Anomaly branch | 8–14 | PatchCore / AnomalyDINO, good-fabric-only | hidden-class AUROC ≫ chance |
| 4 — Planning model | 12–18 | factory logs, RF vs XGB vs MLP, D_s ablation | D_s gain under time-split |
| 5 — Four-point + edge | 16–24 | pixel→inch calibration, Jetson TensorRT | live ≥15 FPS demo |
| 6 — Evidence & write-up | 24–32 | external test sets, ablation tables, thesis | every number re-derivable |

### Phase 2 — Detector v2 with true localization *(next)*
- **Method:** upgrade classification-only YOLO to **YOLOv11-seg** (instance masks); replace box-based D_s with **mask-based D_s** (true defect pixel area / frame area); oriented boxes for the Horizontal↔Hole confusion; class weights for imbalance (defect-free 1,505 vs vertical 101).
- **Baselines:** YOLOv8 vs YOLOv11 vs RT-DETR; Fab-ASLKS / Fab-ME as published reference points.
- **Metrics:** mAP50, mAP50-95, per-class P/R/F1, Mask IoU (bbox-Ds vs mask-Ds ablation).

### Phase 3 — Few-shot anomaly branch for unknown defects
- **Method:** train **only on defect-free fabric** (PatchCore / AnomalyDINO family); score novelty at inference; catches defect types never seen in training.
- **Protocol:** hide one class at a time to simulate unknown defects; image- and pixel-level AUROC.

### Phase 4 — Real planning model, not circular
- **Method:** replace v1's synthetic labels (`Lead = Qty/Speed × 0.1 × (1+2·D_s)`) with **factory logs + time-based split**. Features: machine speed (20–100 m/min), order quantity (100–10,000), rolling-average D_s. Ablations: RF vs XGBoost vs MLP; with-D_s vs without-D_s.
- **Metrics:** MAE, RMSE, R².

### Phase 5 — Four-point grading + edge deployment
- **Method:** calibrate pixels→inches (fixed geometry, scale ruler + grid chart); four-point roll grading from measured fault length; export to **Jetson-class edge with TensorRT**.
- **Exit:** live demo — feed → defect type + D_s + hours + roll grade, on-device.

### Phase 6 — Evidence, ablations, write-up
- **Method:** external **test-only** evaluation on Isl-Knit (3,375 imgs) and FabricSpotDefect (1,014 imgs); freeze all ablation tables; finish thesis and paper.
- **Note:** Phase 6 consumes the outputs of Phases 2–5 — it is the consolidation phase where the project completes.

---

## 4. Evaluation protocol (applies to every phase)

| Rule | Implementation |
|---|---|
| No leakage | group-aware splits; same swatch family never crosses train/test |
| Honest metrics | mAP (detection), Mask IoU (segmentation), AUROC (anomaly), MAE/RMSE/R² (planning) |
| Baselines mandatory | every claim needs a no-D_s / lower-tier comparison |
| Reproducibility | seeded, scripted, manifest-driven; Colab-runnable |
| External validity | two external Bangladeshi datasets, test-only |

---

## 5. Phase 1 results (committed evidence: `docs/repro.json`)

| Arm | Type accuracy | Test n |
|---|---:|---:|
| Claimed in v1 course report | 98% | — |
| A — naive random split | 93.7% | 510 |
| B — honest manifest split | **94.0%** | 468 |

Per-class F1, naive vs honest split:

| Class | Naive F1 | Honest F1 |
|---|---:|---:|
| defect-free | 0.976 | 0.982 |
| stain | 0.929 | 0.938 |
| hole | 0.857 | 0.878 |
| horizontal | 0.880 | **0.792** |
| vertical | 0.850 | **0.700** |
| lines | 0.825 | **0.571** |

**Interpretation.** (1) The defensible headline is **94.0% honest type accuracy** — the 98% claim is corrected by ~4 points. (2) Aggregate accuracy barely moves between arms, but minority classes degrade sharply under the honest split (lines F1 0.83→0.57, vertical 0.85→0.70, horizontal 0.88→0.79): accuracy was being carried by the dominant defect-free class. This is the evidence-based justification for Phase 2's mAP + mask-Ds work.

---

## 6. Tools and technologies

Python · Ultralytics YOLO (v8/v11-seg) · OpenCV (thresholding, contours, morphology, calibration) · scikit-learn / XGBoost · PyTorch + anomalib (PatchCore, AnomalyDINO) · TensorRT on Jetson-class edge · Google Colab T4 / department GPU lab · Git/GitHub (Section 7).

---

## 7. Version control and reproducibility (Git workflow)

- **Repository:** `github.com/labib-ux/FYDP` (single `main` branch; all five members commit; work happens only in this repo).
- **Commit discipline:** code, scripts, and **manifests** (`split.json`, `quarantine.json`, `datasheet.json`, `repro.json`) are committed as audit proof — the evidence trail is versioned, not claimed.
- **Kept out of git** (`.gitignore`): raw dataset (2.0 GB), model weights (`*.pt`), training runs, scratch work. Weights and datasets live on Drive/external storage; manifests describe them.
- **Determinism:** every split script is seeded (seed 42) and re-runnable — re-running `scripts/resplit_by_roll.py` reproduces `images=2549 … train=2081 test=468` exactly.
- **Handoff protocol:** `docs/HANDOFF.md` lets any member (or AI agent) reconstruct project state in one read; verification commands included.
- **Tag plan:** `v0.1-audit` (Phase 0), `v0.2-repro` (Phase 1), then per-phase tags through `v1.0-thesis` — each tag pins a defensible snapshot for the supervisor.
- **Review:** teammate commits are code-reviewed in-session; nothing is committed on top of an unreviewed manifest change.

---

## 8. Risk register

| Risk | Mitigation |
|---|---|
| Class imbalance (101–1,505 range) | class weights; per-class metrics mandatory |
| `lines` batch label noise (152 files pending review) | row-review → quarantine ledger, exclusion not deletion |
| Synthetic planning labels (circularity) | Phase 4 replaces with factory logs + time-split |
| Free Colab quota limits | department GPU lab; 3,000 BDT budget line for paid hours |
| Minority classes too thin for seg masks | augment; report per-class CIs; few-shot branch covers tails |
| Edge device availability | TensorRT export validated on-colab first; demo degrades to laptop GPU |

---

## 9. Immediate next actions

1. ~~Colab reproduction~~ — **done**; results in `docs/repro.json` (Section 5).
2. Row-review the 152-file `lines/line_2018-10-10` batch (likely second quarantine).
3. **Start Phase 2:** YOLOv11-seg on the audited split, targeting the exposed horizontal/vertical/lines confusions.
