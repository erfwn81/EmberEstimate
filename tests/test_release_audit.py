import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_release.py"
SPEC = importlib.util.spec_from_file_location("release_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ReleaseAuditTests(unittest.TestCase):
    def test_finds_generated_token_and_binary_without_printing_values(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            token = "ghp_" + "x" * 36
            (root / "safe.py").write_text("print('safe')\n")
            (root / "sensitive.txt").write_text(token)
            (root / "image.tif").write_bytes(b"fake raster fixture")
            listed = b"safe.py\0sensitive.txt\0image.tif\0"
            with patch.object(MODULE.subprocess, "check_output", return_value=listed):
                result = MODULE.audit(root)
            kinds = {row["kind"] for row in result["findings"]}
            self.assertIn("github_token", kinds)
            self.assertIn("data_or_binary_artifact_review_required", kinds)
            self.assertNotIn(token, str(result))
