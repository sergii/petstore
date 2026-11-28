"""GitHub adapter for the generic check runner."""
import os
import shutil
import sys
from pathlib import Path
from csa_core.evidence import IDENTITY_KEYS
from csa_core.runner import run_check

mode = os.environ["CHECK_MODE"]
identity = {key: os.environ["GITHUB_" + ("SHA" if key == "commit" else "EVENT_NAME" if key == "event" else key.upper())]
            for key in IDENTITY_KEYS}
check = {"id": os.environ["CHECK_ID"], "label": os.environ["CHECK_LABEL"], "mode": mode}
out = Path("tmp/assurance")
data = run_check(check, identity, ["bash", "script/assurance/check.sh", check["id"]],
                 Path.cwd(), out, 1200)
with (out / "check.log").open("rb") as log:
    shutil.copyfileobj(log, sys.stdout.buffer)
sys.stdout.flush()
status = data["status"]
summary = f"## {data['label']}\n\n**Evidence status:** {status}\n\nCommit: `{data['commit']}`\n\n"
summary += f"Check execution time: {data['check_duration_seconds']} s (including tool installation, excluding runner setup and artifact upload).\n\n"
if mode != "check":
    summary += "A successful inventory job is not evidence that missing assurance controls passed. See check.log for limitations.\n"
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
    stream.write(summary)
raise SystemExit(data["exit_code"])
