import collections
import hashlib
import json
import os
from pathlib import Path

IDENTITY = {"repository": "GITHUB_REPOSITORY", "commit": "GITHUB_SHA",
            "run_id": "GITHUB_RUN_ID", "run_attempt": "GITHUB_RUN_ATTEMPT",
            "event": "GITHUB_EVENT_NAME"}
EXPECTED = {"check": "passed", "partial": "partial", "not_applicable": "not_applicable"}

def evaluate(policy, catalog, report, identity, matrix_result, report_result):
    failures = []
    if policy.get("schema_version") != "0.1" or policy.get("id") != "petstore-pr-preview-v1":
        raise ValueError("Unsupported gate policy")
    configured = policy["checks"]
    ids = [item["id"] for item in catalog]
    if len(ids) != len(set(ids)) or set(configured) != set(ids):
        raise ValueError("Gate policy must enumerate every check exactly once")
    for item in catalog:
        rule = configured[item["id"]]
        if rule["expect"] != EXPECTED.get(item["mode"]):
            raise ValueError("Gate policy differs from catalog scope: " + item["id"])
        if rule["expect"] != "passed" and not str(rule.get("reason", "")).strip():
            raise ValueError("A limited scope requires an explicit reason")
    if matrix_result != "success":
        failures.append(f"Assurance matrix: {matrix_result}")
    if report_result != "success":
        failures.append(f"Report job: {report_result}")
    if report.get("schema_version") != "0.1" or any(report.get(key) != value for key, value in identity.items()):
        failures.append("Report identity or schema mismatch")
    if report.get("matrix_result") != matrix_result:
        failures.append("Matrix result mismatch")
    if report.get("assessment") not in ("passed", "incomplete"):
        failures.append("Evidence assessment is not successful within scope")
    rows = report["checks"]
    counts = collections.Counter(row["check_id"] for row in rows)
    if set(counts) != set(ids) or any(n != 1 for n in counts.values()):
        failures.append("Missing, duplicate or unexpected check records")
    status_counts = dict(collections.Counter(row["status"] for row in rows))
    if report.get("counts") != status_counts:
        failures.append("Evidence status counts mismatch")
    by_id = {row["check_id"]: row for row in rows}
    for item in catalog:
        cid = item["id"]
        row = by_id.get(cid)
        if not row:
            failures.append(f"{cid}: missing evidence")
            continue
        expected = configured[cid]["expect"]
        if row.get("label") != item["label"] or row.get("status") != expected:
            failures.append(f"{cid}: expected {expected}; observed {row.get('status', 'unknown')}")
        duration = row.get("check_duration_seconds")
        if type(duration) is not int or duration < 0:
            failures.append(f"{cid}: missing or invalid execution duration")
    return failures

def main():
    out = Path("tmp/assurance-gate")
    out.mkdir(parents=True, exist_ok=True)
    identity = {key: os.environ.get(env, "") for key, env in IDENTITY.items()}
    failures = []
    digest = None
    scope = "Configured PR checks only"
    limits = {}
    try:
        if not all(identity.values()):
            raise ValueError("Missing run identity")
        policy_bytes = Path("assurance/gate-policy.json").read_bytes()
        digest = hashlib.sha256(policy_bytes).hexdigest()
        policy = json.loads(policy_bytes)
        scope = policy["scope"]
        limits = {cid: rule["reason"] for cid, rule in policy["checks"].items() if rule["expect"] != "passed"}
        catalog = json.loads(Path("script/assurance/check_catalog.json").read_text())
        report = json.loads(Path("tmp/assurance-gate-input/assurance.json").read_text())
        failures = evaluate(policy, catalog, report, identity,
                            os.environ["MATRIX_RESULT"], os.environ["REPORT_RESULT"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        failures.append(f"Cannot evaluate evidence: {type(error).__name__}")
    decision = {"schema_version": "0.1", **identity,
                "policy_id": "petstore-pr-preview-v1", "policy_sha256": digest,
                "decision": "blocked" if failures else "allowed_within_scope",
                "scope": scope, "scope_limits": limits, "blocking_reasons": failures}
    (out / "gate-decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    print("Assurance Gate: " + decision["decision"])
    # Keep log output single-line even for malformed evidence.
    for reason in failures:
        print(json.dumps(reason))
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write("## Assurance Gate\n\n**" + decision["decision"].upper() + "**\n\n")
        summary.write("Scoped preview policy only. Not a release approval or an enabled branch protection rule.\n\n")
        for reason in failures:
            summary.write("- " + reason.replace("\n", " ") + "\n")
        summary.write("\nSee gate-decision.json for scope limits and policy digest.\n")
    return int(bool(failures))

if __name__ == "__main__":
    raise SystemExit(main())
