import collections

GATE_EXPECTED = {"check": "passed", "partial": "partial", "not_applicable": "not_applicable"}

def evaluate(policy, catalog, report, identity, matrix_result, report_result):
    failures = []
    if policy.get("schema_version") != "0.1" or not isinstance(policy.get("id"), str) or not policy["id"].strip():
        raise ValueError("Unsupported gate policy")
    configured = policy["checks"]
    ids = [item["id"] for item in catalog]
    if len(ids) != len(set(ids)) or set(configured) != set(ids):
        raise ValueError("Gate policy must enumerate every check exactly once")
    for item in catalog:
        rule = configured[item["id"]]
        if rule["expect"] != GATE_EXPECTED.get(item["mode"]):
            raise ValueError("Gate policy differs from catalog scope: " + item["id"])
        if rule["expect"] != "passed" and not str(rule.get("reason", "")).strip():
            raise ValueError("A limited scope requires an explicit reason")
    if matrix_result != "success":
        failures.append(f"Assurance matrix: {matrix_result}")
    if report_result != "success":
        failures.append(f"Report job: {report_result}")
    if report.get("schema_version") != "0.1" or any(report.get(key) != value for key, value in identity.items()):
        failures.append("Report identity or schema mismatch")
    if report.get("matrix_result") != matrix_result:
        failures.append("Matrix result mismatch")
    if report.get("evidence_issues"):
        failures.append("Report contains evidence integrity issues")
    if report.get("assessment") not in ("passed", "incomplete"):
        failures.append("Evidence assessment is not successful within scope")
    rows = report["checks"]
    counts = collections.Counter(row["check_id"] for row in rows)
    if set(counts) != set(ids) or any(n != 1 for n in counts.values()):
        failures.append("Missing, duplicate or unexpected check records")
    status_counts = dict(collections.Counter(row["status"] for row in rows))
    if report.get("counts") != status_counts:
        failures.append("Evidence status counts mismatch")
    by_id = {row["check_id"]: row for row in rows}
    for item in catalog:
        cid = item["id"]
        row = by_id.get(cid)
        if not row:
            failures.append(f"{cid}: missing evidence")
            continue
        expected = configured[cid]["expect"]
        if row.get("label") != item["label"] or row.get("status") != expected:
            failures.append(f"{cid}: expected {expected}; observed {row.get('status', 'unknown')}")
        duration = row.get("check_duration_seconds")
        if type(duration) is not int or duration < 0:
            failures.append(f"{cid}: missing or invalid execution duration")
    return failures
