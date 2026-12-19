#!/usr/bin/env python3
"""Build the blind test upload folder and private answer key.

Standard library only. Refuses to overwrite an existing ~/FYDP/blind_test.
"""

import csv
import json
import os
import random
import shutil
import sys
from pathlib import Path

REPO = Path.home() / "FYDP" / "FYDP"
SPLIT_PATH = REPO / "data" / "split.json"
QUARANTINE_PATH = REPO / "data" / "quarantine.json"
OUT_DIR = Path.home() / "FYDP" / "blind_test"
UPLOAD_DIR = OUT_DIR / "upload_only_these"
KEY_PATH = OUT_DIR / "answer_key_PRIVATE_do_not_upload.csv"
BATCHES_PATH = OUT_DIR / "batches.txt"
SEED = 20261218

OTHER_CLASSES = ["hole/", "stain/", "horizontal/", "Vertical/"]
PASS_RULE = (
    "Pass = at least 11/12 on the 6 clean + 6 lines core, zero wrong answers "
    "at confidence 0.80+, unsure on no more than 3 of 20 unique images, both "
    "duplicates get the same verdict both times, and no quarantined "
    "known-clean image called a defect at 0.80+ confidence."
)


def fail(message):
    print("ERROR: " + message)
    sys.exit(1)


