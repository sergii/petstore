import unittest
from csa_core.evidence import build_evidence, validate_evidence
from csa_core.gate import evaluate

class CoreTest(unittest.TestCase):
    def setUp(self):
        self.identity = {"repository": "example/non-rails", "commit": "abc",
                         "run_id": "42", "run_attempt": "1", "event": "pull_request"}
        self.check = {"id": "custom-test", "label": "Custom test", "mode": "check"}

    def test_round_trip(self):
        evidence = build_evidence(self.check, self.identity, 0, 2)
        self.assertEqual(validate_evidence(evidence, self.check, self.identity)["status"], "passed")

    def test_failure_never_becomes_partial(self):
        self.check["mode"] = "partial"
        evidence = build_evidence(self.check, self.identity, 1, 2)
        self.assertEqual(validate_evidence(evidence, self.check, self.identity)["status"], "failed")

    def test_stale_identity_rejected(self):
        evidence = build_evidence(self.check, self.identity, 0, 2)
        evidence["commit"] = "other"
        with self.assertRaises(ValueError):
            validate_evidence(evidence, self.check, self.identity)

    def test_false_green_rejected(self):
        evidence = build_evidence(self.check, self.identity, 1, 2)
        evidence["status"] = "passed"
        with self.assertRaises(ValueError):
            validate_evidence(evidence, self.check, self.identity)

    def test_invalid_duration_rejected(self):
        for duration in (-1, True, "1"):
            with self.assertRaises(ValueError):
                build_evidence(self.check, self.identity, 0, duration)

    def test_invalid_exit_rejected(self):
        for code in (-1, True, "0"):
            with self.assertRaises(ValueError):
                build_evidence(self.check, self.identity, code, 1)

    def test_generic_gate_without_rails_or_github(self):
        policy = {"schema_version": "0.1", "id": "another-project-v1",
                  "checks": {"custom-test": {"expect": "passed"}}}
        evidence = build_evidence(self.check, self.identity, 0, 2)
        report = {"schema_version": "0.1", **self.identity, "matrix_result": "success",
                  "assessment": "passed", "counts": {"passed": 1},
                  "checks": [validate_evidence(evidence, self.check, self.identity)]}
        self.assertEqual(evaluate(policy, [self.check], report, self.identity, "success", "success"), [])

if __name__ == "__main__":
    unittest.main()
