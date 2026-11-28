import json
import tempfile
import unittest
from pathlib import Path
from policy import validate

class PolicyTest(unittest.TestCase):
    def test_repository_policy(self):
        validate()

    def test_missing_pr_check_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ("assurance/execution-policy.json", "script/assurance/check_catalog.json"):
                destination = root / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(Path(path).read_bytes())
            path = root / "assurance/execution-policy.json"
            policy = json.loads(path.read_text())
            policy["profiles"]["pull_request"]["checks"].pop()
            path.write_text(json.dumps(policy))
            with self.assertRaises(ValueError):
                validate(root)

if __name__ == "__main__":
    unittest.main()
