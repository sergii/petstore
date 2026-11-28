import json
import os
from pathlib import Path

mode = os.environ["CHECK_MODE"]
exit_code = int(os.environ["CHECK_EXIT"])
status = "failed" if exit_code else {"check": "passed", "partial": "partial", "not_configured": "not_configured", "not_applicable": "not_applicable"}[mode]
data = {
    "schema_version": "0.1",
    "check_id": os.environ["CHECK_ID"],
    "label": os.environ["CHECK_LABEL"],
    "status": status,
    "exit_code": exit_code,
    "check_duration_seconds": int(os.environ["CHECK_DURATION_SECONDS"]),
    "repository": os.environ["GITHUB_REPOSITORY"],
    "commit": os.environ["GITHUB_SHA"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
    "event": os.environ["GITHUB_EVENT_NAME"],
    "log": "check.log",
}
Path("tmp/assurance/evidence.json").write_text(json.dumps(data, indent=2) + "\n")
summary = f"## {data['label']}\n\n**Evidence status:** {status}\n\nCommit: \`{data['commit']}\`\n\n"
summary += f"Check execution time: {data['check_duration_seconds']} s (including tool installation, excluding runner setup and artifact upload).\n\n"
if mode != "check":
    summary += "A successful inventory job is not evidence that missing assurance controls passed. See check.log for limitations.\n"
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write(summary)
