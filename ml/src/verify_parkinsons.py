"""
Verify Arm B Parkinson's dataset integrity and emit acquisition check artifact.

    python ml/src/verify_parkinsons.py

Reads data/raw/parkinsons/pd_speech_features.csv, validates all shapes and counts,
and writes artifacts/clean/parkinsons/acquisition_check.json.
"""

import csv
from datetime import date
import json
from pathlib import Path
import sys
from collections import Counter


def get_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def verify_parkinsons(raw_path: Path, output_json: Path) -> dict:
    if not raw_path.exists():
        sys.exit(
            f"PROBLEM: raw file not found at {raw_path}\n"
            "Run 'python ml/src/fetch_parkinsons.py' first."
        )

    with open(raw_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        # Decorative group header
        decorative_row = next(reader)
        header = next(reader)
        rows = list(reader)

    print("note: skipped the decorative feature-group header row")

    n_rows = len(rows)
    n_cols = len(header)

    if n_rows != 756:
        sys.exit(f"PROBLEM: expected 756 rows, got {n_rows}")

    if n_cols != 755:
        sys.exit(f"PROBLEM: expected 755 columns, got {n_cols}")

    if header[0] != "id" or header[-1] != "class":
        sys.exit(f"PROBLEM: unexpected column names: first={header[0]}, last={header[-1]}")

    feature_names = header[1:-1]
    n_features = len(feature_names)
    if n_features != 753:
        sys.exit(f"PROBLEM: expected 753 features, got {n_features}")

    # Extract columns
    group_ids = []
    classes = []
    missing_count = 0
    non_numeric_cols = 0

    for r_idx, r in enumerate(rows):
        if len(r) != n_cols:
            sys.exit(f"PROBLEM: row {r_idx} has {len(r)} columns, expected {n_cols}")

        group_ids.append(int(r[0]))
        classes.append(int(r[-1]))

        for val in r[1:-1]:
            s_val = val.strip()
            if not s_val:
                missing_count += 1
            else:
                try:
                    float(s_val)
                except ValueError:
                    non_numeric_cols += 1

    unique_subjects = sorted(list(set(group_ids)))
    n_subjects = len(unique_subjects)

    if n_subjects != 252:
        sys.exit(f"PROBLEM: expected 252 unique subjects, got {n_subjects}")

    counts_per_subject = Counter(group_ids)
    reps_set = sorted(list(set(counts_per_subject.values())))
    if reps_set != [3]:
        sys.exit(f"PROBLEM: rows per subject not strictly [3]: got {reps_set}")

    class_counts = Counter(classes)
    pd_rows = class_counts.get(1, 0)
    healthy_rows = class_counts.get(0, 0)

    if pd_rows != 564 or healthy_rows != 192:
        sys.exit(f"PROBLEM: expected 564 PD rows and 192 healthy rows, got {pd_rows} and {healthy_rows}")

    # Subject-level disease status
    subj_status = {}
    for sid, cls in zip(group_ids, classes):
        subj_status[sid] = cls

    pd_subjects = sum(1 for c in subj_status.values() if c == 1)
    healthy_subjects = sum(1 for c in subj_status.values() if c == 0)

    if pd_subjects != 188 or healthy_subjects != 64:
        sys.exit(f"PROBLEM: expected 188 PD subjects and 64 healthy subjects, got {pd_subjects} and {healthy_subjects}")

    if missing_count != 0:
        sys.exit(f"PROBLEM: expected 0 missing values, got {missing_count}")

    print(f"rows {n_rows} · features {n_features} · subjects {n_subjects}")
    print(f"rows per subject: {reps_set}")
    print(f"class 1 (PD) {pd_rows} rows · class 0 (healthy) {healthy_rows} rows")
    print(f"subject-level: {pd_subjects} PD of {n_subjects} subjects")
    print("of those 753 predictors, 1 is gender (demographic) and 752 are voice measurements")
    print(f"missing values {missing_count} · non-numeric columns {non_numeric_cols}")

    check_record = {
        "dataset_id": "uci_470",
        "name": "Parkinson's Disease Classification",
        "source": "UCI Machine Learning Repository, dataset 470",
        "url": "https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification",
        "download_date": "2026-09-02",
        "downloader": "Aadya Singh",
        "file_path": "data/raw/parkinsons/pd_speech_features.csv",
        "n_rows": n_rows,
        "n_features": n_features,
        "n_subjects": n_subjects,
        "rows_per_subject": reps_set,
        "class_counts_rows": {
            "class_1_parkinsons": pd_rows,
            "class_0_healthy": healthy_rows
        },
        "class_counts_subjects": {
            "parkinsons": pd_subjects,
            "healthy": healthy_subjects
        },
        "n_missing_values": missing_count,
        "non_numeric_columns": non_numeric_cols,
        "group_key": "id"
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(check_record, f, indent=2)

    print(f"\nwrote {output_json.relative_to(get_repo_root())}")
    print("OK: arm B verified. 756 rows, 252 subjects, 3 rows each, 753 predictors, no gaps.")
    return check_record


def main() -> None:
    root = get_repo_root()
    raw_path = root / "data" / "raw" / "parkinsons" / "pd_speech_features.csv"
    output_json = root / "artifacts" / "clean" / "parkinsons" / "acquisition_check.json"
    verify_parkinsons(raw_path, output_json)


if __name__ == "__main__":
    main()
