import json
import sys
from pathlib import Path
from github_reporting import annotation, summary

tool = sys.argv[1]
data = json.loads((Path("tmp/assurance") / f"{tool}.json").read_text())
if tool == "rubocop":
    for file in data["files"]:
        for item in file["offenses"]:
            annotation("error", f"{item['cop_name']}: {item['message']}", file["path"], item["location"]["line"])
    totals = data["summary"]
    summary("RuboCop lint", ["Metric", "Result"], [
        ("Files inspected", totals["inspected_file_count"]), ("Offenses", totals["offense_count"])
    ], "Lint-only configuration. Full style compliance is not evaluated.")
    print(f"Offenses: {totals['offense_count']}")
elif tool == "brakeman":
    for item in data["warnings"]:
        annotation("error", f"{item['warning_type']} ({item['confidence']}): {item['message']}", item["file"], item["line"])
    reviewed = json.loads(Path("config/brakeman.ignore").read_text())["ignored_warnings"]
    errors = data.get("errors", [])
    summary("Brakeman SAST", ["Metric", "Result"], [
        ("Active warnings", len(data["warnings"])), ("Scanner errors", len(errors)),
        ("Configured reviewed fingerprints", len(reviewed))
    ], "Reviewed fingerprints are not new findings. A clean scanner result is not proof of security.")
    summary("Reviewed false-positive fingerprints", ["File", "Fingerprint", "Review note"],
            [(item["file"], item["fingerprint"], item["note"]) for item in reviewed])
    print(f"Warnings: {len(data['warnings'])}; scanner errors: {len(errors)}; configured reviewed fingerprints: {len(reviewed)}")
else:
    raise ValueError(tool)
