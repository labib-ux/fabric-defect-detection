# FYDP-2 Batch 2 Annotation Plan — 2026-12-28

Pilot is done: 94 approved masks exported, labels in git (`fydp2-pilot-labels`, `f2dcbecd`), smoke-train yolo26n-seg mask mAP50 0.7103 vs yolo11n-seg 0.5839 (75 train / 19 val). Batch 2 scales annotation toward Detector v2. Plan only — nothing uploaded yet.

## Verified pool counts (GitHub `data/split.json`, manifest v2)

| Class | Train | Test | Pilot selected | Remaining unselected train |
|---|---:|---:|---:|---:|
| Vertical | 76 | 21 | 20 | **56** |
| hole | 233 | 37 | 20 | **213** |
| horizontal | 108 | 28 | 20 | **88** |
| lines | 105 | 2 | 20 | **85** |
| stain | 318 | 80 | 20 | **298** |
| **Defect total** | **840** | 168 | 100 | **740** |
| defect free (not annotated) | 1,205 | 300 | — | — |

The "~840 defect train pool" is exact: **840**. After the 94 approved pilot images, 746 defect train images still need masks: 740 unselected + 6 pilot exceptions held for redraw (hole__13, horizontal__21, horizontal__24, stain__267, stain__320, stain__92).

## Recommended batch 2 size: 200 images, 40 per class

Reasoning:

- **Team pace:** pilot was 20/person and took Dec 20–24 with CT-exam delays; real editing landed Dec 23–24. 40/person is double, but the rules and failure modes are now known, fix lists exist as a system, and there is no learning curve this time. 40/person over 3 review days (~13/day) is realistic; 60+/person risks another slip.
- **Class balance:** Vertical has only 56 left and lines 85 — they cap equal batches. 40/class keeps training balanced, which matters more than raw count: stain/hole already dominate the pool (298/213 left) and annotating them first would worsen imbalance.
- **Roboflow credits (assumption, verify before upload):** auto-label was ~1 credit per 100 images on the free tier (10 credits/month) when checked Dec 19. Batch 2 at 200 images ≈ 2 credits. Pilot used ~1. Check the workspace credit balance before uploading; January reset should cover batch 3.
- **Supervisor cadence:** Saturday Jan 2 progress — batch 2 review finishing Dec 31 / final check Jan 1 gives sir a real number ("294 masks annotated, training next") instead of a promise.

## Assignment: keep the same person–class blocks

Continuity beats rotation: each person already learned their class's failure modes. Weakest pilot classes were stain (AP50 0.525) and lines (0.530), so those two blocks get a mid-batch spot check (below) instead of a new owner re-learning from zero.

Filename-sorted ranges (class-prefixed names sort Vertical → hole → horizontal → lines → stain):

| Person | Class | Batch 2 range | Count | Plus redraw |
|---|---|---|---:|---|
| Zahin | Vertical | 1–40 | 40 | — |
| Riya | hole | 41–80 | 40 | hole__13 |
| Niloy | horizontal | 81–120 | 40 | horizontal__21, horizontal__24 |
| Amin | lines | 121–160 | 40 | — |
| Murad | stain | 161–200 | 40 | stain__267, stain__320, stain__92 |

Class-specific warnings from pilot, in each person's message:
- **Amin (lines):** never rename-all. A mask renamed to `lines` that sits on background is a wrong mask with the right name. Rename only if it sits exactly on the line; delete otherwise. Cross-shaped lines = one `lines` mask, not horizontal+Vertical.
- **Murad (stain):** delete specks and edge partials; diffuse stains with no clear boundary = screenshot Nafiz, don't guess a blob.
- **Everyone:** 51/100 pilot images started with wrong-class masks. Filename prefix is the only true class; auto-label names are drafts.

## Timeline

| When | What |
|---|---|
| Mon Dec 28 | Nafiz approves this plan; sends team messages with deadline filled in |
| Tue Dec 29 | DeepSeek selects batch 2 on Mac (prompt ready); Nafiz uploads to Roboflow, runs auto-label, assigns ranges |
| Tue–Thu Dec 29–31 | Team review, 40 each, done tag + Save, never Approve. Mid-check Wed Dec 30 evening: Lux diffs Roboflow vs baseline, fix lists for lines/stain first |
| Fri Jan 1 | Nafiz final check (gate is back on — Dec 24 override was pilot-only); Lux prepares fix list, Nafiz approves |
| Sat Jan 2 | Supervisor: pilot results + batch 2 count + lines 2-test-image question |
| Jan 3–4 | Export 294 (94 + 200, minus any new exceptions), interim train, commit labels to git |

## Path to finishing the pool

Recommended target: **annotate all of Vertical/horizontal/lines, cap hole and stain at ~160 annotated each** (609 total). Balance beats volume; the leftover hole (73) and stain (138) stay as reserve. This is Nafiz/supervisor's call — flag it Saturday, don't silently drop data.

- Batch 2 (this plan): 40/class = 200 → 294 annotated (+6 redraw = 300)
- Batch 3: Vertical 16 (finishes class) + lines 45 (finishes) + horizontal 48 (finishes) + hole 40 + stain 40 = 189
- Batch 4: hole 60 + stain 60 = 120, split across all five (24 each, mixed hole/stain)
- Total: ~609 annotated. Full-840 route instead = one extra batch of ~211 hole/stain.

## Quality gates (unchanged from pilot)

1. Filename prefix = true class. Mask on real defect + wrong name → rename. Mask on background/texture/shadow/paper → delete.
2. Normally 1 mask/image, 2–3 same-class max for separate defects. More than 3 → screenshot Nafiz, don't guess.
3. Unsure → screenshot with filename, skip. Unsure stays out of training.
4. Team: mark/edit + `done` tag + Save. Never Approve, never Add to Dataset.
5. Nafiz final-checks everything before approval. Nothing unreviewed enters training.
6. Export version = 100% train, no augmentation; notebook does the split. Labels committed to git after every export.

## Redraw 6

Assigned to original owners above, inside the existing Roboflow job. Redraw only if the defect boundary can be placed accurately; if still unsure, it stays unapproved and out — reaching a round number is not a reason to guess a mask.

## Notebook fix before next train

Pilot results zip had no $D_s$ area-fraction output and no latency. Before the 294-image train, update the notebook to save: per-class mask metrics, $D_s$ error (predicted vs ground-truth mask area fraction on val), and inference latency per model. $D_s$ is the thesis number; mAP alone doesn't prove the lead-time pipeline.

## Nafiz's Roboflow checklist (when ready, not done yet)

1. Check workspace credits (auto-label 200 ≈ 2 credits assumed).
2. DeepSeek selection done → folder `~/FYDP/annotation_batch2/images/` with 200 class-prefixed images + manifest.
3. Roboflow project `fabric-defect-seg` (private, opt-out already OFF) → Upload batch `batch2-200`.
4. Auto-label: Gemini + SAM, Masks mode, same class descriptions as pilot:
   - stain: discolored patch or spot on fabric surface, different shade from surrounding cloth
   - hole: tear, rip, or opening in the fabric
   - lines: thin straight light or dark line running across the fabric
   - horizontal: horizontal defect band or stripe across the fabric
   - Vertical: vertical defect band or stripe down the fabric
5. Preview a few per class before labelling all 200; watch cross-lines splitting into horizontal+Vertical.
6. Send team messages (ranges above), confirm each person can see their images.
7. Tell Lux "batch 2 uploaded" → baseline snapshot for diffing/fix lists.
