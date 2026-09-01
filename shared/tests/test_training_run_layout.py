from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from shared.training_run_layout import (
    begin_run_manifest,
    finish_run_manifest,
    prepare_run_directory,
)


class TrainingRunLayoutTests(unittest.TestCase):
    def test_layout_is_structured_and_non_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run_dir = prepare_run_directory(
                root,
                module="anatomy",
                task="detection",
                dataset="grazpedwri-dx",
                run_name="pilot",
                timestamp="20260901T000000Z",
            )
            for name in (
                "config",
                "provenance",
                "metrics",
                "figures",
                "checkpoints",
                "logs",
                "evaluation",
                "trainer",
            ):
                self.assertTrue((run_dir / name).is_dir())
            with self.assertRaises(FileExistsError):
                prepare_run_directory(
                    root,
                    module="anatomy",
                    task="detection",
                    dataset="grazpedwri-dx",
                    run_name="pilot",
                    timestamp="20260901T000000Z",
                )

    def test_completed_ultralytics_run_is_organized(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = prepare_run_directory(
                Path(directory),
                module="anatomy",
                task="detection",
                dataset="fracatlas-v8-context",
                run_name="unit",
                timestamp="20260901T000001Z",
            )
            trainer = run_dir / "trainer"
            (trainer / "weights").mkdir()
            (trainer / "weights" / "best.pt").write_bytes(b"weights")
            (trainer / "results.csv").write_text("epoch,loss\n0,1.0\n", encoding="utf-8")
            (trainer / "results.png").write_bytes(b"plot")
            (trainer / "args.yaml").write_text("epochs: 1\n", encoding="utf-8")
            manifest = begin_run_manifest(
                run_dir,
                module="anatomy",
                task="detection",
                dataset="fracatlas-v8-context",
                model="yolo11s",
                parameters={"epochs": 1},
                references=["https://doi.org/10.1038/s41597-023-02432-4"],
            )
            finish_run_manifest(run_dir, manifest, status="completed", organize=True)
            self.assertTrue((run_dir / "checkpoints" / "best.pt").is_file())
            self.assertTrue((run_dir / "metrics" / "epoch_metrics.csv").is_file())
            self.assertTrue((run_dir / "figures" / "results.png").is_file())
            self.assertTrue((run_dir / "config" / "ultralytics_args.yaml").is_file())
            saved = json.loads(
                (run_dir / "provenance" / "run_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(saved["status"], "completed")
            self.assertIn("checkpoints/best.pt", saved["artifact_index"]["checkpoints"])


if __name__ == "__main__":
    unittest.main()
