# Manifest v2 proposal — FYDP-2 Lines audit, 2026-12-19

**Status: PROPOSAL ONLY — awaiting Nafiz sign-off.**
`data/split.json` and `data/quarantine.json` have not been edited. This proposal has not been committed or pushed.

## Final decisions (150 suspect files)

| final_decision | count |
|---|---:|
| keep | 110 |
| quarantine | 33 |
| unsure | 7 |
| **total** | **150** |

Source of the final decision:

| source | keep | quarantine | unsure | total |
|---|---:|---:|---:|---:|
| human_check | 76 | 33 | 7 | 116 |
| deepseek_confident | 34 | 0 | 0 | 34 |
| **total** | **110** | **33** | **7** | **150** |

Keep breakdown: 46 low-confidence human keeps + 30 spot-check human keeps + 34
confident keeps not in the checklist. All 64 originally confident keeps remain
keep (30 spot-checked in the checklist, 34 not in the checklist).

Checklist totals: keep 76, quarantine 33, unsure 7.

## Method summary

- Human decisions were applied to the 116 checklist rows by time code.
- Quarantine/unsure check set (32): 30 quarantine, 2 unsure (`10_01_12`, `11_41_14`).
- Low-confidence keeps (54): 46 keep; 3 quarantine (`10_51_02`, `11_16_44`,
  `11_19_04`); 5 unsure (`10_21_43`, `10_29_47` both copies, `10_52_48`, `11_38_55`).
- Spot-check keeps (30): all 30 keep.
- All 116 rows have notes `human check 2026-12-19, Lux+Nafiz, enhanced sheets`.
- `10_29_47` matched both the `(1)` and non-`(1)` copies as specified; every other
  exception time code matched exactly one checklist row.
- The 34 confident keeps not in the checklist stay keep with source
  `deepseek_confident` (all 34 have DeepSeek verdict keep, confidence >= 0.80,
  and `needs_human_review=no`).
- The decisions are in `human_review_checklist_filled.csv` (new file; the original
  checklist remains unchanged) and `lines_final_decisions.csv`.

## Split impact

Current split: 2,549 images = 2,081 train + 468 test. Lines class: 143 total
(141 train / 2 test), of which 137 are suspect `line_2018-10-10*` (all train)
and 6 are other lines images (4 train / 2 test).

Of the 40 final quarantine/unsure suspect files, 36 are currently in the split:

| final_decision | in train | in test | not in split | total |
|---|---:|---:|---:|---:|
| quarantine | 31 | 0 | 2 | 33 |
| unsure | 5 | 0 | 2 | 7 |
| **total** | **36** | **0** | **4** | **40** |

- 3 of the 40 are already in `data/quarantine.json` (2 final quarantine:
  `11_05_40`, `11_58_54`; 1 final unsure: `11_41_14`). They are
  listed more precisely below. All 3 are currently not in the split.
- The 4 non-keep rows not in the split are those 3 already-quarantined rows plus
  the byte-identical duplicate `10_29_47.995625(1).jpg` (final unsure).
- After the proposed removal: split total 2,513 (2,045 train / 468 test);
  lines class 107 total (105 train / 2 test) = 101 suspect keeps + 6 other lines
  images. 101 of the 110 suspect keeps remain in the split; 9 keep rows are
  outside the split.
- 3 already quarantined at proposal time: `11_05_40.691097`, `11_41_14.456214`,
  `11_58_54.758485`. Corresponding final decisions: quarantine, unsure, quarantine.

## Duplicate findings

Eight `(1)` pairs are represented in the 116-row checklist. For every one, the
`(1)` file is SHA-256 byte-identical to its non-`(1)` twin; the twin is in train
and the `(1)` file is not in the split. Therefore both copies of any pair are
never in the split, and there is no train/test leakage from these pairs:

| pair key | SHA-256 identical | (1) in split | non-(1) twin in split |
|---|---:|---|---|
| `10_29_47.995625` | yes | no | train |
| `10_30_25.985902` | yes | no | train |
| `10_31_31.252520` | yes | no | train |
| `10_32_03.800497` | yes | no | train |
| `10_33_11.583120` | yes | no | train |
| `10_33_56.678673` | yes | no | train |
| `10_34_27.455159` | yes | no | train |
| `10_35_31.116461` | yes | no | train |

Two further `(1)` pairs exist on disk with the same result: `10_29_15.844999`, `10_32_34.752393`.
Neither is in the checklist. All 10 `(1)` files are already recorded in
`split.json`'s `removed_duplicates` with the non-`(1)` twin kept. No changes to
duplicate handling or to the split for duplicates are proposed here.

## Exact changes proposed (not applied)

### `data/split.json`

Apply as a targeted in-place removal from the current manifest (do not re-run
the split generator, which would also recalculate duplicate metadata):

1. Remove exactly the 36 paths below from `train` (31 final quarantine, 5 final
   unsure). Remove 0 paths from `test`. Do not reassign any split.
2. Set `total_images` 2549 -> 2513 and `pattern_matched_files` 555 -> 519.
3. Set `per_class.lines.n_train` 141 -> 105; `per_class.lines.n_test` stays 2.
4. Set `quarantined_excluded` to the sorted union of all proposed
   `quarantine.json` paths: 49 paths (12 current + 37 new; this includes the 3
   lines paths already present). `quarantine_missing` stays empty.
5. Leave all other fields unchanged. In particular leave `removed_duplicates`
   and `exact_duplicates_removed` (17) unchanged: no duplicate-driven split
   change is proposed.

