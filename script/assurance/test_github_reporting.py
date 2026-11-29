import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from github_reporting import annotation, summary

class ReportingTest(unittest.TestCase):
    def test_annotation_escapes_newline_and_properties(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            annotation("error", "one%\n::notice::two", "app/a,b:c.rb", 5)
        self.assertEqual(out.getvalue(), "::error file=app/a%2Cb%3Ac.rb,line=5::one%25%0A::notice::two\n")

    def test_outside_path_not_attached(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            annotation("warning", "finding", "../outside.rb", 2)
        self.assertEqual(out.getvalue(), "::warning::finding\n")

    def test_summary_escapes_cells(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "summary.md"
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(path)}):
                summary("Report", ["File", "Finding"], [("a|b", "<script>\nline")])
            self.assertIn("a&#124;b | &lt;script&gt; line", path.read_text())

if __name__ == "__main__":
    unittest.main()
