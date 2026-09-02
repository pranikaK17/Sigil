"""
Unit tests for Arm B Parkinson's processed dataset outputs.

Verifies that:
1. 'id' is strictly absent from X and present in groups.
2. 'class' is strictly absent from X and present in y.
3. Dimensions match exactly: 756 rows, 753 predictors.
4. 252 unique subjects, each having exactly 3 recordings.
5. Exactly 564 PD rows (1) and 192 healthy rows (0).
6. 0 missing or NaN values across all outputs.
7. Feature order in feature_names.json exactly matches columns in X.csv.
"""

import csv
import json
from collections import Counter
from pathlib import Path
import unittest


def get_repo_root() -> Path:
    current = Path(__file__).resolve()
    for parent in [current] + list(current.parents):
        if (parent / ".git").exists() or (parent / "docs").exists():
            return parent
    return Path.cwd()


class TestProcessParkinsons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = get_repo_root()
        cls.proc_dir = cls.root / "data" / "processed" / "parkinsons"
        cls.x_csv = cls.proc_dir / "X.csv"
        cls.y_csv = cls.proc_dir / "y.csv"
        cls.groups_csv = cls.proc_dir / "groups.csv"
        cls.feature_names_json = cls.proc_dir / "feature_names.json"
        cls.summary_json = cls.proc_dir / "processing_summary.json"

        # Read X.csv
        with open(cls.x_csv, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            cls.x_header = next(reader)
            cls.x_rows = list(reader)

        # Read y.csv
        with open(cls.y_csv, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            cls.y_header = next(reader)
            cls.y_rows = [r[0] for r in reader]

        # Read groups.csv
        with open(cls.groups_csv, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            cls.groups_header = next(reader)
            cls.groups_rows = [r[0] for r in reader]

        # Read feature names
        with open(cls.feature_names_json, "r", encoding="utf-8") as f:
            cls.feature_names = json.load(f)

    def test_id_absent_from_x(self):
        """Rule 5: 'id' must NOT be in X because it is a person identifier."""
        self.assertNotIn("id", self.x_header)
        for row in self.x_header:
            self.assertNotEqual(row.lower(), "id")

    def test_class_absent_from_x(self):
        """Target label 'class' must NOT be in X."""
        self.assertNotIn("class", self.x_header)

    def test_id_present_in_groups(self):
        """Rule 6: 'id' must be preserved separately in groups.csv."""
        self.assertEqual(self.groups_header, ["id"])
        self.assertEqual(len(self.groups_rows), 756)

    def test_dimensions(self):
        """Check: 756 rows and 753 predictors."""
        self.assertEqual(len(self.x_rows), 756)
        self.assertEqual(len(self.x_header), 753)
        self.assertEqual(len(self.feature_names), 753)
        self.assertEqual(len(self.y_rows), 756)
        self.assertEqual(len(self.groups_rows), 756)

        for idx, row in enumerate(self.x_rows):
            self.assertEqual(len(row), 753, f"Row {idx} has {len(row)} columns, expected 753")

    def test_feature_names_and_order(self):
        """Rule 7: Feature names and order must match between json and X.csv."""
        self.assertEqual(self.x_header, self.feature_names)
        self.assertEqual(self.x_header[0], "gender")
        self.assertEqual(self.x_header[1], "PPE")

    def test_subject_consistency(self):
        """Check: 252 subjects, each with exactly 3 recordings."""
        subject_counts = Counter(self.groups_rows)
        self.assertEqual(len(subject_counts), 252)
        for sid, count in subject_counts.items():
            self.assertEqual(count, 3, f"Subject {sid} has {count} rows, expected 3")

    def test_label_integrity(self):
        """Rule 4: y has 1 = Parkinson's (564 rows) and 0 = healthy (192 rows)."""
        self.assertEqual(self.y_header, ["class"])
        int_labels = [int(lbl) for lbl in self.y_rows]
        self.assertEqual(set(int_labels), {0, 1})
        counts = Counter(int_labels)
        self.assertEqual(counts[1], 564)
        self.assertEqual(counts[0], 192)

    def test_no_missing_values(self):
        """Check: 0 missing or empty values anywhere."""
        for r_idx, row in enumerate(self.x_rows):
            for c_idx, val in enumerate(row):
                self.assertNotEqual(val.strip(), "", f"Missing value in X row {r_idx}, col {c_idx}")
                float(val)

        for val in self.y_rows:
            self.assertNotEqual(val.strip(), "")

        for val in self.groups_rows:
            self.assertNotEqual(val.strip(), "")

    def test_summary_report_consistency(self):
        """Check: processing summary records correct verification checks."""
        self.assertTrue(self.summary_json.exists())
        with open(self.summary_json, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data["rows"], 756)
        self.assertEqual(data["predictors"], 753)
        self.assertEqual(data["unique_subjects"], 252)
        self.assertEqual(data["recordings_per_subject"], 3)
        self.assertEqual(data["missing_values"], 0)
        self.assertFalse(data["id_in_X"])
        self.assertTrue(data["id_in_groups"])


if __name__ == "__main__":
    unittest.main()
