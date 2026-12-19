# Lines label audit, December 2026 (FYDP-2 Phase 2 preparation)

- **Suspect batch:** 150 files on disk matching `lines/line_2018-10-10*` (137 in split). Note: earlier docs said 152, correct count is 150.
- **Blind test v1:** DeepSeek V4.1 Flash 1214 FAILED 8/12 clean-vs-line core, dismissed light lines as creases/glare. 150 review did not run.
- **Corrected rule:** continuous straight line across fabric = line defect even if crease-like.
- **Candidate labelling:** 24 suspect images human-labelled 18 line / 3 clean / 3 unsure.
- **Blind test v2:** PASSED 12/12 core, zero confident wrong, duplicates consistent. Validated for lines review only (weak on stain/hole).
- **150 review result:** keep 118, quarantine 26, unsure 6; 54 keeps below 0.80 confidence; needs_human_review 86.
- **Human gate:** Nafiz checks every quarantine/unsure/low-confidence keep + 30 random confident keeps; one audit error = 100% human review; unsure stays out of training.
- **Status:** human check IN PROGRESS. Manifests (`split.json`, `quarantine.json`) NOT yet changed. Manifest v2 only after human sign-off.

## File list

- `predictions.csv` — Blind test v1 DeepSeek predictions.
- `blind_test_v1_answer_key.csv` — Blind test v1 answer key.
- `diagnostic_missed_lines.jpg` — Compressed copy of the diagnostic montage of lines missed by blind test v1; original PNG retained locally.
- `human_labels.csv` — 24 candidate labels: 18 line, 3 clean, 3 unsure.
- `candidate_key.csv` — Candidate ID to source path mapping for the 24 suspect images.
- `blind_test_v2_predictions.csv` — Blind test v2 DeepSeek predictions.
- `blind_test_v2_answer_key.csv` — Blind test v2 answer key.
- `lines_review_deepseek.csv` — DeepSeek 150-file lines review with confidence and review flags.
- `human_review_checklist.csv` — 116-row human-review checklist built from the 150-file review.
- `build_test_set.py` — Seeded script that built the blind test v2 set and answer key.
- `build_audit.json` — Blind test v2 build audit (seed, pool counts, selection, group counts).
- `check_lines_review.py` — Validates the 150-file review and builds the human checklist.
- `make_blind_test.py` — Builds the blind test v1 upload set and answer key.
- `README.md` — This audit README.
