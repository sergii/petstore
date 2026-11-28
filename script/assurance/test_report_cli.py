import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from csa_core.evidence import build_evidence
from csa_core.report import aggregate, reporting_ok
from csa_core.render import render_html

class ReportTest(unittest.TestCase):
    def setUp(self):
        self.identity = {"repository": "example/other", "commit": "abc", "run_id": "42",
                         "run_attempt": "1", "event": "local"}
        self.catalog = [{"id": "example", "label": "Quality / <script>alert(1)</script>", "mode": "check"}]
        self.record = build_evidence(self.catalog[0], self.identity, 0, 3)
        self.policy = {"schema_version": "0.1", "id": "example-v1", "scope": "example check",
                       "checks": {"example": {"expect": "passed"}}}

    def aggregate(self, records, outcome="success"):
        return aggregate(self.catalog, records, self.identity, outcome)

    def test_pass_and_escaped_rendering(self):
        report = self.aggregate([self.record])
        self.assertEqual(report["assessment"], "passed")
        self.assertTrue(reporting_ok(report))
        self.assertNotIn("<script>alert(1)</script>", render_html(report))
        self.assertIn("&lt;script&gt;", render_html(report))
        self.assertNotIn("github.com", render_html(report))
        self.assertEqual(report["performance"]["sum_check_duration_seconds"], 3)

    def test_missing_duplicate_and_extra_records(self):
        for records in ([], [self.record, self.record], [self.record, {**self.record, "check_id": "extra"}]):
            report = self.aggregate(records)
            self.assertEqual(report["assessment"], "unknown")
            self.assertFalse(reporting_ok(report))

    def test_failed_check_can_be_reported(self):
        record = build_evidence(self.catalog[0], self.identity, 1, 3)
        report = self.aggregate([record], "failure")
        self.assertEqual(report["assessment"], "failed")
        self.assertTrue(reporting_ok(report))

    def test_stale_evidence(self):
        report = self.aggregate([{**self.record, "run_attempt": "2"}])
        self.assertEqual(report["assessment"], "unknown")

    def test_unexplained_upstream_failure(self):
        self.assertFalse(reporting_ok(self.aggregate([self.record], "failure")))

    def test_unsafe_link_rejected(self):
        with self.assertRaises(ValueError):
            render_html(self.aggregate([self.record]), [("unsafe", "javascript:alert(1)")])

    def test_offline_cli(self):
        executable = Path("bin/csa").resolve()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, value in (("catalog", self.catalog), ("identity", self.identity),
                                ("evidence", [self.record]), ("policy", self.policy), ("single", self.record)):
                (root / (name + ".json")).write_text(json.dumps(value))
            def run(*args):
                return subprocess.run([str(executable), *args], cwd=root, capture_output=True, text=True)
            shared = ("--catalog", "catalog.json", "--identity", "identity.json")
            result = run("validate", *shared, "--evidence", "single.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run("report", *shared, "--evidence", "evidence.json", "--matrix-result", "success", "--out", "report")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((root / "report/index.html").is_file())
            gate = ("gate", *shared, "--policy", "policy.json", "--report", "report/assurance.json",
                    "--matrix-result", "success", "--report-result", "success", "--out", "decision.json")
            result = run(*gate)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((root / "decision.json").read_text())["decision"], "allowed_within_scope")
            report = json.loads((root / "report/assurance.json").read_text())
            report["commit"] = "stale"
            (root / "report/assurance.json").write_text(json.dumps(report))
            self.assertEqual(run(*gate).returncode, 1)

if __name__ == "__main__":
    unittest.main()
