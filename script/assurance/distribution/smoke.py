"""Exercise the installed package and entry point, outside source imports."""
import json
import shutil
import subprocess
import sys
import tempfile
from importlib.resources import files
from pathlib import Path

def main():
    executable = shutil.which("csa")
    assert executable, "Installed CLI entry point missing"
    schemas = files("csa_core").joinpath("schemas")
    assert len([p for p in schemas.iterdir() if p.name.endswith(".schema.json")]) == 6
    for path in schemas.iterdir():
        if path.name.endswith(".schema.json"):
            assert json.loads(path.read_text())["$schema"].endswith("2020-12/schema")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        catalog = [{"id": "sample", "label": "Verification / Sample", "mode": "check"}]
        identity = {"repository": "example/standalone", "commit": "abc",
                    "run_id": "1", "run_attempt": "1", "event": "local"}
        policy = {"schema_version": "0.1", "id": "sample", "scope": "Sample check",
                  "checks": {"sample": {"expect": "passed"}}}
        def write(name, value):
            (root / name).write_text(json.dumps(value))
        for name, value in (("catalog.json", catalog), ("identity.json", identity), ("policy.json", policy)):
            write(name, value)
        shared = ["--catalog", "catalog.json", "--identity", "identity.json"]
        def run(*args, expected=0):
            result = subprocess.run([executable, *args], cwd=root, capture_output=True, text=True)
            assert result.returncode == expected, result.stdout + result.stderr
        for code, outcome, decision in ((0, "success", "allowed_within_scope"), (9, "failure", "blocked")):
            run("run", *shared, "--check", "sample", "--out", f"evidence-{code}",
                "--", sys.executable, "-c", f"raise SystemExit({code})", expected=int(bool(code)))
            evidence = json.loads((root / f"evidence-{code}/evidence.json").read_text())
            write("records.json", [evidence])
            run("validate", *shared, "--evidence", f"evidence-{code}/evidence.json")
            run("report", *shared, "--evidence", "records.json", "--matrix-result", outcome,
                "--out", f"report-{code}")
            run("gate", *shared, "--report", f"report-{code}/assurance.json", "--policy", "policy.json",
                "--matrix-result", outcome, "--report-result", "success", "--out", "decision.json",
                expected=int(bool(code)))
            assert json.loads((root / "decision.json").read_text())["decision"] == decision
    print("Installed CLI: both positive and negative assurance round trips passed.")

if __name__ == "__main__":
    main()
