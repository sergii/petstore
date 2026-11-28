import copy
import json
import unittest
from pathlib import Path
from csa_core.gate import evaluate

class GateTest(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(Path("assurance/gate-policy.json").read_text())
        self.catalog = json.loads(Path("script/assurance/check_catalog.json").read_text())
        self.identity = {"repository": "test/repo", "commit": "abc", "run_id": "1",
                         "run_attempt": "1", "event": "pull_request"}
        rows = [{"check_id": item["id"], "label": item["label"],
                 "status": self.policy["checks"][item["id"]]["expect"],
                 "check_duration_seconds": 1} for item in self.catalog]
        self.report = {"schema_version": "0.1", **self.identity, "matrix_result": "success",
                       "assessment": "incomplete", "checks": rows}
        self.count()

    def count(self):
        from collections import Counter
        self.report["counts"] = dict(Counter(row["status"] for row in self.report["checks"]))

    def evaluate(self, matrix="success", report_job="success"):
        return evaluate(self.policy, self.catalog, self.report, self.identity, matrix, report_job)

    def test_all_expected_statuses_allowed_within_scope(self):
        self.assertEqual(self.evaluate(), [])

    def test_failed_check_blocks(self):
        self.report["checks"][1]["status"] = "failed"
        self.count()
        self.assertTrue(self.evaluate())

    def test_missing_check_blocks(self):
        self.report["checks"].pop()
        self.count()
        self.assertTrue(self.evaluate())

    def test_duplicate_check_blocks(self):
        self.report["checks"].append(copy.deepcopy(self.report["checks"][0]))
        self.count()
        self.assertTrue(self.evaluate())

    def test_stale_commit_blocks(self):
        self.report["commit"] = "stale"
        self.assertTrue(self.evaluate())

    def test_stale_attempt_blocks(self):
        self.report["run_attempt"] = "2"
        self.assertTrue(self.evaluate())

    def test_failed_upstream_blocks(self):
        self.assertTrue(self.evaluate(matrix="failure"))
        self.assertTrue(self.evaluate(report_job="failure"))

    def test_unknown_and_unexpected_partial_block(self):
        for status in ("unknown", "partial", "not_applicable"):
            self.report["checks"][1]["status"] = status
            self.count()
            self.assertTrue(self.evaluate())

    def test_missing_duration_blocks(self):
        del self.report["checks"][1]["check_duration_seconds"]
        self.assertTrue(self.evaluate())

    def test_unjustified_scope_limitation_rejected(self):
        del self.policy["checks"]["01-ra"]["reason"]
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_policy_omission_rejected(self):
        del self.policy["checks"]["03-ca-brakeman"]
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_required_check_cannot_be_downgraded(self):
        self.policy["checks"]["03-ca-brakeman"] = {"expect": "partial", "reason": "test"}
        with self.assertRaises(ValueError):
            self.evaluate()

if __name__ == "__main__":
    unittest.main()
