import hashlib
import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError
from csa_core.evidence import build_evidence
from csa_core.report import aggregate

class ContractsTest(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads(Path("script/assurance/check_catalog.json").read_text())
        self.policy = json.loads(Path("assurance/gate-policy.json").read_text())
        self.identity = {"repository": "example/other", "commit": "abc", "run_id": "42",
                         "run_attempt": "1", "event": "local"}
        self.records = [build_evidence(c, self.identity, 0, 1) for c in self.catalog]

    def check(self, name, value):
        schema = json.loads(Path(f"assurance/schemas/{name}.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(value)

    def test_project_contracts(self):
        self.check("catalog", self.catalog)
        self.check("identity", self.identity)
        self.check("gate-policy", self.policy)
        for record in self.records:
            self.check("evidence", record)
        report = aggregate(self.catalog, self.records, self.identity, "success")
        self.check("report", report)
        self.check("gate-decision", {"schema_version": "0.1", **self.identity,
                   "policy_id": self.policy["id"], "policy_sha256": hashlib.sha256(b"policy").hexdigest(),
                   "scope": self.policy["scope"], "decision": "allowed_within_scope",
                   "scope_limits": {}, "blocking_reasons": []})

    def test_invalid_evidence(self):
        for patch in ({"status": "passed", "exit_code": 1}, {"check_duration_seconds": -1},
                      {"schema_version": "2"}, {"commit": ""}, {"exit_code": True}):
            with self.assertRaises(ValidationError):
                self.check("evidence", {**self.records[0], **patch})

    def test_missing_evidence_is_valid_unknown_report(self):
        self.check("report", aggregate(self.catalog, [], self.identity, "success"))

    def test_scope_reason_required(self):
        self.policy["checks"]["01-ra"].pop("reason")
        with self.assertRaises(ValidationError):
            self.check("gate-policy", self.policy)

if __name__ == "__main__":
    unittest.main()
