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
    print(f"Warnings: {len(data['warnings'])}; scanner errors: {len(data.get('errors', []))}")
else:
    raise ValueError(tool)
