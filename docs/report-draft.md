# FYDP-2 Report Draft — Lines Label Audit and Detector v2 Pilot

> Draft prepared 2026-12-20 from the audit record; updated 2026-12-30 with pilot annotation, smoke-train results, and batch 2 status. Edit freely.
> Numbers below are verified from the audit record, Roboflow reads, and the smoke-train results files. Anything marked **[FILL]** is genuinely still open.
> Evidence: GitHub `labib-ux/fabric-defect-detection` — branch `fydp2-lines-audit` commits `5e40dea` (evidence) and `6b6eb7a` (manifest v2); branch `fydp2-pilot-labels` commits `f2dcbecd` (pilot labels), `e14aa70d` and `7549067` (progress log, notebook v2, batch 2 plan).

---

## 1. Why the audit was necessary

Detector v2 moves the project from image classification to instance segmentation, because the Defect Density Score, \(D_s\), needs the *area* of a defect, not only its presence. Training a segmentation model on incorrectly labelled images would teach it to draw masks around defects that are not there, and every later result — mask mAP, \(D_s\) error, and the lead-time estimate built on \(D_s\) — would inherit that error.

The `lines` class was the weakest class in the honest-split baseline (F1 = 0.571, against 94.0% overall honest accuracy), and most of its images came from one suspect batch: files matching `lines/line_2018-10-10*`. Before any mask annotation began, this batch had to be verified image by image. The rule adopted for the audit was strict: **nothing unreviewed enters training, and unsure images stay out until resolved.**

## 2. Audit scope

| Item | Count |
|---|---:|
| Original dataset images | 2,578 |
| Original honest split | 2,549 (2,081 train / 468 test) |
| `lines` images in original split | 143 |
| Suspect batch files on disk (`line_2018-10-10*`) | 150 |
| Suspect files that were in the original split | 137 |

An early project document described the suspect batch as 152 files. Reconciling the restored dataset against the committed split and quarantine manifests showed the correct count is 150; the document figure was a miscount by two. The audit therefore covered all 150 suspect files on disk.

## 3. Method: validated AI pre-sort, human decision

Reviewing 150 images entirely by hand is feasible but slow, and a single tired reviewer is itself a source of error. An AI vision model was therefore used only as a *pre-sorter*, and only after it proved itself on a blind test. Final keep/quarantine decisions remained human.

### 3.1 Blind test v1 — failed

A blind test of 22 shuffled images (6 defect-free, 6 known lines, 4 other defects, 4 quarantined known-clean, 2 hidden duplicates) was classified in a fresh session with no access to the answer key. The model scored **8/12** on the clean-vs-lines core: all clean images were correct, but only 2 of 6 real lines were caught. Diagnosis of the four misses showed the model could *see* the lines but dismissed them as fold creases or glare, following an overly cautious instruction in the test prompt. The 150-image review was not run.

### 3.2 Corrected rule and blind test v2 — passed

The classification rule was corrected to match the physical defect: **a continuous straight light or dark line running across the fabric is a line defect, even if it resembles a fold crease or glare.** Only weave pattern, lighting gradient, flash hotspot with no line, and background stripes continuing outside the fabric swatch are non-defects.

A new 20-image blind test was built, including human-labelled suspect-batch images, with a stricter pass bar: 12/12 on the clean-vs-lines core (or 11/12 only if the sole miss was "unsure"), zero wrong verdicts at confidence ≥ 0.80, and consistent answers on hidden duplicates. The model passed with **12/12**, no confident errors, and consistent duplicates. It was noticeably weaker on stain and hole images outside the core, so it was validated **for the lines review only**, not for other classes.

### 3.3 Pre-sort of the 150 suspect images

The validated model reviewed all 150 suspect files and produced a verdict, confidence, and written reason for each:

| Pre-sort verdict | Count |
|---|---:|
| Keep | 118 |
| Quarantine | 26 |
| Unsure | 6 |

An independent validator script checked the output file before any human review: exactly 150 unique suspect files, valid verdict values, and correct review flags. It produced a 116-row human-check checklist: every quarantine/unsure image, every low-confidence keep (54), and a random spot-check of 30 confident keeps. The agreed audit trigger was that **one error in the spot-check would expand human review to 100% of the batch**.

### 3.4 Human check

116 images were checked by a human reviewer using original and CLAHE-enhanced contact sheets:

| Group checked | Result |
|---|---|
| 32 quarantine/unsure | 30 quarantine, 2 unsure, 0 reversed to keep |
| 54 low-confidence keeps | 46 keep, 3 quarantine, 5 unsure |
| 30 spot-check confident keeps | 30/30 confirmed real lines |

The spot-check passed with no errors, so full expansion was not triggered. The human check caught 8 bad keeps that the pre-sort had passed, which is exactly why the pre-sort was never allowed to decide alone.

## 4. Result: manifest v2

| Final outcome for 150 suspect files | Count |
|---|---:|
| Keep | 110 |
| Quarantine | 33 |
| Unsure (excluded) | 7 |

