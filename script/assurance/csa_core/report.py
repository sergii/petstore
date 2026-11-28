"""Aggregate evidence without filesystem, provider or application dependencies."""
import collections
from .evidence import IDENTITY_KEYS, MODES, SCHEMA_VERSION, validate_evidence

def validate_catalog(catalog):
    if not isinstance(catalog, list) or not catalog:
        raise ValueError("A nonempty check catalog is required")
    ids = []
    for check in catalog:
        if not isinstance(check, dict) or not all(
            isinstance(check.get(key), str) and check[key].strip() for key in ("id", "label", "mode")
        ) or check["mode"] not in MODES:
            raise ValueError("Invalid catalog entry")
        ids.append(check["id"])
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate catalog IDs")
    return ids

def aggregate(catalog, evidence, identity, matrix_result, metrics=None, input_issues=None):
    ids = validate_catalog(catalog)
    if set(identity) != set(IDENTITY_KEYS) or not all(isinstance(v, str) and v for v in identity.values()):
        raise ValueError("Invalid run identity")
    if matrix_result not in ("success", "failure", "cancelled", "skipped", "unknown"):
        raise ValueError("Invalid upstream result")
    if not isinstance(evidence, list):
        raise ValueError("Evidence must be a list")
    issues = list(input_issues or [])
    grouped = collections.defaultdict(list)
    for record in evidence:
        if not isinstance(record, dict) or not isinstance(record.get("check_id"), str):
            issues.append("Malformed evidence record")
            continue
        cid = record["check_id"]
        if cid not in ids:
            issues.append(f"Unexpected evidence: {cid}")
            continue
        grouped[cid].append(record)
    results = []
    valid_metrics = {}
    for check in catalog:
        cid = check["id"]
        try:
            candidates = grouped[cid]
            if len(candidates) != 1:
                raise ValueError(f"Expected one evidence record, found {len(candidates)}")
            entry = validate_evidence(candidates[0], check, identity)
            if metrics is not None and cid in metrics:
                valid_metrics[cid] = metrics[cid]
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            entry = {"check_id": cid, "label": check["label"], "status": "unknown", "detail": str(error)}
            issues.append(cid)
        results.append(entry)
    counts = dict(collections.Counter(row["status"] for row in results))
    assessment = ("failed" if counts.get("failed") or matrix_result == "failure" else
                  "unknown" if issues or matrix_result != "success" else
                  "incomplete" if any(counts.get(s) for s in ("partial", "not_configured")) else "passed")
    timed = [row for row in results if "check_duration_seconds" in row]
    performance = {"timed_checks": len(timed),
                   "sum_check_duration_seconds": sum(row["check_duration_seconds"] for row in timed),
                   "slowest_checks": sorted(timed, key=lambda row: row["check_duration_seconds"], reverse=True)[:5],
                   "scope": "Check command, including tool installation; excludes runner setup and artifact upload; not workflow wall time."}
    return {"schema_version": SCHEMA_VERSION, **identity, "matrix_result": matrix_result,
            "performance": performance, "assessment": assessment, "counts": counts,
            "checks": results, "metrics": valid_metrics, "evidence_issues": issues}

def reporting_ok(report):
    return not report["evidence_issues"] and (
        report["matrix_result"] == "success" or
        report["matrix_result"] == "failure" and bool(report["counts"].get("failed"))
    )
