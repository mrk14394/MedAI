import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from dashboard.normalize_uploads import NormalizationError, normalize_directory


class UploadNormalizationTests(unittest.TestCase):
    def test_multiframe_16bit_tiff_becomes_metadata_free_pngs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            output = root / "output"
            source.mkdir()
            first = Image.fromarray(np.arange(256, dtype=np.uint16).reshape(16, 16))
            second = Image.fromarray(np.flipud(np.arange(256, dtype=np.uint16).reshape(16, 16)))
            first.save(source / "scan.tiff", save_all=True, append_images=[second])

            manifest_path = root / "manifest.json"
            manifest = normalize_directory(source, output, manifest_path)

            self.assertEqual(manifest["output_frame_count"], 2)
            self.assertEqual(len(list(output.glob("*.png"))), 2)
            with Image.open(output / "scan_001_f001.png") as normalized:
                self.assertEqual(normalized.mode, "L")
            self.assertTrue(manifest["records"][0]["metadata_stripped"])

    def test_synthetic_dicom_is_windowed_inverted_and_excludes_phi(self):
        try:
            import pydicom
            from pydicom.dataset import FileDataset, FileMetaDataset
            from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
        except ImportError:
            self.skipTest("pydicom is not installed")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            output = root / "output"
            source.mkdir()
            file_meta = FileMetaDataset()
            file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
            file_meta.MediaStorageSOPInstanceUID = generate_uid()
            file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
            dataset = FileDataset(str(source / "study.dcm"), {}, file_meta=file_meta, preamble=b"\0" * 128)
            dataset.SOPClassUID = SecondaryCaptureImageStorage
            dataset.SOPInstanceUID = file_meta.MediaStorageSOPInstanceUID
            dataset.PatientName = "SECRET^PATIENT"
            dataset.PatientID = "SECRET-ID-123"
            dataset.Modality = "MR"
            dataset.Rows = 8
            dataset.Columns = 8
            dataset.NumberOfFrames = 2
            dataset.SamplesPerPixel = 1
            dataset.PhotometricInterpretation = "MONOCHROME1"
            dataset.BitsAllocated = 16
            dataset.BitsStored = 12
            dataset.HighBit = 11
            dataset.PixelRepresentation = 0
            pixels = np.stack(
                [
                    np.arange(64, dtype=np.uint16).reshape(8, 8),
                    np.arange(64, dtype=np.uint16).reshape(8, 8) * 2,
                ]
            )
            dataset.PixelData = pixels.tobytes()
            pydicom.dcmwrite(source / "study.dcm", dataset, enforce_file_format=True)

            manifest_path = root / "manifest.json"
            manifest = normalize_directory(source, output, manifest_path)
            manifest_text = manifest_path.read_text(encoding="utf-8")

            self.assertEqual(manifest["output_frame_count"], 2)
            self.assertEqual(manifest["records"][0]["source_type"], "dicom")
            self.assertTrue(manifest["records"][0]["monochrome1_inverted"])
            self.assertNotIn("SECRET", manifest_text)
            with Image.open(output / "scan_001_f001.png") as normalized:
                rendered = np.asarray(normalized).copy()
            self.assertGreater(int(rendered[0, 0]), int(rendered[-1, -1]))

    def test_compressed_dicom_transfer_syntaxes_decode(self):
        try:
            import pydicom
            from pydicom.dataset import FileDataset, FileMetaDataset
            from pydicom.uid import (
                ExplicitVRLittleEndian,
                JPEG2000Lossless,
                JPEGLSLossless,
                RLELossless,
                SecondaryCaptureImageStorage,
                generate_uid,
            )
        except ImportError:
            self.skipTest("pydicom pixel-data plugins are not installed")

        pixels = (np.arange(64 * 64, dtype=np.uint16).reshape(64, 64) % 4096)
        syntaxes = [RLELossless, JPEGLSLossless, JPEG2000Lossless]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for index, transfer_syntax in enumerate(syntaxes, start=1):
                source = root / f"input_{index}"
                output = root / f"output_{index}"
                source.mkdir()
                meta = FileMetaDataset()
                meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
                meta.MediaStorageSOPInstanceUID = generate_uid()
                meta.TransferSyntaxUID = ExplicitVRLittleEndian
                dataset = FileDataset(
                    str(source / "compressed.dcm"), {}, file_meta=meta, preamble=b"\0" * 128
                )
                dataset.SOPClassUID = SecondaryCaptureImageStorage
                dataset.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
                dataset.Modality = "OT"
                dataset.Rows = 64
                dataset.Columns = 64
                dataset.SamplesPerPixel = 1
                dataset.PhotometricInterpretation = "MONOCHROME2"
                dataset.BitsAllocated = 16
                dataset.BitsStored = 12
                dataset.HighBit = 11
                dataset.PixelRepresentation = 0
                dataset.PixelData = pixels.tobytes()
                dataset.compress(transfer_syntax)
                pydicom.dcmwrite(source / "compressed.dcm", dataset, enforce_file_format=True)

                manifest = normalize_directory(source, output, root / f"manifest_{index}.json")
                self.assertEqual(manifest["output_frame_count"], 1)
                self.assertEqual(
                    manifest["records"][0]["transfer_syntax_uid"], str(transfer_syntax)
                )
                self.assertTrue((output / "scan_001_f001.png").is_file())

    def test_non_image_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            source.mkdir()
            (source / "bad.txt").write_text("not an image", encoding="utf-8")
            with self.assertRaisesRegex(NormalizationError, "Unsupported"):
                normalize_directory(source, root / "output", root / "manifest.json")


if __name__ == "__main__":
    unittest.main()
