from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from anatomy_v10_protocol import SOURCES, epoch_indices as old_indices
from anatomy_v11_protocol import (
    STRATA, EpochSampler, assert_observed, epoch_indices, sampling_summary, stratum, validate_training_rows,
)


def training_rows():
    rows = []
    for source, counts in zip(SOURCES, ((7, 2), (4, 11))):
        for instances, count in enumerate(counts):
            for i in range(count):
                rows.append({"source": source, "split": "train", "instances": instances,
                             "image": f"train/{source}_{instances}_{i}.png"})
    return rows


class V11SamplingTests(unittest.TestCase):
    def setUp(self):
        self.rows = training_rows()

    def test_four_exact_strata_and_repeat_bound(self):
        indices = epoch_indices(self.rows, "source_label", 40, 14394, 0)
        summary = assert_observed(indices, indices, self.rows, "source_label", 40)
        self.assertEqual(summary["stratum_counts"], {label: 10 for label in STRATA})
        self.assertEqual(summary["source_counts"], {source: 20 for source in SOURCES})
        self.assertEqual(summary["maximum_repeats_per_image"], 5)
        self.assertEqual(summary["unique_images_per_stratum"][f"{SOURCES[0]}:positive"], 2)

    def test_deterministic_but_different_epochs(self):
        a = epoch_indices(self.rows, "source_label", 40, 14394, 0)
        self.assertEqual(a, epoch_indices(self.rows, "source_label", 40, 14394, 0))
        self.assertNotEqual(a, epoch_indices(self.rows, "source_label", 40, 14394, 1))

    def test_control_preserves_original_natural_sampler(self):
        actual = epoch_indices(self.rows, "natural", 20, 14394, 0)
        self.assertEqual(actual, old_indices([row["source"] for row in self.rows], "natural", 20, 14394, 0))
        self.assertEqual(len(set(actual)), 20)

    def test_rejects_validation_and_test_rows(self):
        for split in ("valid", "test"):
            rows = [dict(row) for row in self.rows]
            rows[0]["split"] = split
            with self.assertRaisesRegex(ValueError, "training sources"):
                epoch_indices(rows, "source_label", 40, 1, 0)

    def test_rejects_bad_instances(self):
        for instances in (-1, 1.5, True, None, float("nan")):
            with self.assertRaisesRegex(ValueError, "instances"):
                stratum({**self.rows[0], "instances": instances})

    def test_rejects_missing_stratum(self):
        with self.assertRaisesRegex(ValueError, "all four"):
            validate_training_rows([row for row in self.rows if row["instances"] == 0])

    def test_rejects_duplicate_membership(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_training_rows(self.rows + [self.rows[0]])

    def test_rejects_invalid_budget_and_mode(self):
        for draws in (0, -4, 3, 6, 4.0, True):
            with self.assertRaises(ValueError):
                epoch_indices(self.rows, "source_label", draws, 1, 0)
        with self.assertRaises(ValueError):
            epoch_indices(self.rows, "balanced", 40, 1, 0)

    def test_actual_sequence_checked_not_just_counts(self):
        indices = epoch_indices(self.rows, "source_label", 40, 1, 0)
        self.assertEqual(Counter(indices), Counter(reversed(indices)))
        with self.assertRaisesRegex(ValueError, "actual image sequence"):
            assert_observed(indices, list(reversed(indices)), self.rows, "source_label", 40)

    def test_incomplete_draws_rejected(self):
        indices = epoch_indices(self.rows, "source_label", 40, 1, 0)
        with self.assertRaises(ValueError):
            assert_observed(indices, indices[:-1], self.rows, "source_label", 40)

    def test_out_of_bounds_index_rejected(self):
        for bad in (-1, len(self.rows), 0.5, True):
            with self.assertRaises(ValueError):
                sampling_summary(self.rows, [bad])

    def test_sampler_callbacks_reset_epoch(self):
        recorded = []
        sampler = EpochSampler(self.rows, "source_label", 40, 1,
                               lambda epoch, selected, rows: recorded.append((epoch, selected)))
        actual = [list(sampler), list(sampler)]
        self.assertEqual([row[0] for row in recorded], [0, 1])
        self.assertEqual(actual, [row[1] for row in recorded])

    @unittest.skipUnless(os.environ.get("MEDAI_LOADER_REGRESSION") == "1", "installed loader integration is opt-in")
    def test_real_loader_order_and_all_strata_across_two_epochs(self):
        from evaluate_anatomy_multisource_v9 import bootstrap_local_dependencies
        bootstrap_local_dependencies()
        import torch
        from ultralytics.data.build import InfiniteDataLoader
        planned = {}
        sampler = EpochSampler(self.rows, "source_label", 40, 14394,
                               lambda epoch, selected, rows: planned.update({epoch: selected}))
        loader = InfiniteDataLoader(torch.arange(len(self.rows)), batch_size=4, sampler=sampler, num_workers=0)
        for epoch in range(2):
            observed = [int(value) for batch in loader for value in batch]
            result = assert_observed(planned[epoch], observed, self.rows, "source_label", 40)
            self.assertEqual(result["stratum_counts"], {label: 10 for label in STRATA})


class V11RuntimeSafetyTests(unittest.TestCase):
    def setUp(self):
        import train_anatomy_v11_pilot as runtime
        self.runtime = runtime

    def test_v10_is_base_and_both_references_are_fixed(self):
        self.assertEqual(set(self.runtime.REFERENCE_ANCHORS), {"v9_reference", "v10_reference"})
        self.assertEqual(self.runtime.REFERENCE_ANCHORS["v10_reference"]["sha256"], self.runtime.BASE_SHA256)
        self.assertIn("anatomy_v10_balanced_pilot", str(self.runtime.BASE))
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.runtime.verify_references({})

    def test_reference_file_hash_mismatch_rejected(self):
        with patch.object(self.runtime, "file_sha256", return_value="changed"):
            with self.assertRaisesRegex(ValueError, "checkpoint changed"):
                self.runtime.verify_references(self.runtime.REFERENCE_ANCHORS)

    def test_resource_guard_checks_free_ram_and_ac(self):
        with patch("psutil.virtual_memory", return_value=SimpleNamespace(available=1024 * 2**20)):
            with self.assertRaisesRegex(RuntimeError, "available RAM"):
                self.runtime.resource_guard(4096)
        with patch("psutil.virtual_memory", return_value=SimpleNamespace(available=8192 * 2**20)), \
             patch("psutil.sensors_battery", return_value=SimpleNamespace(power_plugged=False)):
            with self.assertRaisesRegex(RuntimeError, "AC power"):
                self.runtime.resource_guard()

    def test_startup_rejects_existing_gpu_workload(self):
        with patch.object(self.runtime, "resource_guard") as guard, \
             patch.object(self.runtime.subprocess, "run", return_value=SimpleNamespace(stdout="123456789\n")):
            with self.assertRaisesRegex(RuntimeError, "active GPU"):
                self.runtime.startup_guard()
            guard.assert_called_once_with(4096)

    def test_startup_allows_idle_gpu(self):
        with patch.object(self.runtime, "resource_guard"), \
             patch.object(self.runtime.subprocess, "run", return_value=SimpleNamespace(stdout="")):
            self.runtime.startup_guard()

    def test_frozen_implementation_includes_sampler_and_shared_layout(self):
        with patch.object(self.runtime, "file_sha256", return_value="fixture"):
            files = self.runtime.code_hashes()
        self.assertIn("anatomy_v11_protocol.py", files)
        self.assertIn("anatomy_v10_protocol.py", files)
        self.assertIn("shared/training_run_layout.py", files)

    def test_changed_protocol_rejected_before_weights_or_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            experiment = root / "fixture"
            (experiment / "config").mkdir(parents=True)
            (experiment / "provenance").mkdir()
            (experiment / "config/protocol.json").write_text('{"batch":999}')
            (experiment / "provenance/protocol_integrity.json").write_text('{"sha256":"old"}')
            with patch.object(self.runtime, "FAMILY", root), \
                 patch.object(self.runtime, "verify_references") as verify:
                with self.assertRaisesRegex(ValueError, "frozen protocol changed"):
                    self.runtime.load_protocol(experiment)
                verify.assert_not_called()


if __name__ == "__main__":
    unittest.main()
