"""GitHub workflow adapter for independent caller repositories."""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from csa_core.evidence import IDENTITY_KEYS
from csa_core.report import aggregate, reporting_ok, validate_catalog
from csa_core.render import render_html
from csa_core.runner import run_check
from csa_core.gate import evaluate

def read(path):
    return json.loads(Path(path).read_text())

def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")

def identity():
    return {key: os.environ["GITHUB_" + ("SHA" if key == "commit" else
            "EVENT_NAME" if key == "event" else key.upper())] for key in IDENTITY_KEYS}

def profile():
    data = read(os.environ["CSA_PROFILE"])
    ids = validate_catalog(data["catalog"])
    if set(ids) != set(data["commands"]):
        raise ValueError("Commands must cover exactly the catalog")
    for cid in ids:
        if not cid.isascii() or not all(c.isalnum() or c in "-_" for c in cid):
            raise ValueError("Invalid check ID for artifact names")
        command = data["commands"][cid]
        argv = command["argv"]
        if not isinstance(argv, list) or not argv or not all(isinstance(arg, str) and "\0" not in arg for arg in argv) or not argv[0]:
            raise ValueError("Invalid argv")
        if type(command["ruby"]) is not bool or type(command["timeout"]) is not int or not 0 < command["timeout"] <= 1200:
            raise ValueError("Invalid runtime or timeout")
    return data

def plan():
    data = profile()
    matrix = {"include": [{"id": c["id"], "label": c["label"], "ruby": data["commands"][c["id"]]["ruby"]}
                          for c in data["catalog"]]}
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write("matrix=" + json.dumps(matrix, separators=(",", ":")) + "\n")

def run():
    data = profile()
    cid = os.environ["CSA_CHECK_ID"]
    check = next(c for c in data["catalog"] if c["id"] == cid)
    command = data["commands"][cid]
    out = Path(os.environ["RUNNER_TEMP"]) / "csa-evidence"
    record = run_check(check, identity(), command["argv"], Path.cwd(), out, command["timeout"])
    with (out / "check.log").open("rb") as log:
        shutil.copyfileobj(log, sys.stdout.buffer)
    sys.stdout.flush()
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write(f"## {check['label']}\n\nEvidence: **{record['status']}**; {record['check_duration_seconds']} s.\n")
    return int(record["exit_code"] != 0)

def report():
    data = profile()
    records, issues = [], []
    root = Path(os.environ["RUNNER_TEMP"]) / "csa-collected"
    expected = {f"csa-{c['id']}-evidence-{os.environ['GITHUB_RUN_ATTEMPT']}": c["id"] for c in data["catalog"]}
    for folder, cid in expected.items():
        try:
            record = read(root / folder / "evidence.json")
            if record["check_id"] != cid:
                raise ValueError("Artifact/check identity mismatch")
            records.append(record)
        except (OSError, KeyError, ValueError, TypeError) as error:
            issues.append(f"{cid}: {type(error).__name__}")
    for path in root.glob("*"):
        if path.name not in expected:
            issues.append(f"Unexpected artifact: {path.name}")
    result = aggregate(data["catalog"], records, identity(), os.environ["MATRIX_RESULT"], input_issues=issues)
    out = Path(os.environ["RUNNER_TEMP"]) / "csa-report"
    write(out / "assurance.json", result)
    (out / "index.html").write_text(render_html(result, run_url=f"https://github.com/{result['repository']}/actions/runs/{result['run_id']}"))
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write(f"## CSA report\n\nAssessment: **{result['assessment']}**\n\n")
        for row in result["checks"]:
            summary.write(f"- {row['label']}: {row['status']}\n")
    return 0 if reporting_ok(result) else 1

def gate():
    subject = identity()
    failures, limits = [], {}
    policy_id, digest = None, None
    scope = "Configured caller checks only"
    try:
        policy_bytes = Path(os.environ["CSA_GATE_POLICY"]).read_bytes()
        digest = hashlib.sha256(policy_bytes).hexdigest()
        policy = json.loads(policy_bytes)
        policy_id = policy["id"]
        scope = policy["scope"]
        limits = {cid: rule["reason"] for cid, rule in policy["checks"].items() if rule["expect"] != "passed"}
        result = read(Path(os.environ["RUNNER_TEMP"]) / "csa-gate-input/assurance.json")
        failures = evaluate(policy, profile()["catalog"], result, subject,
                            os.environ["MATRIX_RESULT"], os.environ["REPORT_RESULT"])
        if os.environ["PLAN_RESULT"] != "success":
            failures.append("Plan job did not succeed")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        failures.append(f"Cannot evaluate gate: {type(error).__name__}")
    decision = {"schema_version": "0.1", **subject, "policy_id": policy_id, "policy_sha256": digest,
                "scope": scope, "decision": "blocked" if failures else "allowed_within_scope",
                "scope_limits": limits, "blocking_reasons": failures}
    write(Path(os.environ["RUNNER_TEMP"]) / "csa-decision/gate-decision.json", decision)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write(f"## CSA scoped gate\n\n**{decision['decision']}**\n\n")
        for failure in failures:
            summary.write("- " + failure.replace("\n", " ") + "\n")
    print(json.dumps(decision, indent=2))
    return int(bool(failures))

if __name__ == "__main__":
    raise SystemExit({"plan": plan, "run": run, "report": report, "gate": gate}[sys.argv[1]]())
