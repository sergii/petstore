"""Evidence contract shared by producers and consumers; no environment I/O."""

SCHEMA_VERSION = "0.1"
MODES = {"check": "passed", "partial": "partial", "not_configured": "not_configured",
         "not_applicable": "not_applicable"}
IDENTITY_KEYS = ("repository", "commit", "run_id", "run_attempt", "event")

def status_for(mode, exit_code):
    if mode not in MODES:
        raise ValueError("Unknown check mode")
    if type(exit_code) is not int or exit_code < 0:
        raise ValueError("Invalid exit code")
    return "failed" if exit_code else MODES[mode]

def build_evidence(check, identity, exit_code, duration_seconds, log="check.log"):
    if set(identity) != set(IDENTITY_KEYS) or not all(isinstance(v, str) and v for v in identity.values()):
        raise ValueError("Invalid run identity")
    if type(duration_seconds) is not int or duration_seconds < 0:
        raise ValueError("Invalid check duration")
    return {"schema_version": SCHEMA_VERSION, "check_id": check["id"], "label": check["label"],
            "status": status_for(check["mode"], exit_code), "exit_code": exit_code,
            "check_duration_seconds": duration_seconds, **identity, "log": log}

def validate_evidence(data, check, identity):
    expected = build_evidence(check, identity, data["exit_code"], data["check_duration_seconds"])
    if any(data.get(key) != value for key, value in expected.items()):
        raise ValueError("Evidence identity, schema or status mismatch")
    return {"check_id": check["id"], "label": check["label"], "status": expected["status"],
            "check_duration_seconds": expected["check_duration_seconds"],
            "detail": f"Exit code {expected['exit_code']}; check execution {expected['check_duration_seconds']} s"}