The 36 paths to remove from `train`:

```text
lines/line_2018-10-10 09_37_25.363732.jpg
lines/line_2018-10-10 09_38_32.561990.jpg
lines/line_2018-10-10 09_40_28.709467.jpg
lines/line_2018-10-10 09_41_10.085189.jpg
lines/line_2018-10-10 10_01_12.675905.jpg
lines/line_2018-10-10 10_19_23.278896.jpg
lines/line_2018-10-10 10_19_55.857697.jpg
lines/line_2018-10-10 10_21_43.370208.jpg
lines/line_2018-10-10 10_24_49.817575.jpg
lines/line_2018-10-10 10_25_49.630467.jpg
lines/line_2018-10-10 10_29_47.995625.jpg
lines/line_2018-10-10 10_47_04.543499.jpg
lines/line_2018-10-10 10_47_44.866193.jpg
lines/line_2018-10-10 10_49_58.731187.jpg
lines/line_2018-10-10 10_51_02.127462.jpg
lines/line_2018-10-10 10_52_48.187857.jpg
lines/line_2018-10-10 11_02_01.266587.jpg
lines/line_2018-10-10 11_03_08.255934.jpg
lines/line_2018-10-10 11_04_27.945403.jpg
lines/line_2018-10-10 11_13_49.531314.jpg
lines/line_2018-10-10 11_14_24.777900.jpg
lines/line_2018-10-10 11_14_56.504430.jpg
lines/line_2018-10-10 11_16_03.960483.jpg
lines/line_2018-10-10 11_16_44.649188.jpg
lines/line_2018-10-10 11_17_16.895198.jpg
lines/line_2018-10-10 11_19_04.854536.jpg
lines/line_2018-10-10 11_21_18.422831.jpg
lines/line_2018-10-10 11_29_32.499997.jpg
lines/line_2018-10-10 11_38_55.146448.jpg
lines/line_2018-10-10 11_41_47.766418.jpg
lines/line_2018-10-10 11_44_44.645529.jpg
lines/line_2018-10-10 11_57_43.558575.jpg
lines/line_2018-10-10 12_00_20.159915.jpg
lines/line_2018-10-10 12_03_44.610053.jpg
lines/line_2018-10-10 12_04_47.643010.jpg
lines/line_2018-10-10 12_06_10.550192.jpg
```

### `data/quarantine.json`

1. Keep the 12 existing entries. Append the 37 new lines entries below: 31 with
   `"verdict": "quarantine"` and 6 with `"verdict": "unsure"`. Use the path
   `lines/<filename>` and reason
   `FYDP-2 Lines human check 2026-12-19 (Lux+Nafiz, enhanced sheets)`.
2. For the 3 already-listed lines entries, set `verdict` to the final decision
   and add the same human-check reason: `11_05_40.691097` -> quarantine,
   `11_41_14.456214` -> unsure, `11_58_54.758485` -> quarantine.
3. Set top-level `version` 1 -> 2 and `date` 2026-09-18 -> 2026-12-19; retain the
   policy text. After this: 49 entries total (9 hole entries + 40 lines entries:
   33 quarantine + 7 unsure by final decision).

The 37 paths to append:

```text
lines/line_2018-10-10 09_37_25.363732.jpg
lines/line_2018-10-10 09_38_32.561990.jpg
lines/line_2018-10-10 09_40_28.709467.jpg
lines/line_2018-10-10 09_41_10.085189.jpg
lines/line_2018-10-10 10_01_12.675905.jpg
lines/line_2018-10-10 10_19_23.278896.jpg
lines/line_2018-10-10 10_19_55.857697.jpg
lines/line_2018-10-10 10_21_43.370208.jpg
lines/line_2018-10-10 10_24_49.817575.jpg
lines/line_2018-10-10 10_25_49.630467.jpg
lines/line_2018-10-10 10_29_47.995625(1).jpg
lines/line_2018-10-10 10_29_47.995625.jpg
lines/line_2018-10-10 10_47_04.543499.jpg
lines/line_2018-10-10 10_47_44.866193.jpg
lines/line_2018-10-10 10_49_58.731187.jpg
lines/line_2018-10-10 10_51_02.127462.jpg
lines/line_2018-10-10 10_52_48.187857.jpg
lines/line_2018-10-10 11_02_01.266587.jpg
lines/line_2018-10-10 11_03_08.255934.jpg
lines/line_2018-10-10 11_04_27.945403.jpg
lines/line_2018-10-10 11_13_49.531314.jpg
lines/line_2018-10-10 11_14_24.777900.jpg
lines/line_2018-10-10 11_14_56.504430.jpg
lines/line_2018-10-10 11_16_03.960483.jpg
lines/line_2018-10-10 11_16_44.649188.jpg
lines/line_2018-10-10 11_17_16.895198.jpg
lines/line_2018-10-10 11_19_04.854536.jpg
lines/line_2018-10-10 11_21_18.422831.jpg
lines/line_2018-10-10 11_29_32.499997.jpg
lines/line_2018-10-10 11_38_55.146448.jpg
lines/line_2018-10-10 11_41_47.766418.jpg
lines/line_2018-10-10 11_44_44.645529.jpg
lines/line_2018-10-10 11_57_43.558575.jpg
lines/line_2018-10-10 12_00_20.159915.jpg
lines/line_2018-10-10 12_03_44.610053.jpg
lines/line_2018-10-10 12_04_47.643010.jpg
lines/line_2018-10-10 12_06_10.550192.jpg
```

These changes are a proposal only. Nothing has been applied to either manifest.
