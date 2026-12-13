from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from anatomy_v10_protocol import (
    SOURCES, EpochSampler, development_index, epoch_indices, group_selection, safe_member,
    selection_key, write_review_queue,
)


def cases(positive_score=0.8, negative_score=0.02):
    return [
        {"image": "valid_positive.png", "ground_truth": [(0, 0, 10, 10)], "predictions": [(0, 0, 10, 10, positive_score)]},
        {"image": "valid_negative.png", "ground_truth": [], "predictions": [(0, 0, 10, 10, negative_score)]},
    ]


class V10ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.rows = []
        for split in ("train", "valid"):
            for kind in ("images", "labels"):
                (self.root / split / kind).mkdir(parents=True)
            for source in SOURCES:
                name = source + "_" + split
                image = self.root / split / "images" / (name + ".png")
                image.write_bytes(name.encode())
                label = self.root / split / "labels" / (name + ".txt")
                label.write_text("0 0.5 0.5 0.2 0.2\n")
                self.rows.append({"source": source, "source_split": split,
                                  "destination_image": image.relative_to(self.root).as_posix(),
                                  "destination_label": label.relative_to(self.root).as_posix(),
                                  "instances": 1, "group_id": split if source == SOURCES[1] else None,
                                  "sha256": hashlib.sha256(name.encode()).hexdigest()})
        audit = {"graz_patient_audit": {"cross_split_patients": 0},
                 "exact_content_audit": {"status": "passed", "cross_split_hashes": 0},
                 "test_policy": {"materialized_in_candidate": False},
                 "source_counts": {f"{source}:{split}": 1 for source in SOURCES for split in ("train", "valid")},
                 "hard_limitations": ["fixture"]}
        (self.root / "build_audit.json").write_text(json.dumps(audit))
        self.write_rows()
        self.detection = {source: {"precision": 0.9, "recall": 0.9, "mAP50": 0.9, "mAP50_95": 0.6} for source in SOURCES}

    def write_rows(self):
        (self.root / "source_manifest.jsonl").write_text("\n".join(json.dumps(row) for row in self.rows))

    def tearDown(self):
        self.tmp.cleanup()

    def test_index_binds_images_and_labels_without_test(self):
        records, audit = development_index(self.root)
        self.assertEqual(len(records), 4)
        self.assertTrue(audit["image_content_verified"])
        self.assertFalse(audit["test_data_opened"])
        self.assertTrue(all(len(row["label_sha256"]) == 64 for row in records))

    def test_rejects_test_membership(self):
        self.rows[0]["source_split"] = "test"
        self.write_rows()
        with self.assertRaises(ValueError):
            development_index(self.root)

    def test_rejects_changed_image(self):
        (self.root / self.rows[0]["destination_image"]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "image changed"):
            development_index(self.root)

    def test_rejects_duplicate_membership(self):
        self.rows.append(self.rows[0])
        self.write_rows()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            development_index(self.root)

    def test_rejects_actual_patient_overlap(self):
        for row in self.rows:
            if row["source"] == SOURCES[1]:
                row["group_id"] = "same_patient"
        self.write_rows()
        with self.assertRaisesRegex(ValueError, "leakage"):
            development_index(self.root)

    def test_rejects_invalid_label(self):
        for raw in ("0.5 0.5 0.5 0.2 0.2", "0 nan 0.5 0.2 0.2", "0 0.5 0.5 0 0.2"):
            (self.root / self.rows[0]["destination_label"]).write_text(raw)
            with self.assertRaises(ValueError):
                development_index(self.root)

    def test_rejects_path_escape(self):
        for relative in ("../test/images/a.png", "valid/images/a.png", "train/images/../../../a.png"):
            with self.assertRaises(ValueError):
                safe_member(self.root, relative, "train", "images")

    def test_balanced_draws_exact_and_reproducible(self):
        sources = [SOURCES[0]] * 2 + [SOURCES[1]] * 8
        indices = epoch_indices(sources, "balanced", 40, 42, 0)
        self.assertEqual(Counter(sources[i] for i in indices), {source: 20 for source in SOURCES})
        self.assertEqual(indices, epoch_indices(sources, "balanced", 40, 42, 0))
        self.assertNotEqual(indices, epoch_indices(sources, "balanced", 40, 42, 1))
        self.assertTrue(all(0 <= index < 10 for index in indices))

    def test_natural_draws_not_rebalanced(self):
        sources = [SOURCES[0]] * 2 + [SOURCES[1]] * 8
        indices = epoch_indices(sources, "natural", 10, 42, 0)
        self.assertEqual(len(set(indices)), 10)
        self.assertEqual(Counter(sources[i] for i in indices), {SOURCES[0]: 2, SOURCES[1]: 8})

    def test_invalid_sampling_rejected(self):
        for mode, draws in (("balanced", 3), ("bad", 4), ("natural", 0)):
            with self.assertRaises(ValueError):
                epoch_indices(list(SOURCES), mode, draws, 42, 0)
        with self.assertRaises(ValueError):
            epoch_indices([SOURCES[0]], "balanced", 4, 42, 0)

    @unittest.skipUnless(os.environ.get("MEDAI_LOADER_REGRESSION") == "1", "installed loader integration is opt-in")
    def test_real_infinite_loader_preserves_two_sampled_epochs(self):
        from evaluate_anatomy_multisource_v9 import bootstrap_local_dependencies
        bootstrap_local_dependencies()
        import torch
        from ultralytics.data.build import InfiniteDataLoader
        sources = [SOURCES[0]] * 2 + [SOURCES[1]] * 8
        observed = []
        sampler = EpochSampler(sources, "balanced", 8, 42, lambda epoch, selected, _: observed.append((epoch, selected)))
        loader = InfiniteDataLoader(torch.arange(10), batch_size=2, sampler=sampler, num_workers=0)
        epochs = [[int(value) for batch in loader for value in batch] for _ in range(2)]
        self.assertEqual(len(loader), 4)
        self.assertEqual([row[0] for row in observed], [0, 1])
        self.assertEqual(epochs, [row[1] for row in observed])
        self.assertTrue(all(Counter(sources[i] for i in values) == {source: 4 for source in SOURCES} for values in epochs))

    def test_nonfinite_predictions_rejected(self):
        grouped = {source: cases() for source in SOURCES}
        grouped[SOURCES[0]][0]["predictions"] = [(0, 0, 10, 10, float("nan"))]
        with self.assertRaises(ValueError):
            group_selection(grouped, self.detection)

    def test_global_threshold_never_uses_source_oracle(self):
        # Frac positives require <= .10; GRAZ negatives require > .10.
        grouped = {SOURCES[0]: cases(0.10, 0.02), SOURCES[1]: cases(0.80, 0.10)}
        report = group_selection(grouped, self.detection)
        self.assertFalse(report["selected"]["all_gates_passed"])
        for row in report["threshold_sweep"]:
            self.assertEqual({group["operating_point"]["threshold"] for group in row["groups"].values()}, {row["threshold"]})

    def test_all_eight_gates_required(self):
        grouped = {source: cases() for source in SOURCES}
        self.assertTrue(group_selection(grouped, self.detection)["selected"]["all_gates_passed"])
        self.detection[SOURCES[1]]["mAP50_95"] = 0.1
        report = group_selection(grouped, self.detection)
        self.assertFalse(report["selected"]["all_gates_passed"])
        self.assertFalse(report["clinical_approval"])
        self.assertTrue(report["independent_test_required"])

    def test_missing_group_or_stratum_rejected(self):
        with self.assertRaises(ValueError):
            group_selection({SOURCES[0]: cases()}, self.detection)
        with self.assertRaises(ValueError):
            group_selection({source: cases()[:1] for source in SOURCES}, self.detection)

    def test_selection_keeps_primary_score_priority(self):
        a = {"selected": {"minimum_gate_ratio": 0.9, "macro_balanced_accuracy": 1.0, "threshold": 0.1}}
        b = {"selected": {"minimum_gate_ratio": 0.90000001, "macro_balanced_accuracy": 0.5, "threshold": 0.1}}
        self.assertGreater(selection_key(b), selection_key(a))

    def test_review_queue_cannot_be_mistaken_for_training(self):
        grouped = {source: cases(0.01, 0.9) for source in SOURCES}
        report = group_selection(grouped, self.detection)
        output = self.root / "review.csv"
        write_review_queue(grouped, report, output)
        import csv
        with output.open(encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        self.assertTrue(all(row["split"] == "valid" and row["eligible_for_training"] == "False" for row in rows))


if __name__ == "__main__":
    unittest.main()