def main():
    # --- Preflight checks: stop before creating or copying anything ---
    if not REPO.is_dir():
        fail(f"Repo not found: {REPO}")
    if not SPLIT_PATH.is_file():
        fail(f"Manifest not found: {SPLIT_PATH}")
    if not QUARANTINE_PATH.is_file():
        fail(f"Manifest not found: {QUARANTINE_PATH}")
    if OUT_DIR.exists():
        fail(
            f"Output folder already exists and will not be overwritten: {OUT_DIR}"
        )

    try:
        with SPLIT_PATH.open("r", encoding="utf-8") as f:
            split = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"Could not read {SPLIT_PATH}: {exc}")

    try:
        with QUARANTINE_PATH.open("r", encoding="utf-8") as f:
            quarantine = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"Could not read {QUARANTINE_PATH}: {exc}")

    root_value = split.get("root")
    if not isinstance(root_value, str) or not root_value.strip():
        fail("split.json has no valid 'root' field")
    dataset_root = Path(root_value).expanduser()
    if not dataset_root.is_dir():
        fail(f"Dataset root from split.json does not exist: {dataset_root}")

    train = split.get("train")
    test = split.get("test")
    if not isinstance(train, list) or not isinstance(test, list):
        fail("split.json must contain 'train' and 'test' path lists")

    entries = quarantine.get("entries")
    if not isinstance(entries, list):
        fail("quarantine.json must contain an 'entries' list")

    quarantine_paths = {
        e["path"] for e in entries
        if isinstance(e, dict) and isinstance(e.get("path"), str)
    }

    # Split paths excluding anything listed in quarantine.
    split_paths = []
    seen = set()
    for p in train + test:
        if not isinstance(p, str) or p in seen:
            continue
        seen.add(p)
        if p not in quarantine_paths:
            split_paths.append(p)

    clean_pool = sorted(p for p in split_paths if p.startswith("defect free/"))
    lines_pool = sorted(
        p for p in split_paths
        if p.startswith("lines/") and "line_2018-10-10" not in p
    )
    other_pools = {
        cls: sorted(p for p in split_paths if p.startswith(cls))
        for cls in OTHER_CLASSES
    }

    if len(lines_pool) != 6:
        print(
            f"NOTE: expected 6 non-suspect lines images, found {len(lines_pool)}"
        )
    if len(clean_pool) < 6:
        fail(f"Clean pool has fewer than 6 images ({len(clean_pool)})")
    if len(lines_pool) < 6:
        fail(f"Non-suspect lines pool has fewer than 6 images ({len(lines_pool)})")
    if len(lines_pool) > 6:
        fail(
            f"Non-suspect lines pool has {len(lines_pool)} images; "
            "spec requires using exactly all 6 non-suspect images"
        )
    for cls, pool in other_pools.items():
        if not pool:
            fail(f"No available images for defect class '{cls}'")

    q_clean_pool = sorted({
        e["path"] for e in entries
        if isinstance(e, dict)
        and e.get("verdict") == "suspect_cross_label"
        and isinstance(e.get("path"), str)
    })
    if len(q_clean_pool) < 4:
        fail(
            "Fewer than 4 quarantined known-clean (suspect_cross_label) "
            f"entries found ({len(q_clean_pool)})"
        )

    # --- Seeded selection ---
    rng = random.Random(SEED)

    selected_clean = rng.sample(clean_pool, 6)
    selected_lines = list(lines_pool)  # all 6 non-suspect lines images
    selected_other = [
        (cls, rng.choice(other_pools[cls])) for cls in OTHER_CLASSES
    ]
    selected_qclean = rng.sample(q_clean_pool, 4)

    items = []
    for p in selected_clean:
        items.append({
            "source_path": p,
            "expected_verdict": "defect-free",
            "expected_type": "none",
            "group": "clean",
        })
    for p in selected_lines:
        items.append({
            "source_path": p,
            "expected_verdict": "defect",
            "expected_type": "lines",
            "group": "lines",
        })
    for cls, p in selected_other:
        items.append({
            "source_path": p,
            "expected_verdict": "defect",
            "expected_type": cls.rstrip("/").lower(),
            "group": "other",
        })
    for p in selected_qclean:
        items.append({
            "source_path": p,
            "expected_verdict": "defect-free",
            "expected_type": "none",
            "group": "quarantined_known_clean",
        })

    # Hidden duplicates: second copy of first selected clean and first lines.
    first_clean = selected_clean[0]
    first_lines = selected_lines[0]
    items.append({
        "source_path": first_clean,
        "expected_verdict": "defect-free",
        "expected_type": "none",
        "group": "duplicate_of_clean",
    })
    items.append({
        "source_path": first_lines,
        "expected_verdict": "defect",
        "expected_type": "lines",
        "group": "duplicate_of_lines",
    })

    assert len(items) == 22, f"Expected 22 items, got {len(items)}"

    # Verify every selected source file exists before copying anything.
    missing = []
    for item in items:
        src = dataset_root / item["source_path"]
        if not src.is_file():
            missing.append(str(item["source_path"]))
    if missing:
        print("ERROR: Selected source files are missing from dataset root:")
        for m in missing:
            print("  MISSING: " + m)
        print("Nothing was copied.")
        sys.exit(1)

    # Shuffle with the same seeded RNG, then assign T01..T22.
    rng.shuffle(items)
    width = 2
    for idx, item in enumerate(items, start=1):
        item["image_id"] = f"T{idx:0{width}d}"

    # --- Create output and copy ---
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        fail(f"Could not create output folder {UPLOAD_DIR}: {exc}")

    copied = 0
    for item in items:
        src = dataset_root / item["source_path"]
        ext = src.suffix.lower()
        dest = UPLOAD_DIR / (item["image_id"] + ext)
        try:
            shutil.copy2(src, dest)
        except OSError as exc:
            fail(f"Failed copying {src} to {dest}: {exc}")
        copied += 1

    # --- Answer key (outside upload folder) ---
    try:
        with KEY_PATH.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "image_id",
                "source_path",
                "expected_verdict",
                "expected_type",
                "group",
            ])
            for item in items:
                writer.writerow([
                    item["image_id"],
                    item["source_path"],
                    item["expected_verdict"],
                    item["expected_type"],
                    item["group"],
                ])
    except OSError as exc:
        fail(f"Could not write answer key {KEY_PATH}: {exc}")

    # --- Batches file ---
    try:
        with BATCHES_PATH.open("w", encoding="utf-8") as f:
            ids = [item["image_id"] for item in items]
            for start in range(0, len(ids), 6):
                batch = ids[start:start + 6]
                f.write(f"Batch {start // 6 + 1}: " + " ".join(batch) + "\n")
            f.write("\n" + PASS_RULE + "\n")
    except OSError as exc:
        fail(f"Could not write batches file {BATCHES_PATH}: {exc}")

    print(f"Copied {copied} images to: {UPLOAD_DIR}")
    print(f"Answer key: {KEY_PATH}")
    print(f"Batches: {BATCHES_PATH}")
    print("Originals and manifests were not modified (read-only access only).")


if __name__ == "__main__":
    main()