After sign-off, manifest v2 was applied and pushed (commit `6b6eb7a`):

| Split | Before | After |
|---|---:|---:|
| Train | 2,081 | 2,045 |
| Test | 468 | 468 (unchanged) |
| Total | 2,549 | 2,513 |
| `lines` in split | 143 | 107 (105 train / 2 test) |

All 36 removals came from the training set. The test set was deliberately left untouched so that evaluation remains comparable and honest. Duplicate `(1)` filename pairs found during the audit were verified byte-identical, were never in the split, and caused no train/test leakage. All evidence — blind-test predictions and keys, human labels, review CSV, filled checklist, and validator — is committed under `docs/lines-audit-2026-12/` so any supervisor question can be answered from the record.

## 5. Known limitation: lines evaluation

Cleaning the training data exposed an evaluation problem: only **2 lines images remain in the test set**, which cannot meaningfully measure lines performance. This is reported openly rather than hidden. Options to decide with the supervisor are a stratified re-split (with the change documented and the old split preserved) or cross-validation for per-class estimates. **[FILL: supervisor re-split/CV decision]**

A second limitation is that the human check was performed by one reviewer. The blind-test gate, enhanced views, spot-check trigger, and committed evidence reduce this risk, but a second reviewer on the 7 unsure images would strengthen it. The unsure images remain excluded either way.

## 6. Detector v2 pilot annotation

With labels cleaned, mask annotation began as a 100-image pilot before scaling, so the full annotation → export → train → compare pipeline could be proven cheaply:

- 100 training images selected from manifest v2 train entries only, 20 per defect class (stain, hole, lines, horizontal, Vertical), fixed seed, test images excluded. Filenames were class-prefixed, making the **filename prefix the true class** during review.
- Private Roboflow instance-segmentation project `fabric-defect-seg`, data-use opt-out disabled before upload.
- Auto-label (Gemini + SAM) masks were drafts only. Each of the 5 team members reviewed one class block of 20 images, mark/save only, never approve: correct the class to the filename prefix (auto-label sometimes splits cross-shaped lines into horizontal + Vertical), delete false masks such as specks and background marks, add missed defects, keep polygons tight because \(D_s\) depends on area accuracy. Unsure images were screenshotted and skipped, never guessed.
- The drafts confirmed why unreviewed auto-labels cannot enter training: at first check, 51 of 100 images carried wrong-class masks and stain alone had 204 mostly speck masks.
- After team review, a final fix and visual audit of all 100 images (mask overlays rendered and inspected per image) reduced masks 135 → 120 and wrong-class images 15 → 0.

### 6.1 Pilot outcome: 94 approved, 6 held for redraw

| Class | Approved images |
|---|---:|
| Vertical | 20 |
| hole | 19 |
| horizontal | 18 |
| lines | 20 |
| stain | 17 |
| **Total** | **94 images, 120 masks, 0 wrong-class** |

Six images were held unapproved for redraw because the defect could not be placed accurately: `hole__13`, `horizontal__21`, `horizontal__24`, `stain__267`, `stain__320`, `stain__92`. They were excluded rather than guessed, the same unsure-stays-out rule as the lines audit.

The 94 approved images were accepted into the dataset as train and exported as Roboflow version 1: 100% train, no augmentation, YOLO segmentation format. The training notebook performs the stratified split, so augmented copies cannot leak into validation. Export validation found 4 tiny masks exported as 5-value bounding-box rows instead of polygons (one each in `hole__15`, `hole__40`, a lines image, and `stain__301`); the raw labels are preserved unchanged in git under `data/pilot94/` (commit `f2dcbecd`, 94 label files, 120 rows, no images), and only the train-ready copy converts those 4 rows to rectangle polygons from the same coordinates. Annotations therefore never live only in Roboflow.

## 7. Pilot smoke-train: YOLO11-seg vs YOLO26-seg

The pilot export was split stratified **75 train / 19 validation** and both models were trained in Colab with identical settings: 50 epochs, image size 640, batch 16, seed 20261220, deterministic, pretrained. Identical data was verified from the run folders (same split files byte-identical), so the comparison is a controlled ablation, not two unrelated runs.

| Model | Mask mAP50 | Mask mAP50-95 | Box mAP50 | Box mAP50-95 |
|---|---:|---:|---:|---:|
| yolo11n-seg | 0.5839 | 0.3107 | 0.5002 | 0.2970 |
| yolo26n-seg | **0.7103** | **0.4152** | **0.7441** | **0.4058** |
| Gap | **+0.126** | **+0.105** | +0.244 | +0.109 |

Per-class mask AP50:

| Class | yolo11n-seg | yolo26n-seg | Gap |
|---|---:|---:|---:|
| Vertical | 0.829 | 0.934 | +0.105 |
| hole | 0.752 | 0.752 | 0.000 |
| horizontal | 0.595 | 0.811 | +0.216 |
| lines | 0.396 | 0.530 | +0.134 |
| stain | 0.347 | 0.525 | +0.178 |

