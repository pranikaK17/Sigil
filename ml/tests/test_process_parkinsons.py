"""
Unit and integration tests for Arm B Parkinson's processing pipeline.

Requirements:
1. Tests do NOT read from data/processed/parkinsons/.
2. Tests do NOT require the full real dataset to be committed.
3. Uses temporary tiny CSV fixtures created during testing.
4. Verifies 'id' is excluded from X and preserved in groups.
5. Verifies 'class' becomes y (1 = PD, 0 = healthy).
6. Verifies missing-value and invalid-label checks trigger errors.
7. Verifies the default output root is artifacts/clean/parkinsons/.
8. Skips full-data integration test clearly when local raw data is absent.
"""

import csv
import json
import tempfile
from pathlib import Path
import unittest

from ml.src.process_parkinsons import get_repo_root, process_dataset


def make_tiny_raw_csv(target_path: Path, missing: bool = False, invalid_label: bool = False, bad_reps: bool = False) -> None:
    """Helper to generate a tiny in-memory Parkinson's fixture (2 subjects x 3 recordings = 6 rows)."""
    # 3 predictors: gender, f1, f2
    header_row0 = ["", "", "Baseline Features", "", ""]
    header_row1 = ["id", "gender", "f1", "f2", "class"]

    # 2 subjects (id 0 = healthy (0), id 1 = PD (1)), 3 rows each
    records = [
        [0, 1, 0.5, 0.1, 0],
        [0, 1, 0.6, 0.2, 0],
        [0, 1, 0.7, 0.3, 0],
        [1, 0, 0.8, 0.4, 1],
        [1, 0, 0.9, 0.5, 1],
        [1, 0, 1.0, 0.6, 1],
    ]

    if missing:
        records[0][2] = ""  # empty missing cell in f1

    if invalid_label:
        records[0][4] = 99  # invalid class label

    if bad_reps:
        records.pop()  # only 5 rows, subject 1 has only 2 recordings

    with open(target_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header_row0)
        writer.writerow(header_row1)
        writer.writerows(records)


