"""
Arm B -- Parkinson's Disease Dataset Processing.

    python ml/src/process_parkinsons.py

Reads the raw verified dataset at data/raw/parkinsons/pd_speech_features.csv,
validates all project conventions and constraints, and produces approved
clean outputs under artifacts/clean/parkinsons/.

Key invariants enforced:
  - Raw CSV left completely unmodified.
  - Decorative header (row 0) skipped; real column names read from row 1.
  - 'id' excluded from X and preserved as groups.csv / groups.json.
  - 'class' extracted as target binary label y (1 = Parkinson's, 0 = healthy).
  - Exact counts confirmed: 756 rows, 252 subjects, 3 rows/subject,
    753 predictors, 0 missing values.
  - No model training or row-level splits performed.
"""

import csv
import json
import os
from collections import Counter
from pathlib import Path


def get_repo_root() -> Path:
    # Anchor to the project root directory
    return Path(__file__).resolve().parent.parent.parent


def process_dataset(
    raw_path: Path,
    output_dir: Path,
    expected_rows: int | None = 756,
    expected_predictors: int | None = 753,
    expected_subjects: int | None = 252,
    expected_reps: int | None = 3,
    expected_pd_subjects: int | None = 188,
    expected_healthy_subjects: int | None = 64,
) -> dict:
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at {raw_path}.\n"
            "Ensure data/raw/parkinsons/pd_speech_features.csv is present."
        )

    print(f"Reading raw dataset from: {raw_path}")

    with open(raw_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        # Row 0 is the decorative feature-group header (e.g., ',,Baseline Features...')
        decorative_row = next(reader)
        # Row 1 contains actual column names
        header = next(reader)
        rows = list(reader)

    # 1. Dimension and structural checks
    n_rows = len(rows)
    n_total_cols = len(header)
    print(f"Raw CSV loaded: {n_rows} rows, {n_total_cols} columns (including id and class).")

    if expected_rows is not None and n_rows != expected_rows:
        raise ValueError(f"Expected {expected_rows} rows, but found {n_rows}")

    if header[0] != "id":
        raise ValueError(f"Expected first column to be 'id', but got '{header[0]}'")

    if header[-1] != "class":
        raise ValueError(f"Expected last column to be 'class', but got '{header[-1]}'")

    # Predictors: columns 1 to end-1 (excluding id at index 0 and class at index -1)
    feature_names = header[1:-1]
    n_predictors = len(feature_names)
    print(f"Isolated {n_predictors} predictors (excluding subject 'id' and target 'class').")

    if expected_predictors is not None and n_predictors != expected_predictors:
        raise ValueError(f"Expected {expected_predictors} predictors, but found {n_predictors}")

    # 2. Extract and validate records
    X_rows = []
    y_values = []
    group_ids = []
    missing_cells = 0
    non_numeric_cells = 0

    for idx, r in enumerate(rows):
        if len(r) != n_total_cols:
            raise ValueError(f"Row {idx} has {len(r)} columns, expected {n_total_cols}")

        raw_id = r[0].strip() if r[0] is not None else ""
        raw_class = r[-1].strip() if r[-1] is not None else ""

        if raw_id == "":
            missing_cells += 1
            raise ValueError(f"Row {idx}: empty id encountered before numeric conversion")

        if raw_class == "":
            missing_cells += 1
            raise ValueError(f"Row {idx}: empty class label encountered before numeric conversion")

        try:
            subject_id = int(raw_id)
        except ValueError:
            raise ValueError(f"Row {idx}: invalid subject id '{raw_id}' (must be integer)")

        try:
            target_label = int(raw_class)
        except ValueError:
            raise ValueError(f"Row {idx}: invalid target label '{raw_class}' (must be integer 0 or 1)")

        predictor_row = []
        for val in r[1:-1]:
            s_val = val.strip()
            if s_val == "":
                missing_cells += 1
                predictor_row.append(float("nan"))
            else:
                try:
                    predictor_row.append(float(s_val))
                except ValueError:
                    non_numeric_cells += 1
                    predictor_row.append(float("nan"))

        X_rows.append(predictor_row)
        y_values.append(target_label)
        group_ids.append(subject_id)

    # 3. Validation assertions
    unique_subjects = sorted(list(set(group_ids)))
    n_unique_subjects = len(unique_subjects)
    print(f"Found {n_unique_subjects} unique subjects.")

    if expected_subjects is not None and n_unique_subjects != expected_subjects:
        raise ValueError(f"Expected {expected_subjects} unique subjects, found {n_unique_subjects}")

    subject_counts = Counter(group_ids)
    rows_per_subject = sorted(list(set(subject_counts.values())))

    if expected_reps is not None:
        non_matching_subjects = {s: c for s, c in subject_counts.items() if c != expected_reps}
        if non_matching_subjects:
            raise ValueError(f"Found subjects without exactly {expected_reps} recordings: {non_matching_subjects}")
        print(f"Confirmed: every subject has exactly {expected_reps} recordings.")

    if missing_cells != 0:
        raise ValueError(f"Found {missing_cells} missing values. Expected 0.")
    print("Confirmed: 0 missing values across all cells.")

    if non_numeric_cells != 0:
        raise ValueError(f"Found {non_numeric_cells} non-numeric values. Expected 0.")

    label_counts = Counter(y_values)
    invalid_labels = set(label_counts.keys()) - {0, 1}
    if invalid_labels or not label_counts:
        raise ValueError(f"Labels must only contain 0 and 1, found invalid: {invalid_labels}")

    n_pd_rows = label_counts.get(1, 0)
    n_healthy_rows = label_counts.get(0, 0)
    print(f"Class distribution (rows): {n_pd_rows} Parkinson's (1), {n_healthy_rows} Healthy (0)")

    # Subject-level disease counts
    subject_to_class = {}
    for sid, lbl in zip(group_ids, y_values):
        if sid in subject_to_class and subject_to_class[sid] != lbl:
            raise ValueError(f"Subject {sid} has conflicting class labels across recordings!")
        subject_to_class[sid] = lbl

    pd_subjects = sum(1 for lbl in subject_to_class.values() if lbl == 1)
    healthy_subjects = sum(1 for lbl in subject_to_class.values() if lbl == 0)
    print(f"Subject-level distribution: {pd_subjects} PD subjects, {healthy_subjects} Healthy subjects.")

    if expected_pd_subjects is not None and expected_healthy_subjects is not None:
        if pd_subjects != expected_pd_subjects or healthy_subjects != expected_healthy_subjects:
            raise ValueError(
                f"Expected {expected_pd_subjects} PD subjects and {expected_healthy_subjects} Healthy subjects, got {pd_subjects} and {healthy_subjects}"
            )

    # 4. Save processed outputs exclusively under artifacts/clean/parkinsons/
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save X.csv
    x_csv_path = output_dir / "X.csv"
    with open(x_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(feature_names)
        writer.writerows(X_rows)
    print(f"Saved: {x_csv_path} (shape: {n_rows} x {n_predictors})")

    # Save y.csv
    y_csv_path = output_dir / "y.csv"
    with open(y_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["class"])
        for lbl in y_values:
            writer.writerow([lbl])
    print(f"Saved: {y_csv_path} (rows: {n_rows})")

    # Save groups.csv
    groups_csv_path = output_dir / "groups.csv"
    with open(groups_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id"])
        for sid in group_ids:
            writer.writerow([sid])
    print(f"Saved: {groups_csv_path} (rows: {n_rows}, unique subjects: {n_unique_subjects})")

    # Save feature_names.json
    feat_json_path = output_dir / "feature_names.json"
    with open(feat_json_path, "w", encoding="utf-8") as f:
        json.dump(feature_names, f, indent=2)

    # Save groups.json
    groups_json_path = output_dir / "groups.json"
    with open(groups_json_path, "w", encoding="utf-8") as f:
        json.dump(group_ids, f)

    # 5. Build summary report (actual measured values only, no hardcoded boolean checks)
    summary = {
        "dataset": "UCI 470 Parkinson's Disease Classification",
        "raw_source_file": "data/raw/parkinsons/pd_speech_features.csv",
        "rows": n_rows,
        "features": n_predictors,
        "subjects": n_unique_subjects,
        "rows_per_subject": rows_per_subject,
        "class_counts_rows": {
            "parkinsons": n_pd_rows,
            "healthy": n_healthy_rows
        },
        "class_counts_subjects": {
            "parkinsons": pd_subjects,
            "healthy": healthy_subjects
        },
        "missing_values": missing_cells,
        "non_numeric_values": non_numeric_cells,
        "target_column": "class",
        "target_encoding": {"1": "Parkinson's", "0": "healthy"},
        "group_key": "id"
    }

    summary_path = output_dir / "processing_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)


    print(f"Saved processing summary to {summary_path}")
    print("\nOK: Arm B Parkinson's data successfully processed and verified.")
    return summary


def main() -> None:
    root = get_repo_root()
    raw_csv = root / "data" / "raw" / "parkinsons" / "pd_speech_features.csv"
    output_dir = root / "artifacts" / "clean" / "parkinsons"

    process_dataset(raw_csv, output_dir)


if __name__ == "__main__":
    main()
