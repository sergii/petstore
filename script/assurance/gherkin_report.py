import html
import json
from pathlib import Path

root = Path("tmp/assurance")
report = json.loads((root / "gherkin.json").read_text())
summary = report["summary"]
examples = report["examples"]
expected = 4
rows = []
for example in examples:
    fields = [example["full_description"], example["status"], example["file_path"]]
    if example.get("exception"):
        fields.append(example["exception"]["message"])
    else:
        fields.append("")
    rows.append("<tr>" + "".join(f"<td>{html.escape(str(field))}</td>" for field in fields) + "</tr>")
feature = Path("features/marketplace/listings/publish_listing.feature").read_text()
page = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>Pet Store | Living specifications</title>
<style>body{font:16px system-ui;max-width:1050px;margin:40px auto;padding:0 18px}
table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}
pre{white-space:pre-wrap;background:#f4f4f4;padding:20px}td{overflow-wrap:anywhere}</style>
<h1>Living specifications</h1>"""
page += f"<p>{summary['example_count']} examples; {summary['failure_count']} failed; {summary['pending_count']} pending.</p>"
page += "<table><thead><tr><th>Scenario</th><th>Status</th><th>Source</th><th>Finding</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
page += "<h2>Feature source</h2><pre>" + html.escape(feature) + "</pre></html>"
(root / "living-specifications.html").write_text(page)
print(f"Gherkin: {summary['example_count']} examples; {summary['failure_count']} failed; {summary['pending_count']} pending")
if len(examples) != expected or summary["example_count"] != expected or summary["pending_count"] or summary["failure_count"]:
    raise SystemExit("Gherkin evidence incomplete or failed")
if any(example["status"] != "passed" for example in examples):
    raise SystemExit("Not all scenarios passed")
