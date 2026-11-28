import json
import os
from pathlib import Path
from csa_core.evidence import build_evidence, IDENTITY_KEYS

mode = os.environ["CHECK_MODE"]
identity = {key: os.environ["GITHUB_" + ("SHA" if key == "commit" else "EVENT_NAME" if key == "event" else key.upper())]
            for key in IDENTITY_KEYS}
data = build_evidence(
    {"id": os.environ["CHECK_ID"], "label": os.environ["CHECK_LABEL"], "mode": mode},
    identity, int(os.environ["CHECK_EXIT"]), int(os.environ["CHECK_DURATION_SECONDS"])
)
status = data["status"]
Path("tmp/assurance/evidence.json").write_text(json.dumps(data, indent=2) + "\n")
summary = f"## {data['label']}\n\n**Evidence status:** {status}\n\nCommit: \`{data['commit']}\`\n\n"
summary += f"Check execution time: {data['check_duration_seconds']} s (including tool installation, excluding runner setup and artifact upload).\n\n"
if mode != "check":
    summary += "A successful inventory job is not evidence that missing assurance controls passed. See check.log for limitations.\n"
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write(summary)
