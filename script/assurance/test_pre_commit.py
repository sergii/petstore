import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("pre_commit.py").resolve()

class StagedChecksTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def check(self):
        return subprocess.run([sys.executable, str(SCRIPT)], cwd=self.root,
                              capture_output=True, text=True)

    def stage(self, name, source):
        (self.root / name).write_text(source)
        self.git("add", name)

    def test_valid_index_invalid_working_tree(self):
        self.stage("sample.json", '{"valid": true}\n')
        (self.root / "sample.json").write_text("{invalid")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_invalid_index_valid_working_tree(self):
        self.stage("sample.json", "{invalid\n")
        (self.root / "sample.json").write_text("{}\n")
        self.assertNotEqual(self.check().returncode, 0)

    def test_staged_trailing_whitespace(self):
        self.stage("sample.txt", "bad  \n")
        self.assertNotEqual(self.check().returncode, 0)

if __name__ == "__main__":
    unittest.main()
