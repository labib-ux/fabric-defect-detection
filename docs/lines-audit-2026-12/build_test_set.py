#!/usr/bin/env python3
"""Stage B1: build the blind-test-v2 upload set and private answer key.

This script only reads manifests/labels and copies files.  It never opens or
decodes an image for viewing and makes no classification decisions.

Default mode is a dry run.  Pass --execute to fill human_labels.csv, copy the
20 uploads, and write the private answer key.  The upload folder and answer
key are created exclusively: if either already exists, the script stops.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path


HOME = Path.home()
V2 = HOME / "FYDP" / "blind_test_v2"
REPO = HOME / "FYDP" / "FYDP"
V1 = HOME / "FYDP" / "blind_test"

HUMAN_LABELS = V2 / "human_labels.csv"
CANDIDATE_KEY = V2 / "candidate_key_PRIVATE.csv"
CANDIDATES_DIR = V2 / "candidates"
UPLOAD_DIR = V2 / "upload_only_these"
ANSWER_KEY = V2 / "answer_key_PRIVATE_do_not_upload.csv"
AUDIT = V2 / "build_audit.json"

SPLIT = REPO / "data" / "split.json"
QUARANTINE = REPO / "data" / "quarantine.json"
V1_ANSWER_KEY = V1 / "answer_key_PRIVATE_do_not_upload.csv"

SEED = 20261219
HUMAN_NOTE = "confirmed by Nafiz 2026-12-19"

LINE_IDS = (
    "C01 C02 C03 C04 C05 C08 C09 C10 C12 C13 C14 C15 "
    "C17 C18 C19 C20 C23 C24"
).split()
CLEAN_IDS = ["C06", "C11", "C21"]
UNSURE_IDS = ["C07", "C16", "C22"]

OTHER_DEFECT_PREFIXES = [
    ("hole", "hole"),
    ("stain", "stain"),
    ("horizontal", "horizontal"),
    ("Vertical", "Vertical"),
]

KEY_COLUMNS = [
    "image_id",
    "source_path",
    "expected_verdict",
    "expected_type",
    "group",
]


def stop(message: str) -> None:
    print(f"STOP: {message}", file=sys.stderr)
    raise SystemExit(2)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def approved_human_labels() -> dict[str, str]:
    labels: dict[str, str] = {}
    for candidate_id in LINE_IDS:
        labels[candidate_id] = "line"
    for candidate_id in CLEAN_IDS:
        labels[candidate_id] = "clean"
    for candidate_id in UNSURE_IDS:
        labels[candidate_id] = "unsure"
    return labels


def validate_inputs() -> tuple[list[dict[str, str]], dict[str, str], dict, set[str]]:
    labels = read_csv(HUMAN_LABELS)
    expected_ids = [f"C{number:02d}" for number in range(1, 25)]
    actual_ids = [row["candidate_id"] for row in labels]
    if actual_ids != expected_ids:
        stop("human_labels.csv candidate rows are not C01..C24 in order.")

    approved = approved_human_labels()
    if set(approved) != set(expected_ids):
        stop("the staged label lists do not cover exactly C01..C24.")
    if len(LINE_IDS) != 18 or len(CLEAN_IDS) != 3 or len(UNSURE_IDS) != 3:
        stop("unexpected staged label counts.")

    candidate_rows = read_csv(CANDIDATE_KEY)
    candidate_sources = {row["candidate_id"]: row["source_path"] for row in candidate_rows}
    if list(candidate_sources) != expected_ids:
        stop("candidate_key_PRIVATE.csv is not the expected C01..C24 mapping.")
    if len(set(candidate_sources.values())) != 24:
        stop("candidate source paths are not unique.")

    split = json.loads(SPLIT.read_text(encoding="utf-8"))
    quarantine = json.loads(QUARANTINE.read_text(encoding="utf-8"))
    if not isinstance(split.get("train"), list) or not isinstance(split.get("test"), list):
        stop("split.json lacks train/test lists.")
    train, test = split["train"], split["test"]
    if set(train) & set(test):
        stop("split.json train and test are not disjoint.")
    all_split = set(train) | set(test)
    if len(train) + len(test) != len(all_split):
        stop("split.json contains duplicate paths.")

    dataset_root = Path(split["root"])
    if not dataset_root.is_dir():
        stop(f"dataset root does not exist: {dataset_root}")
    for path in all_split:
        if not (dataset_root / path).is_file():
            stop(f"split source missing: {path}")
    for source in candidate_sources.values():
        if not (dataset_root / source).is_file():
            stop(f"candidate source missing: {source}")

    # Candidate copies must be byte-identical to their named original source.
    for candidate_id, source in candidate_sources.items():
        candidate_file = CANDIDATES_DIR / f"{candidate_id}.jpg"
        if not candidate_file.is_file():
            stop(f"candidate copy missing: {candidate_file}")
        if sha256_file(candidate_file) != sha256_file(dataset_root / source):
            stop(f"candidate copy differs from its source: {candidate_id}")

    v1_rows = read_csv(V1_ANSWER_KEY)
    v1_sources = {row["source_path"] for row in v1_rows}
    if len(v1_sources) != 20:
        stop(f"expected 20 unique v1 source paths, found {len(v1_sources)}")

    quarantine_paths = {entry["path"] for entry in quarantine["entries"]}
    if len(quarantine_paths) != len(quarantine["entries"]):
        stop("quarantine.json contains duplicate paths.")
    in_split = quarantine_paths & all_split
    if in_split:
        stop(f"quarantine paths unexpectedly present in split: {sorted(in_split)[:3]}")

    # The selection pool is every path listed in split.json's train+test lists.
    if len(all_split - v1_sources - quarantine_paths) == 0:
        stop("empty pool after exclusions.")

    return labels, candidate_sources, split, v1_sources


def choose() -> tuple[list[dict[str, object]], dict[str, object]]:
    labels, candidate_sources, split, v1_sources = validate_inputs()
    quarantine = json.loads(QUARANTINE.read_text(encoding="utf-8"))
    quarantine_paths = {entry["path"] for entry in quarantine["entries"]}
    dataset_root = Path(split["root"])
    all_split = set(split["train"]) | set(split["test"])
    excluded = v1_sources | quarantine_paths
    pool = all_split - excluded

    def class_pool(prefix: str) -> list[str]:
        return sorted(path for path in pool if path.startswith(prefix))

    clean_pool = class_pool("defect free/")
    defect_pools = {prefix: class_pool(prefix) for prefix, _ in OTHER_DEFECT_PREFIXES}
    for prefix, candidates in defect_pools.items():
        if not candidates:
            stop(f"empty pool for prefix {prefix!r} after exclusions.")
    if len(clean_pool) == 0:
        stop("empty defect-free pool after exclusions.")

    # Exactly the suspect_cross_label quarantine entries, minus v1 sources.
    quarantined = [
        entry
        for entry in quarantine["entries"]
        if entry["verdict"] == "suspect_cross_label" and entry["path"] not in v1_sources
    ]
    if len(quarantined) != 2:
        stop(
            "expected exactly 2 suspect_cross_label quarantine entries after "
            f"excluding v1 sources, found {len(quarantined)}: "
            f"{[entry['path'] for entry in quarantined]}"
        )
    if len({entry["path"] for entry in quarantined}) != 2:
        stop("the two remaining suspect_cross_label entries are not distinct.")

    rng = random.Random(SEED)

    # 6 line: random sample of the 18 human-labelled line candidates.
    line_pick = rng.sample(sorted(LINE_IDS), 6)
    line_rows: list[dict[str, object]] = []
    for candidate_id in line_pick:
        line_rows.append(
            {
                "source_path": candidate_sources[candidate_id],
                "expected_verdict": "defect",
                "expected_type": "lines",
                "group": "core_line",
                "origin": f"human_label_line_candidate:{candidate_id}",
            }
        )

    # 6 clean: all three human-labelled clean candidates + 3 random defect-free.
    clean_rows: list[dict[str, object]] = []
    for candidate_id in CLEAN_IDS:
        clean_rows.append(
            {
                "source_path": candidate_sources[candidate_id],
                "expected_verdict": "defect-free",
                "expected_type": "none",
                "group": "core_clean",
                "origin": f"human_label_clean_candidate:{candidate_id}",
            }
        )
    clean_pick = rng.sample(clean_pool, 3)
    for source in clean_pick:
        clean_rows.append(
            {
                "source_path": source,
                "expected_verdict": "defect-free",
                "expected_type": "none",
                "group": "core_clean",
                "origin": "random_split_defect_free",
            }
        )

    # 4 other defects: one random path from each named class.
    other_rows: list[dict[str, object]] = []
    other_picks: dict[str, str] = {}
    for prefix, expected_type in OTHER_DEFECT_PREFIXES:
        source = rng.choice(defect_pools[prefix])
        other_picks[prefix] = source
        other_rows.append(
            {
                "source_path": source,
                "expected_verdict": "defect",
                "expected_type": expected_type,
                "group": "other_defect",
                "origin": f"random_split_{prefix}",
            }
        )

    # 2 quarantined known-clean: the two remaining suspect_cross_label entries.
    quarantined_rows = [
        {
            "source_path": entry["path"],
            "expected_verdict": "defect-free",
            "expected_type": "none",
            "group": "quarantined_clean",
            "origin": "quarantine_suspect_cross_label",
        }
        for entry in quarantined
    ]

    all_rows = line_rows + clean_rows + other_rows + quarantined_rows
    if len(all_rows) != 18:
        stop(f"expected 18 unique selected rows, got {len(all_rows)}")
    if len({row["source_path"] for row in all_rows}) != 18:
        stop("the 18 unique selected source paths are not distinct.")

    # 2 hidden duplicates: one randomly chosen selected line + one selected clean.
    line_dupe_of = rng.choice(line_rows)
    clean_dupe_of = rng.choice(clean_rows)
    duplicate_rows: list[dict[str, object]] = []
    for dupe_of in (line_dupe_of, clean_dupe_of):
        duplicate_rows.append(
            {
                "source_path": dupe_of["source_path"],
                "expected_verdict": dupe_of["expected_verdict"],
                "expected_type": dupe_of["expected_type"],
                "group": None,  # filled after shuffle with duplicate_of_Vxx
                "origin": "hidden_duplicate",
                "_dupe_of": dupe_of,
            }
        )

    all_rows += duplicate_rows
    if len(all_rows) != 20:
        stop(f"expected 20 rows including duplicates, got {len(all_rows)}")
    rng.shuffle(all_rows)
    for number, row in enumerate(all_rows, start=1):
        row["image_id"] = f"V{number:02d}"
    for row in duplicate_rows:
        row["group"] = f"duplicate_of_{row['_dupe_of']['image_id']}"

    # Guard: unsure candidates must never appear, directly or via duplicates.
    unsure_sources = {candidate_sources[candidate_id] for candidate_id in UNSURE_IDS}
    used_sources = {row["source_path"] for row in all_rows}
    if unsure_sources & used_sources:
        stop("an unsure candidate source appears in the test set.")

    # Group-shape checks.
    groups = Counter(str(row["group"]) for row in all_rows)
    for group, count in (("core_line", 6), ("core_clean", 6), ("other_defect", 4), ("quarantined_clean", 2)):
        if groups[group] != count:
            stop(f"group {group}: expected {count}, got {groups[group]}")
    duplicate_groups = sorted(group for group in groups if group.startswith("duplicate_of_"))
    if len(duplicate_groups) != 2 or any(groups[group] != 1 for group in duplicate_groups):
        stop(f"bad duplicate groups: {duplicate_groups}")
    if sum(groups.values()) != 20:
        stop("group counts do not sum to 20.")
    if sum(groups[group] for group in ("core_line", "core_clean")) != 12:
        stop("core count is not 12.")

    # Each expected_type must match its source class/group.
    for row in all_rows:
        source = str(row["source_path"])
        group = str(row["group"])
        if group == "core_line":
            if row["expected_type"] != "lines" or row["expected_verdict"] != "defect":
                stop("bad core_line expectation.")
        elif group == "core_clean" or group == "quarantined_clean":
            if row["expected_type"] != "none" or row["expected_verdict"] != "defect-free":
                stop(f"bad clean expectation in {group}.")
        elif group == "other_defect":
            prefix = next(part for part, _ in OTHER_DEFECT_PREFIXES if source.startswith(part + "/"))
            expected_type = dict(OTHER_DEFECT_PREFIXES)[prefix]
            if row["expected_type"] != expected_type or row["expected_verdict"] != "defect":
                stop(f"bad other_defect expectation for {source}")
        elif group.startswith("duplicate_of_"):
            original = row["_dupe_of"]
            if (row["expected_verdict"], row["expected_type"]) != (
                original["expected_verdict"],
                original["expected_type"],
            ):
                stop("duplicate expectations do not match their original.")
        else:
            stop(f"unknown group {group}")
        if not (dataset_root / source).is_file():
            stop(f"selected source missing: {source}")

    audit = {
        "seed": SEED,
        "rng": "single random.Random(seed) for line sample -> clean sample -> "
               "other-class choices -> duplicate choices -> final shuffle",
        "dataset_root": str(dataset_root),
        "pool": {
            "definition": "union of split.json train and test lists, then exclusions",
            "split_train": len(split["train"]),
            "split_test": len(split["test"]),
            "split_union": len(all_split),
            "v1_unique_sources_excluded": len(v1_sources),
            "quarantine_paths_excluded": len(quarantine_paths),
            "defect_free_pool": len(clean_pool),
            **{f"{prefix}_pool": len(defect_pools[prefix]) for prefix, _ in OTHER_DEFECT_PREFIXES},
        },
        "human_labels": {
            "line": LINE_IDS,
            "clean": CLEAN_IDS,
            "unsure": UNSURE_IDS,
            "note": HUMAN_NOTE,
        },
        "selection": {
            "line_candidates": line_pick,
            "fixed_clean_candidates": CLEAN_IDS,
            "sampled_defect_free": clean_pick,
            "other_defect_by_prefix": other_picks,
            "quarantined_clean": [entry["path"] for entry in quarantined],
            "duplicate_of_line_image_id": line_dupe_of["image_id"],
            "duplicate_of_clean_image_id": clean_dupe_of["image_id"],
        },
        "group_counts": dict(sorted(groups.items())),
    }
    return all_rows, audit


def fill_human_labels() -> None:
    rows = read_csv(HUMAN_LABELS)
    approved = approved_human_labels()
    for row in rows:
        row["human_verdict"] = approved[row["candidate_id"]]
        row["human_note"] = HUMAN_NOTE
    with HUMAN_LABELS.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["candidate_id", "human_verdict", "human_note"],
            lineterminator="\r\n",
        )
        writer.writeheader()
        writer.writerows(rows)

    check = read_csv(HUMAN_LABELS)
    if len(check) != 24:
        stop("human_labels.csv did not round-trip with 24 rows.")
    for row in check:
        if row["human_verdict"] != approved[row["candidate_id"]] or row["human_note"] != HUMAN_NOTE:
            stop(f"human_labels.csv round-trip mismatch at {row['candidate_id']}.")


def write_uploads(rows: list[dict[str, object]], dataset_root: Path) -> None:
    if os.path.lexists(UPLOAD_DIR):
        stop(f"refusing to overwrite existing upload path: {UPLOAD_DIR}")
    if os.path.lexists(ANSWER_KEY):
        stop(f"refusing to overwrite existing answer key: {ANSWER_KEY}")

    staging = Path(tempfile.mkdtemp(prefix=".upload_staging_", dir=str(V2)))
    try:
        for row in rows:
            source = dataset_root / str(row["source_path"])
            destination = staging / f"{row['image_id']}.jpg"
            shutil.copy2(source, destination)
        staged = sorted(path.name for path in staging.iterdir())
        expected = [f"V{number:02d}.jpg" for number in range(1, 21)]
        if staged != expected:
            stop(f"staged upload names are wrong: {staged}")
        if os.path.lexists(UPLOAD_DIR):
            stop(f"refusing to overwrite existing upload path: {UPLOAD_DIR}")
        os.rename(staging, UPLOAD_DIR)
    except BaseException:
        if staging.exists():
            shutil.rmtree(staging)
        raise


def write_answer_key(rows: list[dict[str, object]]) -> None:
    if os.path.lexists(ANSWER_KEY):
        stop(f"refusing to overwrite existing answer key: {ANSWER_KEY}")
    payload = [
        {column: row.get(column) for column in KEY_COLUMNS}
        for row in rows
    ]
    with ANSWER_KEY.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=KEY_COLUMNS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(payload)


def verify_outputs(rows: list[dict[str, object]], dataset_root: Path) -> None:
    key_rows = read_csv(ANSWER_KEY)
    if len(key_rows) != 20:
        stop(f"answer key has {len(key_rows)} rows, not 20")
    if list(key_rows[0]) != KEY_COLUMNS:
        stop("answer key columns are wrong.")
    if [row["image_id"] for row in key_rows] != [f"V{n:02d}" for n in range(1, 21)]:
        stop("answer key image_ids are not V01..V20 in order.")
    by_id = {row["image_id"]: row for row in key_rows}
    upload_names = sorted(path.name for path in UPLOAD_DIR.iterdir())
    if upload_names != [f"V{n:02d}.jpg" for n in range(1, 21)]:
        stop("upload folder does not contain exactly V01.jpg..V20.jpg")
    if len(upload_names) != 20:
        stop("upload folder count is not 20")
    for row in key_rows:
        upload_path = UPLOAD_DIR / f"{row['image_id']}.jpg"
        source_path = dataset_root / row["source_path"]
        if not upload_path.is_file():
            stop(f"missing upload {upload_path.name}")
        if sha256_file(upload_path) != sha256_file(source_path):
            stop(f"upload {upload_path.name} differs from its source")
    for row in key_rows:
        if row["group"].startswith("duplicate_of_"):
            original_id = row["group"][len("duplicate_of_"):]
            original = by_id.get(original_id)
            if original is None:
                stop(f"duplicate group references unknown id {original_id}")
            if row["source_path"] != original["source_path"]:
                stop(f"duplicate {row['image_id']} does not share the original's source")
            if (row["expected_verdict"], row["expected_type"]) != (
                original["expected_verdict"],
                original["expected_type"],
            ):
                stop(f"duplicate {row['image_id']} expectations differ from original")
            if sha256_file(UPLOAD_DIR / f"{row['image_id']}.jpg") != sha256_file(
                UPLOAD_DIR / f"{original_id}.jpg"
            ):
                stop(f"duplicate {row['image_id']} is not byte-identical to {original_id}")

    groups = Counter(row["group"] for row in key_rows)
    print("Verified answer key and uploads.")
    print("Group counts:")
    for group, count in sorted(groups.items()):
        print(f"  {group}: {count}")
    print(f"Total rows: {len(key_rows)} | core: {groups['core_line'] + groups['core_clean']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="write labels, uploads, answer key")
    args = parser.parse_args()

    if args.execute:
        if os.path.lexists(UPLOAD_DIR):
            stop(f"refusing to overwrite existing upload path: {UPLOAD_DIR}")
        if os.path.lexists(ANSWER_KEY):
            stop(f"refusing to overwrite existing answer key: {ANSWER_KEY}")

    rows, audit = choose()

    print(f"Seed: {SEED}")
    print(f"Pool: {audit['pool']}")
    print(f"Selected line candidates: {audit['selection']['line_candidates']}")
    print(f"Selected defect-free: {audit['selection']['sampled_defect_free']}")
    print(f"Selected other defects: {audit['selection']['other_defect_by_prefix']}")
    print(f"Selected quarantined clean: {audit['selection']['quarantined_clean']}")
    print(
        "Duplicate originals:",
        audit["selection"]["duplicate_of_line_image_id"],
        audit["selection"]["duplicate_of_clean_image_id"],
    )
    print("Final answer key (private):")
    for row in rows:
        print(
            f"  {row['image_id']}: {row['source_path']} | "
            f"{row['expected_verdict']} | {row['expected_type']} | {row['group']}"
        )
    print("Group counts:", audit["group_counts"])

    if not args.execute:
        print("DRY RUN ONLY: no files written. Re-run with --execute.")
        return

    dataset_root = Path(json.loads(SPLIT.read_text(encoding="utf-8"))["root"])
    fill_human_labels()
    write_uploads(rows, dataset_root)
    write_answer_key(rows)
    verify_outputs(rows, dataset_root)
    audit["upload_files"] = sorted(path.name for path in UPLOAD_DIR.iterdir())
    audit["answer_key_sha256"] = sha256_file(ANSWER_KEY)
    audit["human_labels_sha256"] = sha256_file(HUMAN_LABELS)
    AUDIT.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {ANSWER_KEY}")
    print(f"Wrote {UPLOAD_DIR} (20 files)")
    print(f"Wrote {AUDIT}")


if __name__ == "__main__":
    main()
