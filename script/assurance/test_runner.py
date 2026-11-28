import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from csa_core.runner import run_check

class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.check = {"id": "example", "label": "Example check", "mode": "check"}
        self.identity = {"repository": "example/other", "commit": "abc", "run_id": "42",
                         "run_attempt": "1", "event": "local"}

    def run_command(self, argv, timeout=10):
        return run_check(self.check, self.identity, argv, self.root, self.root / "out", timeout)

    def test_success_and_log(self):
        record = self.run_command([sys.executable, "-c", "print('hello')"])
        self.assertEqual(record["status"], "passed")
        self.assertEqual(json.loads((self.root / "out/evidence.json").read_text()), record)
        self.assertIn("hello", (self.root / "out/check.log").read_text())

    def test_nonzero_exit_preserved(self):
        self.assertEqual(self.run_command([sys.executable, "-c", "raise SystemExit(9)"])["exit_code"], 9)

    def test_timeout_fails(self):
        self.assertEqual(self.run_command([sys.executable, "-c", "import time; time.sleep(30)"], 1)["exit_code"], 124)

    def test_missing_command_fails(self):
        self.assertEqual(self.run_command([str(self.root / "missing-executable")])["exit_code"], 127)

    def test_no_overwrite(self):
        self.run_command([sys.executable, "-c", "pass"])
        with self.assertRaises(ValueError):
            self.run_command([sys.executable, "-c", "pass"])

    def test_cli_from_other_directory(self):
        executable = Path("bin/csa").resolve()
        (self.root / "catalog.json").write_text(json.dumps([self.check]))
        (self.root / "identity.json").write_text(json.dumps(self.identity))
        result = subprocess.run([str(executable), "run", "--catalog", "catalog.json",
                                 "--identity", "identity.json", "--check", "example",
                                 "--out", "out", "--", sys.executable, "-c", "print('hello')"],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.root / "out/evidence.json").read_text())["status"], "passed")

if __name__ == "__main__":
    unittest.main()
