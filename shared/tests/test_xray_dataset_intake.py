from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "audit_xray_dataset_intake.py"
SPEC = importlib.util.spec_from_file_location("audit_xray_dataset_intake", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class XrayDatasetIntakeTests(unittest.TestCase):
    def test_zip_audit_detects_unsafe_paths_without_extracting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "sample.zip"
            with zipfile.ZipFile(target, "w") as archive:
                archive.writestr("safe/images/a.png", b"png")
                archive.writestr("../escape.txt", b"no")
            result = MODULE.audit_zip(target)
            self.assertEqual(result["file_count"], 2)
            self.assertEqual(result["unsafe_path_entries"], ["../escape.txt"])
            self.assertFalse((Path(directory).parent / "escape.txt").exists())

    def test_notebook_is_summarized_not_executed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "should_not_exist"
            notebook = Path(directory) / "example.ipynb"
            notebook.write_text(
                json.dumps(
                    {
                        "nbformat": 4,
                        "nbformat_minor": 5,
                        "metadata": {"kernelspec": {"name": "python3"}},
                        "cells": [
                            {
                                "cell_type": "code",
                                "metadata": {},
                                "outputs": [],
                                "execution_count": None,
                                "source": [
                                    "from pathlib import Path\n",
                                    f"Path({str(marker)!r}).write_text('bad')\n",
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = MODULE.audit_notebook(notebook)
            self.assertFalse(result["executed"])
            self.assertFalse(marker.exists())
            self.assertIn("from pathlib import Path", result["imports"])

    def test_csv_report_excludes_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            table = Path(directory) / "data.csv"
            table.write_text("patient_id,label\nsecret-1,fracture\n", encoding="utf-8")
            result = MODULE.audit_csv(table)
            self.assertEqual(result["row_count"], 1)
            self.assertEqual(result["columns"], ["patient_id", "label"])
            self.assertNotIn("secret-1", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
