#!/usr/bin/env python3
"""Validate DeepSeek's 150-file Lines review and build Nafiz's human checklist.

Usage:
    python3 check_lines_review.py [path/to/lines_review_deepseek.csv]

Default input: ~/FYDP/blind_test_v2/lines_review_deepseek.csv
Output: human_review_checklist.csv next to the input (never overwrites).
Standard library only. Reads the CSV only; never touches images or manifests.
"""
import csv
import random
import sys
from collections import Counter
from pathlib import Path

EXPECTED_HEADER = [
    "filename", "verdict", "visible_defect", "defect_type_guess",
    "confidence", "reason", "needs_human_review", "in_split",
    "already_quarantined",
]
EXPECTED_ROWS = 150
VERDICTS = {"keep", "quarantine", "unsure"}
VISIBLE = {"yes", "no", "unsure", "unclear"}
TYPES = {"lines", "hole", "stain", "horizontal", "vertical", "none", "unsure", "unknown"}


def main() -> int:
    path = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else \
        Path.home() / "FYDP" / "blind_test_v2" / "lines_review_deepseek.csv"
    if not path.is_file():
        print(f"STOP: {path} does not exist. Nothing was written.")
        return 2

    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
        rows = list(reader)

    problems, warnings = [], []
    if header != EXPECTED_HEADER:
        problems.append(f"Header mismatch: got {header}, expected {EXPECTED_HEADER}")
    if len(rows) != EXPECTED_ROWS:
        problems.append(f"Row count is {len(rows)}, expected {EXPECTED_ROWS}.")

    names = [(r.get("filename") or "").strip() for r in rows]
    dupes = [n for n, c in Counter(names).items() if c > 1]
    if dupes:
        problems.append(f"Duplicate filenames ({len(dupes)}): {dupes[:10]}")
    bad_prefix = [n for n in names if not Path(n).name.startswith("line_2018-10-10")]
    if bad_prefix:
        problems.append(f"Filenames not in suspect batch ({len(bad_prefix)}): {bad_prefix[:10]}")

    for i, r in enumerate(rows, start=2):  # CSV line number
        name = (r.get("filename") or "").strip()
        verdict = (r.get("verdict") or "").strip().lower()
        visible = (r.get("visible_defect") or "").strip().lower()
        dtype = (r.get("defect_type_guess") or "").strip().lower()
        reason = (r.get("reason") or "").strip()
        review = (r.get("needs_human_review") or "").strip().lower()
        try:
            conf = float(r.get("confidence") or "")
            if not 0.0 <= conf <= 1.0:
                raise ValueError
        except ValueError:
            problems.append(f"Line {i} ({name}): confidence not in 0.00-1.00.")
            continue
        if verdict not in VERDICTS:
            problems.append(f"Line {i} ({name}): bad verdict '{verdict}'.")
        if visible not in VISIBLE:
            problems.append(f"Line {i} ({name}): bad visible_defect '{visible}'.")
        if dtype not in TYPES:
            problems.append(f"Line {i} ({name}): bad defect_type_guess '{dtype}'.")
        if not reason:
            warnings.append(f"Line {i} ({name}): empty reason.")
        expected_review = "yes" if (
            verdict in {"quarantine", "unsure"} or (verdict == "keep" and conf < 0.80)
        ) else "no"
        if review != expected_review:
            problems.append(
                f"Line {i} ({name}): needs_human_review='{review}', "
                f"expected '{expected_review}'."
            )
        if verdict == "keep" and (visible != "yes" or dtype != "lines"):
            warnings.append(f"Line {i} ({name}): keep but visible={visible}, type={dtype}.")
        if verdict == "quarantine" and visible == "yes" and dtype == "lines":
            warnings.append(f"Line {i} ({name}): quarantine but looks like a clear line.")
        r["_conf"] = conf
        r["_verdict"] = verdict

    counts = Counter((r.get("verdict") or "").strip().lower() for r in rows)
    print(f"File: {path}")
    print(f"Rows: {len(rows)}  keep={counts['keep']}  "
          f"quarantine={counts['quarantine']}  unsure={counts['unsure']}")
    for w in warnings:
        print(f"WARNING: {w}")
    if problems:
        print("\nVALIDATION FAILED — do not trust this CSV yet:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("Validation: OK (header, 150 unique suspect files, values, review flags).")

    must_check = [r for r in rows if r["_verdict"] in {"quarantine", "unsure"}
                  or (r["_verdict"] == "keep" and r["_conf"] < 0.80)]
    confident_keeps = [r for r in rows
                       if r["_verdict"] == "keep" and r["_conf"] >= 0.80]
    rng = random.Random(20261218)
    spot = rng.sample(confident_keeps, min(30, len(confident_keeps)))
    checklist = must_check + spot

    out = path.with_name("human_review_checklist.csv")
    if out.exists():
        print(f"\nSTOP: {out} already exists — refusing to overwrite your checklist. "
              "Rename it and re-run if you want a fresh one.")
        return 3
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["filename", "deepseek_verdict", "confidence", "reason",
                    "why_checking", "my_decision_keep_or_quarantine", "notes"])
        for r in must_check:
            w.writerow([r["filename"], r["_verdict"], r["confidence"], r["reason"],
                        "quarantine/unsure/low-confidence", "", ""])
        for r in spot:
            w.writerow([r["filename"], r["_verdict"], r["confidence"], r["reason"],
                        "random spot-check of confident keeps", "", ""])
    print(f"\nHuman checklist written: {out}")
    print(f"  Must check yourself: {len(must_check)} "
          f"(every quarantine + unsure + keep below 0.80)")
    print(f"  Random spot-check keeps: {len(spot)}")
    print("Fill my_decision_keep_or_quarantine for every row. "
          "Only then freeze manifest v2 — DeepSeek flags, you decide.")
    print("AUDIT TRIGGER: if even ONE spot-check keep is wrong, "
          "expand to 100% human review of all 150. No exceptions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