The YOLO26 gain is broad-based — horizontal, stain, lines, and Vertical all improve, hole is identical — rather than one lucky class. The weakest class for both models is stain, then lines; lines improved but remains hard, because thin masks are unforgiving at IoU 0.5. This is consistent with the audit finding that lines was the weakest baseline class.

**Interpretation, with limits.** The pilot favours YOLO26, and the +0.126 mask mAP50 gap is above the ~0.05 noise band set before the run. It does **not** settle the model switch: 19 validation images, a single split, and a single seed mean per-class AP moves substantially on one image. \(D_s\) area-fraction error and inference latency were not measured in the pilot run; notebook v2 now measures both (mask-\(D_s\) vs bbox-\(D_s\) MAE/RMSE/bias per class, and timed batch-1 latency), so the next comparison produces the thesis numbers, not only mAP. The pilot proves the pipeline; it is not a final Detector v2 performance claim. **[FILL: full-set YOLO11 vs YOLO26 results with \(D_s\) error and latency]**

## 8. Scaling annotation: batch 2 in progress

The defect training pool is 840 images (Vertical 76, hole 233, horizontal 108, lines 105, stain 318); after the pilot, 740 remain unannotated plus the 6 redraw exceptions. Batch 2 selected 200 more train images, 40 per class, train-only with zero pilot/test overlap (selection verified before upload), and they were uploaded and auto-labelled 200/200. Auto-label again produced draft errors — 294 masks, 63 of 200 images carrying a wrong-class mask, 2 zero-mask stain images — so the same quality gate applies: team review by class-prefix block to 31 December, human final check on 1 January, supervisor progress on 2 January. Nothing is approved by the auto-label step.

The gate is already earning its keep: one reviewer's lines block showed 0 wrong-class images by class count, but a visual overlay audit found 29 correct / 11 fix-needed / 0 unsure — whole-fabric masks and partial line coverage that class counts cannot see. Fix lists go back to the reviewer; approval stays with the human final check. Remaining batches then finish the pool, Detector v2 trains on the full annotated set, and \(D_s\) feeds the lead-time model with an ablation showing whether it helps.

---

## Appendix A — 60-second viva explanation

"We found the lines class was the weakest in our baseline and most of it came from one suspect batch. Before annotating masks, I audited all 150 suspect images. I blind-tested an AI pre-sorter first — it failed 8 out of 12 because it called real lines creases, so we fixed the rule and it passed 12 out of 12. Then it pre-sorted the batch, and I human-checked 116 images including a random spot-check of its confident keeps. Final result: 110 real lines kept, 33 quarantined, 7 unsure excluded. Thirty-six mislabelled images came out of training, the test set stayed untouched, and everything is committed to GitHub as evidence. One honest limitation: only 2 lines images are left in test, so we need a re-split or cross-validation decision for measuring that class. Then we piloted mask annotation on 100 images — 94 approved with 120 masks, 6 held for redraw — and smoke-trained YOLO11-seg against YOLO26-seg on identical settings: mask mAP50 0.584 against 0.710, favouring YOLO26 but not settling it on 19 validation images. Batch 2, 200 more images, is in team review now."

## Appendix B — Likely supervisor questions

1. **Why trust an AI to review labels?** It was never trusted alone: blind-test gate first (failed once, fixed, passed 12/12), human check of 116, spot-check trigger for 100% review, and it still had 8 bad keeps caught by the human check.
2. **Why not review all 150 by hand?** 116 of 150 were human-checked, including every uncertain case; the remaining 34 were confident keeps covered by a 30-image random spot-check that passed 30/30, with a pre-agreed expansion rule if it had failed.
3. **Why is the test set unchanged?** Changing test data after seeing results would inflate evaluation. Removals came from train only; the lines test shortage is flagged for a documented re-split/CV decision instead.
4. **What happened to the 7 unsure images?** Excluded from training and recorded in quarantine. Unsure never gets guessed into the dataset.
5. **Does the pilot prove Detector v2 works?** No — 94 approved images prove the annotation → export → train → compare pipeline and give a first YOLO11-seg vs YOLO26-seg comparison. Final performance needs the full annotated pool, plus \(D_s\) error and latency, which notebook v2 now measures.
6. **Why compare YOLO11 and YOLO26 instead of just picking the newer one?** Same masks, same split, same settings turns the choice into a measured ablation for the report instead of an opinion.
7. **Why 94 approved, not 100?** Six images had defects that could not be placed accurately — diffuse stains, a mask covering background, no visible defect under the draft mask. Unsure stays out rather than poisoning training; they are held for redraw in batch 2.
8. **YOLO26 won the pilot — is it the final model?** Not decided. The gap (+0.126 mask mAP50) is broad-based across classes and above our noise band, but it is 19 validation images, one split, one seed. The full annotated set rerun with \(D_s\) error and latency decides.
9. **How do you know batch 2 labels are clean?** Same gate as the pilot: filename prefix is the true class, team review by class block, visual overlay audit, human final check before approval. The first audit already caught 11 geometry failures that class counts hid.
