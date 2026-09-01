from __future__ import annotations

import csv
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "anatomy/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from mura_v11_zip import CSV_PATHS, audit_archive  # noqa: E402
from train_mura_v11_zip import binary_metrics  # noqa: E402


def csv_payload(rows: list[list[object]]) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def write_synthetic_mura(
    path: Path,
    *,
    valid_patient: str = "patient00002",
    train_label: int = 1,
    unsafe: bool = False,
) -> None:
    train_study = "MURA-v1.1/train/XR_WRIST/patient00001/study1_positive/"
    valid_study = f"MURA-v1.1/valid/XR_HAND/{valid_patient}/study1_negative/"
    train_image = f"{train_study}image1.png"
    valid_image = f"{valid_study}image1.png"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(train_image, b"png")
        archive.writestr(valid_image, b"png")
        archive.writestr(CSV_PATHS["train_images"], csv_payload([[train_image]]))
        archive.writestr(CSV_PATHS["train_studies"], csv_payload([[train_study, train_label]]))
        archive.writestr(CSV_PATHS["valid_images"], csv_payload([[valid_image]]))
        archive.writestr(CSV_PATHS["valid_studies"], csv_payload([[valid_study, 0]]))
        if unsafe:
            archive.writestr("../escape.txt", b"unsafe")


class MuraV11ZipTests(unittest.TestCase):
    def test_valid_archive_builds_patient_isolated_index(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "MURA.zip"
            write_synthetic_mura(archive)
            report, records = audit_archive(archive, expected_sha256="", compute_sha256=False)
            self.assertEqual(len(records), 2)
            self.assertEqual(report["patient_overlap_train_valid"], 0)
            self.assertEqual(records[0].region, "WRIST")
            self.assertEqual(records[1].region, "HAND")

    def test_patient_overlap_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "MURA.zip"
            write_synthetic_mura(archive, valid_patient="patient00001")
            with self.assertRaisesRegex(ValueError, "patient overlap"):
                audit_archive(archive, expected_sha256="", compute_sha256=False)

    def test_label_path_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "MURA.zip"
            write_synthetic_mura(archive, train_label=0)
            with self.assertRaisesRegex(ValueError, "label/path mismatch"):
                audit_archive(archive, expected_sha256="", compute_sha256=False)

    def test_unsafe_zip_member_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "MURA.zip"
            write_synthetic_mura(archive, unsafe=True)
            with self.assertRaisesRegex(ValueError, "unsafe ZIP"):
                audit_archive(archive, expected_sha256="", compute_sha256=False)

    def test_binary_metrics_known_example(self) -> None:
        metrics = binary_metrics([1, 1, 0, 0], [0.9, 0.4, 0.6, 0.1])
        self.assertEqual((metrics["tp"], metrics["fp"], metrics["tn"], metrics["fn"]), (1, 1, 1, 1))
        self.assertAlmostEqual(float(metrics["accuracy"]), 0.5)
        self.assertAlmostEqual(float(metrics["roc_auc"]), 0.75)


if __name__ == "__main__":
    unittest.main()
