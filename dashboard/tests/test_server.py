import unittest
from pathlib import Path

from dashboard.server import allowed_artifact_path, build_command, safe_token


class DashboardTests(unittest.TestCase):
    def test_safe_token_removes_path_and_shell_characters(self):
        self.assertEqual(safe_token("../../A & B"), "A-B")

    def test_build_command_uses_known_script(self):
        command = build_command("wrist", Path("input"), Path("output"), "DEMO-1", "cpu")
        self.assertIn("wrist_local_assistant_upgraded.py", command[1])
        self.assertNotIn("shell=True", command)
        self.assertEqual(command[command.index("--patient") + 1], "DEMO-1")

    def test_unknown_modality_is_rejected(self):
        with self.assertRaises(ValueError):
            build_command("other", Path("input"), Path("output"), "X", "cpu")

    def test_input_upload_is_never_a_public_artifact(self):
        self.assertFalse(allowed_artifact_path("input/scan.jpg"))
        self.assertTrue(allowed_artifact_path("output/visual/scan.jpg"))
        self.assertTrue(allowed_artifact_path("run.log"))


if __name__ == "__main__":
    unittest.main()
