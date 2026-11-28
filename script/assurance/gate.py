import hashlib
import json
import os
from pathlib import Path
from csa_core.gate import evaluate

IDENTITY = {"repository": "GITHUB_REPOSITORY", "commit": "GITHUB_SHA",
            "run_id": "GITHUB_RUN_ID", "run_attempt": "GITHUB_RUN_ATTEMPT",
            "event": "GITHUB_EVENT_NAME"}


def main():
    out = Path("tmp/assurance-gate")
    out.mkdir(parents=True, exist_ok=True)
    identity = {key: os.environ.get(env, "") for key, env in IDENTITY.items()}
    failures = []
    digest = None
    scope = "Configured PR checks only"
    policy_id = None
    limits = {}
    try:
        if not all(identity.values()):
            raise ValueError("Missing run identity")
        policy_bytes = Path("assurance/gate-policy.json").read_bytes()
        digest = hashlib.sha256(policy_bytes).hexdigest()
        policy = json.loads(policy_bytes)
        scope = policy["scope"]
        policy_id = policy["id"]
        limits = {cid: rule["reason"] for cid, rule in policy["checks"].items() if rule["expect"] != "passed"}
        catalog = json.loads(Path("script/assurance/check_catalog.json").read_text())
        report = json.loads(Path("tmp/assurance-gate-input/assurance.json").read_text())
        failures = evaluate(policy, catalog, report, identity,
                            os.environ["MATRIX_RESULT"], os.environ["REPORT_RESULT"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        failures.append(f"Cannot evaluate evidence: {type(error).__name__}")
    decision = {"schema_version": "0.1", **identity,
                "policy_id": policy_id, "policy_sha256": digest,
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
