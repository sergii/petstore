import json
import sys
from pathlib import Path

tool = sys.argv[1]
report = Path("tmp/assurance") / f"{tool}.json"
data = json.loads(report.read_text())
if tool == "rubocop":
    for file in data["files"]:
        for item in file["offenses"]:
            print(f"{file['path']}:{item['location']['line']}: {item['cop_name']}: {item['message']}")
    print(f"Offenses: {data['summary']['offense_count']}")
elif tool == "brakeman":
    for item in data["warnings"]:
        print(f"{item['file']}:{item['line']}: {item['warning_type']} ({item['confidence']}): {item['message']}")
    reviewed = json.loads(Path("config/brakeman.ignore").read_text())["ignored_warnings"]
    ignored = data.get("ignored_warnings", [])
    summary = Path(__import__("os").environ.get("GITHUB_STEP_SUMMARY", "tmp/assurance/brakeman-summary.md"))
    with summary.open("a") as stream:
        stream.write("## Brakeman SAST\n\n")
        stream.write(f"Active warnings: {len(data['warnings'])}; scanner errors: {len(data.get('errors', []))}.\n\n")
        stream.write("### Reviewed false-positive fingerprints (configured)\n\n")
        for item in reviewed:
            stream.write(f"- `{item['file']}`: {item['note']}\n")
    for item in reviewed:
        print(f"Reviewed fingerprint {item['fingerprint']}: {item['file']}")
    print(f"Warnings: {len(data['warnings'])}; scanner errors: {len(data.get('errors', []))}; configured reviewed fingerprints: {len(reviewed)}")
else:
    raise ValueError(tool)
