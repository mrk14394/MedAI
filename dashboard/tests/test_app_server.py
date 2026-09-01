import json
import tempfile
import unittest
from pathlib import Path

from dashboard import app_server
from dashboard.app_server import UploadedFile


class AppServerTests(unittest.TestCase):
    def test_safe_token_removes_paths_and_shell_characters(self):
        self.assertEqual(app_server.safe_token("../../A & B"), "A-B")

    def test_build_command_is_argument_list_and_uses_known_script(self):
        command = app_server.build_command(
            "brain",
            Path("input"),
            Path("output"),
            "BRAIN-1",
            "cpu",
            root=app_server.ROOT,
            python_executable=Path("python.exe"),
        )
        self.assertIn("brain_local_assistant_upgraded.py", command[1])
        self.assertEqual(command[command.index("--patient") + 1], "BRAIN-1")
        self.assertNotIn("shell=True", command)

    def test_build_command_supports_governed_anatomy_candidate(self):
        command = app_server.build_command(
            "anatomy",
            Path("input"),
            Path("output"),
            "ANATOMY-1",
            "cpu",
            root=app_server.ROOT,
            python_executable=Path("python.exe"),
        )
        self.assertIn("anatomy_local_assistant.py", command[1])
        self.assertEqual(command[command.index("--patient") + 1], "ANATOMY-1")

    def test_public_job_hides_paths_and_commands(self):
        public = app_server.public_job(
            {
                "id": "x",
                "job_dir": "private",
                "staging_dir": "private-stage",
                "command": ["secret"],
                "normalizer_command": ["secret"],
                "process": object(),
            }
        )
        self.assertEqual(public, {"id": "x"})

    def test_dicom_and_tiff_uploads_are_accepted(self):
        app_server.validate_uploads(
            [
                UploadedFile("study.dcm", b"dicom"),
                UploadedFile("series.tiff", b"tiff"),
            ]
        )

    def test_unsupported_or_empty_upload_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            app_server.validate_uploads([UploadedFile("notes.pdf", b"x")])
        with self.assertRaisesRegex(ValueError, "Empty"):
            app_server.validate_uploads([UploadedFile("image.png", b"")])

    def test_multipart_parser_handles_repeated_images(self):
        boundary = "MedAITestBoundary"
        chunks = [
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"modality\"\r\n\r\nbrain\r\n".encode(),
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"images\"; filename=\"a.dcm\"\r\nContent-Type: application/dicom\r\n\r\nDICOM-A\r\n".encode(),
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"images\"; filename=\"b.tiff\"\r\nContent-Type: image/tiff\r\n\r\nTIFF-B\r\n".encode(),
            f"--{boundary}--\r\n".encode(),
        ]
        fields, files = app_server.parse_multipart(
            f"multipart/form-data; boundary={boundary}", b"".join(chunks)
        )
        self.assertEqual(fields["modality"], "brain")
        self.assertEqual([item.filename for item in files], ["a.dcm", "b.tiff"])

    def test_persisted_running_job_is_recovered_as_interrupted(self):
        previous_root = app_server.RUNTIME_ROOT
        try:
            with tempfile.TemporaryDirectory() as temporary:
                app_server.RUNTIME_ROOT = Path(temporary)
                job_dir = Path(temporary) / "job-1"
                job_dir.mkdir()
                (job_dir / "job.json").write_text(
                    json.dumps({"id": "job-1", "status": "running", "created_at": "2026-01-01"}),
                    encoding="utf-8",
                )
                app_server.load_persisted_jobs()
                self.assertEqual(app_server.JOBS["job-1"]["status"], "interrupted")
        finally:
            app_server.RUNTIME_ROOT = previous_root
            app_server.JOBS.clear()

    def test_actual_catalog_exposes_candidate_without_promoting_it(self):
        catalog = {item["id"]: item for item in app_server.module_catalog()}
        self.assertEqual(catalog["anatomy"]["status"], "experimental")
        self.assertTrue(catalog["anatomy"]["enabled"])
        self.assertEqual(catalog["tumor"]["status"], "legacy")


if __name__ == "__main__":
    unittest.main()
