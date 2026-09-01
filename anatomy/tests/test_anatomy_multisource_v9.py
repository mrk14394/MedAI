from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "anatomy/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from build_anatomy_multisource_v9 import (  # noqa: E402
    materialize,
    validate_graz_patient_isolation,
    validate_label,
)


class AnatomyMultisourceV9Tests(unittest.TestCase):
    def test_patient_leakage_is_rejected(self) -> None:
        records = [
            {"source": "grazpedwri-dx", "split": "train", "group_id": "12"},
            {"source": "grazpedwri-dx", "split": "test", "group_id": "12"},
        ]
        with self.assertRaisesRegex(ValueError, "patient leakage"):
            validate_graz_patient_isolation(records)

    def test_label_validation_accepts_empty_negative_and_rejects_bad_box(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            negative = root / "negative.txt"
            negative.write_text("", encoding="utf-8")
            self.assertEqual(validate_label(negative), 0)
            invalid = root / "invalid.txt"
            invalid.write_text("0 0.5 0.5 1.2 0.2\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside"):
                validate_label(invalid)

    def test_materialization_uses_hardlinks_and_excludes_test(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "output"
            for split in ("train", "valid"):
                (output / split / "images").mkdir(parents=True)
                (output / split / "labels").mkdir(parents=True)
            records = []
            for index, split in enumerate(("train", "valid", "test")):
                image = root / f"graz_{index:04d}_exam.png"
                label = root / f"graz_{index:04d}_exam.txt"
                image.write_bytes(b"synthetic-image")
                label.write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
                records.append(
                    {
                        "source": "grazpedwri-dx",
                        "split": split,
                        "group_id": str(index),
                        "image": image,
                        "label": label,
                        "instances": 1,
                        "sha256": "synthetic",
                    }
                )
            counts, manifest = materialize(records, output)
            self.assertEqual(counts["train_images"], 1)
            self.assertEqual(counts["valid_images"], 1)
            self.assertEqual(len(manifest), 2)
            self.assertEqual(len(list((output / "train/images").iterdir())), 1)
            self.assertFalse((output / "test").exists())


if __name__ == "__main__":
    unittest.main()