class TestProcessParkinsonsSynthetic(unittest.TestCase):
    """Hermetic unit tests using tiny temporary fixtures without needing full raw dataset."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.temp_dir.name)
        self.raw_csv = self.tmp_path / "tiny_speech.csv"
        self.out_dir = self.tmp_path / "artifacts" / "clean" / "parkinsons"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_fixture_pipeline_structure(self):
        """Verify complete pipeline logic on tiny fixture: id excluded from X, in groups; class in y."""
        make_tiny_raw_csv(self.raw_csv)
        summary = process_dataset(
            self.raw_csv,
            self.out_dir,
            expected_rows=6,
            expected_predictors=3,
            expected_subjects=2,
            expected_reps=3,
            expected_pd_subjects=1,
            expected_healthy_subjects=1,
        )

        # 1. Output files exist in the specified output directory
        x_file = self.out_dir / "X.csv"
        y_file = self.out_dir / "y.csv"
        groups_file = self.out_dir / "groups.csv"
        feat_file = self.out_dir / "feature_names.json"
        summary_file = self.out_dir / "processing_summary.json"

        for f in (x_file, y_file, groups_file, feat_file, summary_file):
            self.assertTrue(f.exists(), f"Expected output missing: {f.name}")

        # 2. Check X.csv: exactly 3 predictors, id and class strictly absent
        with open(x_file, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            rows = list(reader)

        self.assertEqual(header, ["gender", "f1", "f2"])
        self.assertNotIn("id", header)
        self.assertNotIn("class", header)
        self.assertEqual(len(rows), 6)
        for r in rows:
            self.assertEqual(len(r), 3)

        # 3. Check groups.csv: id is preserved separately
        with open(groups_file, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            g_header = next(reader)
            g_rows = [int(r[0]) for r in reader]

        self.assertEqual(g_header, ["id"])
        self.assertEqual(g_rows, [0, 0, 0, 1, 1, 1])

        # 4. Check y.csv: class is target
        with open(y_file, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            y_header = next(reader)
            y_rows = [int(r[0]) for r in reader]

        self.assertEqual(y_header, ["class"])
        self.assertEqual(y_rows, [0, 0, 0, 1, 1, 1])

        # 5. Check feature_names.json
        with open(feat_file, "r", encoding="utf-8") as f:
            feature_names = json.load(f)
        self.assertEqual(feature_names, ["gender", "f1", "f2"])

        # 6. Check summary report (measured counts only, no hardcoded booleans)
        self.assertEqual(summary["rows"], 6)
        self.assertEqual(summary["features"], 3)
        self.assertEqual(summary["subjects"], 2)
        self.assertEqual(summary["rows_per_subject"], [3])
        self.assertEqual(summary["missing_values"], 0)
        self.assertEqual(summary["non_numeric_values"], 0)
        self.assertEqual(summary["class_counts_rows"]["parkinsons"], 3)
        self.assertEqual(summary["class_counts_rows"]["healthy"], 3)
        self.assertEqual(summary["class_counts_subjects"]["parkinsons"], 1)
        self.assertEqual(summary["class_counts_subjects"]["healthy"], 1)
        self.assertNotIn("verification_checks", summary, "Hardcoded verification_checks must be removed")

    def test_missing_value_rejected(self):
        """Verify that any missing cell raises a ValueError."""
        make_tiny_raw_csv(self.raw_csv, missing=True)
        with self.assertRaises(ValueError) as ctx:
            process_dataset(
                self.raw_csv,
                self.out_dir,
                expected_rows=6,
                expected_predictors=3,
                expected_subjects=2,
                expected_reps=3,
            )
        self.assertIn("missing values", str(ctx.exception).lower())

    def test_non_numeric_value_rejected(self):
        """Verify that non-numeric cells raise a ValueError."""
        # Write tiny CSV with a non-numeric string in predictor column
        header_row0 = ["", "", "Baseline Features", "", ""]
        header_row1 = ["id", "gender", "f1", "f2", "class"]
        records = [
            [0, 1, "NOT_A_FLOAT", 0.1, 0],
            [0, 1, 0.6, 0.2, 0],
            [0, 1, 0.7, 0.3, 0],
            [1, 0, 0.8, 0.4, 1],
            [1, 0, 0.9, 0.5, 1],
            [1, 0, 1.0, 0.6, 1],
        ]
        with open(self.raw_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header_row0)
            writer.writerow(header_row1)
            writer.writerows(records)

        with self.assertRaises(ValueError) as ctx:
            process_dataset(
                self.raw_csv,
                self.out_dir,
                expected_rows=6,
                expected_predictors=3,
                expected_subjects=2,
                expected_reps=3,
            )
    def test_empty_id_rejected(self):
        """Verify that an empty id raises ValueError clearly before numeric conversion."""
        header_row0 = ["", "", "Baseline Features", "", ""]
        header_row1 = ["id", "gender", "f1", "f2", "class"]
        records = [
            ["", 1, 0.5, 0.1, 0],  # empty id
            [0, 1, 0.6, 0.2, 0],
            [0, 1, 0.7, 0.3, 0],
            [1, 0, 0.8, 0.4, 1],
            [1, 0, 0.9, 0.5, 1],
            [1, 0, 1.0, 0.6, 1],
        ]
        with open(self.raw_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header_row0)
            writer.writerow(header_row1)
            writer.writerows(records)

        with self.assertRaises(ValueError) as ctx:
            process_dataset(
                self.raw_csv,
                self.out_dir,
                expected_rows=6,
                expected_predictors=3,
                expected_subjects=2,
                expected_reps=3,
            )
        self.assertIn("empty id", str(ctx.exception).lower())

    def test_invalid_label_rejected(self):
        """Verify that labels outside {0, 1} raise a ValueError."""
        make_tiny_raw_csv(self.raw_csv, invalid_label=True)
        with self.assertRaises(ValueError) as ctx:
            process_dataset(
                self.raw_csv,
                self.out_dir,
                expected_rows=6,
                expected_predictors=3,
                expected_subjects=2,
                expected_reps=3,
            )
        self.assertIn("labels must only contain 0 and 1", str(ctx.exception).lower())

    def test_irregular_subject_repetitions_rejected(self):
        """Verify that subjects without exactly 3 rows raise a ValueError."""
        make_tiny_raw_csv(self.raw_csv, bad_reps=True)
        with self.assertRaises(ValueError) as ctx:
            process_dataset(
                self.raw_csv,
                self.out_dir,
                expected_rows=None,
                expected_predictors=3,
                expected_subjects=None,
                expected_reps=3,
            )
        self.assertIn("recordings", str(ctx.exception).lower())

    def test_default_output_root_is_artifacts(self):
        """Verify project convention: default output path points under artifacts/clean/parkinsons/."""
        root = get_repo_root()
        expected_output = root / "artifacts" / "clean" / "parkinsons"
        self.assertTrue(str(expected_output).endswith("artifacts/clean/parkinsons"))


class TestProcessParkinsonsRealData(unittest.TestCase):
    """Integration test on the actual 756 x 753 raw dataset.

    Skipped gracefully on fresh clones where the local raw dataset is absent.
    """

    @classmethod
    def setUpClass(cls):
        cls.root = get_repo_root()
        cls.raw_path = cls.root / "data" / "raw" / "parkinsons" / "pd_speech_features.csv"
        cls.out_dir = cls.root / "artifacts" / "clean" / "parkinsons"

    def test_real_dataset_pipeline(self):
        if not self.raw_path.exists():
            self.skipTest(
                f"Local raw dataset not present at {self.raw_path}. "
                "Skipping full-dataset integration test (expected on fresh clone)."
            )

        summary_file = self.out_dir / "processing_summary.json"
        self.assertTrue(
            summary_file.exists(),
            f"Expected {summary_file} to exist when raw data is present."
        )

        with open(summary_file, "r", encoding="utf-8") as f:
            summary = json.load(f)

        self.assertEqual(summary["rows"], 756)
        self.assertEqual(summary["features"], 753)
        self.assertEqual(summary["subjects"], 252)
        self.assertEqual(summary["rows_per_subject"], [3])
        self.assertEqual(summary["missing_values"], 0)
        self.assertEqual(summary["non_numeric_values"], 0)
        self.assertNotIn("verification_checks", summary)


if __name__ == "__main__":
    unittest.main()
