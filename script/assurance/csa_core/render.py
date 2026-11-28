"""Provider-neutral HTML renderer. All supplied text is escaped."""
import collections
import html
import json
from urllib.parse import urlsplit

def esc(value):
    return html.escape(str(value), quote=True)

def render_html(report, links=(), run_url=None):
    for _, href in links:
        parsed = urlsplit(href)
        if parsed.scheme or parsed.netloc or href.startswith(("/", "\\")) or ".." in parsed.path.split("/"):
            raise ValueError("Report attachment links must be relative")
    if run_url and urlsplit(run_url).scheme != "https":
        raise ValueError("Run URL must use HTTPS")
    identity = report
    results = report["checks"]
    metrics = report["metrics"]
    counts = report["counts"]
    assessment = report["assessment"]
    matrix = report["matrix_result"]
    performance = report["performance"]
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
    cards = "".join(f'<div><strong>{counts.get(key, 0)}</strong><span>{label}</span></div>' for key, label in labels.items())
    nav = "".join(f'<a href="{esc(href)}">{esc(title)}</a> · ' for title, href in links)
    source_link = f' · <a href="{esc(run_url)}">Original run and artifacts</a>' if run_url else ""
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>Continuous Software Assurance</title>
    <style>body{{font:15px/1.55 system-ui;color:#20242c;max-width:1120px;margin:36px auto;padding:0 20px}}h1{{font-size:30px}}h2{{font-size:19px}}a{{color:#245ca5}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px}}.cards div{{border:1px solid #ddd;border-radius:8px;padding:14px}}.cards strong,.cards span{{display:block}}.cards strong{{font-size:27px}}table{{width:100%;border-collapse:collapse;table-layout:auto}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #ddd;vertical-align:top}}th{{font-size:12px;color:#555}}pre{{font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0}}.passed{{color:#176b38}}.failed{{color:#b42318}}.unknown,.partial{{color:#946200}}section{{margin:28px 0}}code{{overflow-wrap:anywhere}}</style>
    <h1>Continuous Software Assurance</h1><p>{esc(identity['repository'])} · Run {esc(identity['run_id'])} · <code>{esc(identity['commit'])}</code></p>
    <p><strong>Evidence assessment: {esc(assessment.upper())}</strong> · Matrix: {esc(matrix)}. This is a scoped evidence report, not a release or merge approval.</p>
    <div class="cards">{cards}</div><p>Measured check execution: {performance["sum_check_duration_seconds"]} s across {performance["timed_checks"]} checks (sum, not elapsed workflow time).</p><p>{nav}<a href="assurance.json">Machine-readable evidence</a>{source_link}</p>
    <h2>Evidence issues</h2><pre>{esc(json.dumps(report.get('evidence_issues', []), indent=2))}</pre>{''.join(sections)}</html>"""
    return page
