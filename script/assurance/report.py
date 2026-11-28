import collections
import json
import os
import re
import shutil
from pathlib import Path
from csa_core.evidence import validate_evidence
from csa_core.report import aggregate, reporting_ok
from csa_core.render import render_html

collected = Path("tmp/assurance-collected")
out = Path("tmp/assurance-report")
out.mkdir(parents=True, exist_ok=True)
catalog = json.loads(Path("script/assurance/check_catalog.json").read_text())
workflow = Path(".github/workflows/continuous-software-assurance.yml").read_text()
actual = re.findall(r'- id: ([\w-]+)\n\s+label: "([^"]+)"\n\s+ruby: (?:true|false)\n\s+mode: (\w+)', workflow)
if [(c["id"], c["label"], c["mode"]) for c in catalog] != actual:
    raise SystemExit("Check catalog does not match workflow matrix")

identity = {key: os.environ[env] for key, env in {
    "repository": "GITHUB_REPOSITORY", "commit": "GITHUB_SHA",
    "run_id": "GITHUB_RUN_ID", "run_attempt": "GITHUB_RUN_ATTEMPT",
    "event": "GITHUB_EVENT_NAME"}.items()}
records = []
metrics = {}
links = []
issues = []

def load(path):
    return json.loads(path.read_text())

def read_metrics(check_id, folder):
    if check_id == "06-da-docker":
        return load(folder / "docker-timing.json")
    if check_id == "04-bv-gherkin":
        return load(folder / "gherkin.json")["summary"]
    if check_id == "03-ca-brakeman":
        data = load(folder / "brakeman.json")
        return {"warnings": len(data["warnings"]), "errors": len(data.get("errors", []))}
    if check_id == "03-ca-rubocop":
        return load(folder / "rubocop.json")["summary"]
    if check_id == "03-ca-secrets":
        reports = sorted(folder.glob("gitleaks-*.json"))
        if not reports:
            raise ValueError("No sanitized secret reports")
        return {p.stem: len(load(p)["findings"]) for p in reports}
    if check_id == "04-qv-accessibility":
        return {p.stem: {"violations": len(load(p)["violations"]), "manual_review": len(load(p)["incomplete"])}
                for p in sorted(folder.glob("axe-*.json"))}
    if check_id in ("04-vv-mutant", "04-vv-coverage"):
        log = (folder / "check.log").read_text()
        if check_id == "04-vv-mutant":
            keys = ["Mutations", "Kills", "Alive", "Timeouts", "Coverage"]
            return {key: re.findall(r"^" + key + r":\s*(\S+)", log, re.M)[-1]
                    for key in keys if re.findall(r"^" + key + r":\s*(\S+)", log, re.M)}
        return {"reported_coverage": re.findall(r"^(?:Line|Branch) coverage:.*$", log, re.M),
                "suite_order": ["Minitest", "RSpec"]}
    return None

for check in catalog:
    cid = check["id"]
    artifact = collected / f"csa-{cid}-evidence"
    try:
        candidates = list(artifact.rglob("evidence.json"))
        if len(candidates) != 1:
            raise ValueError(f"Expected one evidence record, found {len(candidates)}")
        p = candidates[0]
        data = load(p)
        validate_evidence(data, check, identity)
        records.append(data)
        try:
            value = read_metrics(cid, p.parent)
            if value is not None:
                metrics[cid] = value
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"{cid}: metrics unavailable ({type(error).__name__})")
        if cid == "04-bv-gherkin" and (p.parent / "living-specifications.html").is_file():
            shutil.copyfile(p.parent / "living-specifications.html", out / "living-specifications.html")
            links.append(("Living specifications", "living-specifications.html"))
        if cid == "08-dca-build" and (p.parent / "documentation/index.html").is_file():
            shutil.copytree(p.parent / "documentation", out / "documentation", dirs_exist_ok=True)
            links.append(("Documentation before / after", "documentation/index.html"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        issues.append(f"{cid}: {error}")

expected_folders = {f"csa-{check['id']}-evidence" for check in catalog}
for artifact in collected.glob("csa-*-evidence"):
    if artifact.name not in expected_folders:
        issues.append(f"Unexpected artifact: {artifact.name}")

matrix = os.environ["MATRIX_RESULT"]
report = aggregate(catalog, records, identity, matrix, metrics, issues)
(out / "assurance.json").write_text(json.dumps(report, indent=2) + "\n")
run_url = f"https://github.com/{identity['repository']}/actions/runs/{identity['run_id']}"
(out / "index.html").write_text(render_html(report, links, run_url))
results = report["checks"]
counts = report["counts"]
assessment = report["assessment"]
performance = report["performance"]
timed = [row for row in results if "check_duration_seconds" in row]
labels = {"passed": "Passed", "failed": "Failed", "partial": "Partial",
          "not_applicable": "Not applicable", "not_configured": "Not configured", "unknown": "Unknown"}
domains = collections.defaultdict(list)
for row in results:
    domains[row["label"].split(" / ", 1)[0]].append(row)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
    summary.write(f"## Continuous Software Assurance\n\n**Evidence assessment: {assessment.upper()}** · {len(results)} expected checks · matrix: {matrix}\n\n")
    summary.write("| Status | Count |\n|---|---:|\n")
    for key, label in labels.items():
        summary.write(f"| {label} | {counts.get(key, 0)} |\n")
    summary.write(f"\nCheck execution total: {performance['sum_check_duration_seconds']} s across {len(timed)} checks; sum, not wall time.\n")
    summary.write("\n| Slowest checks | Seconds |\n|---|---:|\n")
    for row in performance["slowest_checks"]:
        summary.write(f"| {row['check_id']} | {row['check_duration_seconds']} |\n")
    for domain, rows in domains.items():
        summary.write(f"\n### {domain}\n\n| Check | Evidence status |\n|---|---|\n")
        for row in rows:
            summary.write(f"| {row['label'].split(' / ', 1)[-1]} | {labels[row['status']]} |\n")
    summary.write("\nDownload **csa-unified-report** and open index.html. The separate scoped PR gate evaluates this report; branch protection is not configured.\n")
print(f"Evidence assessment: {assessment}; counts: {counts}")
if not reporting_ok(report):
    raise SystemExit("Missing, inconsistent, or unexplained upstream evidence")
