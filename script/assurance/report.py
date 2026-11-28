import collections
import html
import json
import os
import re
import shutil
from pathlib import Path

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
results = []
metrics = {}
links = []
issues = []
def esc(value):
    return html.escape(str(value), quote=True)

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
    entry = {"check_id": cid, "label": check["label"], "status": "unknown", "detail": "Evidence missing"}
    try:
        candidates = list(artifact.rglob("evidence.json"))
        if len(candidates) != 1:
            raise ValueError(f"Expected one evidence record, found {len(candidates)}")
        p = candidates[0]
        data = load(p)
        expected = {"check_id": cid, "label": check["label"], "schema_version": "0.1", **identity}
        if any(data.get(k) != v for k, v in expected.items()):
            raise ValueError("Evidence identity or schema mismatch")
        code = data["exit_code"]
        if type(code) is not int or code < 0:
            raise ValueError("Invalid exit code")
        status = "failed" if code else {"check": "passed", "partial": "partial",
                  "not_configured": "not_configured", "not_applicable": "not_applicable"}[check["mode"]]
        if data["status"] != status:
            raise ValueError("Status inconsistent with check mode or exit code")
        duration = data["check_duration_seconds"]
        if type(duration) is not int or duration < 0:
            raise ValueError("Invalid check duration")
        entry = {"check_id": cid, "label": check["label"], "status": status,
                 "check_duration_seconds": duration, "detail": f"Exit code {code}; check execution {duration} s"}
        try:
            value = read_metrics(cid, p.parent)
            if value is not None:
                metrics[cid] = value
        except (OSError, ValueError, KeyError, TypeError) as error:
            entry["detail"] += f"; metrics unavailable ({type(error).__name__})"
        if cid == "04-bv-gherkin" and (p.parent / "living-specifications.html").is_file():
            shutil.copyfile(p.parent / "living-specifications.html", out / "living-specifications.html")
            links.append(("Living specifications", "living-specifications.html"))
        if cid == "08-dca-build" and (p.parent / "documentation/index.html").is_file():
            shutil.copytree(p.parent / "documentation", out / "documentation", dirs_exist_ok=True)
            links.append(("Documentation before / after", "documentation/index.html"))
    except (OSError, ValueError, KeyError, TypeError) as error:
        entry["detail"] = str(error)
        issues.append(cid)
    results.append(entry)

counts = dict(collections.Counter(row["status"] for row in results))
matrix = os.environ["MATRIX_RESULT"]
# A reporting job is not a policy gate; upstream checks retain their conclusions.
# Missing evidence and failed checks must never be presented as assurance success.
assessment = "failed" if counts.get("failed") or matrix == "failure" else "unknown" if issues or matrix != "success" else "incomplete" if any(counts.get(s) for s in ("partial", "not_configured")) else "passed"
timed = [row for row in results if "check_duration_seconds" in row]
performance = {"timed_checks": len(timed), "sum_check_duration_seconds": sum(row["check_duration_seconds"] for row in timed),
               "slowest_checks": sorted(timed, key=lambda row: row["check_duration_seconds"], reverse=True)[:5],
               "scope": "Check command, including tool installation; excludes runner setup and artifact upload; not workflow wall time."}
report = {"schema_version": "0.1", **identity, "matrix_result": matrix, "performance": performance,
          "assessment": assessment, "counts": counts, "checks": results, "metrics": metrics}
(out / "assurance.json").write_text(json.dumps(report, indent=2) + "\n")
labels = {"passed": "Passed", "failed": "Failed", "partial": "Partial",
          "not_applicable": "Not applicable", "not_configured": "Not configured", "unknown": "Unknown"}
domains = collections.defaultdict(list)
for row in results:
    domains[row["label"].split(" / ", 1)[0]].append(row)
sections = []
for domain, rows in domains.items():
    cells = []
    for row in rows:
        cid = row["check_id"]
        value = metrics.get(cid)
        detail = f"<pre>{esc(json.dumps(value, indent=2))}</pre>" if value is not None else ""
        cells.append(f'<tr><td>{esc(row["label"].split(" / ", 1)[-1])}</td><td class="{row["status"]}">{labels[row["status"]]}</td><td>{esc(row["detail"])}{detail}</td></tr>')
    sections.append(f"<section><h2>{esc(domain)}</h2><table><thead><tr><th>Check</th><th>Status</th><th>Evidence</th></tr></thead><tbody>{''.join(cells)}</tbody></table></section>")
run_url = f"https://github.com/{identity['repository']}/actions/runs/{identity['run_id']}"
cards = "".join(f'<div><strong>{counts.get(key, 0)}</strong><span>{label}</span></div>' for key, label in labels.items())
nav = "".join(f'<a href="{esc(href)}">{esc(title)}</a> · ' for title, href in links)
page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Continuous Software Assurance</title>
<style>body{{font:15px/1.55 system-ui;color:#20242c;max-width:1120px;margin:36px auto;padding:0 20px}}h1{{font-size:30px}}h2{{font-size:19px}}a{{color:#245ca5}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px}}.cards div{{border:1px solid #ddd;border-radius:8px;padding:14px}}.cards strong,.cards span{{display:block}}.cards strong{{font-size:27px}}table{{width:100%;border-collapse:collapse;table-layout:auto}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #ddd;vertical-align:top}}th{{font-size:12px;color:#555}}pre{{font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0}}.passed{{color:#176b38}}.failed{{color:#b42318}}.unknown,.partial{{color:#946200}}section{{margin:28px 0}}code{{overflow-wrap:anywhere}}</style>
<h1>Continuous Software Assurance</h1><p>{esc(identity['repository'])} · Run {esc(identity['run_id'])} · <code>{esc(identity['commit'])}</code></p>
<p><strong>Evidence assessment: {esc(assessment.upper())}</strong> · Matrix: {esc(matrix)}. This is a scoped evidence report, not a release or merge approval.</p>
<div class="cards">{cards}</div><p>Measured check execution: {performance["sum_check_duration_seconds"]} s across {performance["timed_checks"]} checks (sum, not elapsed workflow time).</p><p>{nav}<a href="assurance.json">Machine-readable evidence</a> · <a href="{esc(run_url)}">GitHub Actions and original artifacts</a></p>
{''.join(sections)}</html>"""
(out / "index.html").write_text(page)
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
if issues or (matrix != "success" and not counts.get("failed")):
    raise SystemExit("Missing, inconsistent, or unexplained upstream evidence")
