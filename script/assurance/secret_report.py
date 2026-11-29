import json
import sys
from pathlib import Path
from github_reporting import annotation, summary

source, mode, code = sys.argv[1:]
path = Path(source)
rc = int(code)
if not path.exists():
    print(f"Gitleaks {mode}: scanner exit {rc}; no JSON report produced.")
    if rc == 0:
        raise SystemExit(2)
    raise SystemExit(rc)
raw = json.loads(path.read_text())
if not isinstance(raw, list):
    raise ValueError("Expected a Gitleaks findings array")
# Never upload Match, Secret, code fragments, commit messages, author or email.
findings = [
    {"rule": item.get("RuleID"), "file": item.get("File"),
     "line": item.get("StartLine"), "commit": item.get("Commit")}
    for item in raw
]
Path(f"tmp/assurance/gitleaks-{mode}.json").write_text(
    json.dumps({"mode": mode, "exit_code": rc, "findings": findings}, indent=2) + "\n"
)
summary(f"Gitleaks {mode}", ["Metric", "Result"], [("Findings", len(findings)), ("Scanner exit", rc)],
        "Only sanitized rule and location metadata are retained.")
for finding in findings:
    annotation("error", f"Potential secret: {finding['rule']}", finding["file"], finding["line"])
print(f"Gitleaks {mode}: {len(findings)} findings; scanner exit {rc}.")
if rc == 0 and findings:
    raise SystemExit(10)
