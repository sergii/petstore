"""Offline CLI: explicit evidence inputs, no CI environment assumptions."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from .evidence import validate_evidence
from .report import aggregate, reporting_ok
from .render import render_html
from .gate import evaluate
from .runner import run_check

def read(path):
    return json.loads(Path(path).read_text())

def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")

def parser():
    p = argparse.ArgumentParser(prog="csa", description="Offline evidence reporting and scoped policy evaluation")
    p.add_argument("--version", action="version", version="CSA preview 0.1")
    subs = p.add_subparsers(dest="command", required=True)
    for name in ("validate", "report", "gate", "run"):
        sub = subs.add_parser(name)
        sub.add_argument("--catalog", required=True)
        sub.add_argument("--identity", required=True)
        if name == "validate":
            sub.add_argument("--evidence", required=True)
        elif name == "run":
            sub.add_argument("--check", required=True)
            sub.add_argument("--cwd", default=".")
            sub.add_argument("--timeout", type=int, default=600)
            sub.add_argument("--out", required=True)
            sub.add_argument("argv", nargs=argparse.REMAINDER, help="Trusted command after --")
        elif name == "report":
            sub.add_argument("--evidence", required=True, help="JSON array of evidence records")
            sub.add_argument("--matrix-result", required=True, choices=["success", "failure", "cancelled", "skipped", "unknown"])
            sub.add_argument("--out", required=True)
        else:
            sub.add_argument("--report", required=True)
            sub.add_argument("--policy", required=True)
            sub.add_argument("--matrix-result", required=True, choices=["success", "failure", "cancelled", "skipped", "unknown"])
            sub.add_argument("--report-result", required=True, choices=["success", "failure", "cancelled", "skipped", "unknown"])
            sub.add_argument("--out", required=True)
    return p

def main(argv=None):
    args = parser().parse_args(argv)
    try:
        catalog = read(args.catalog)
        identity = read(args.identity)
        if args.command == "run":
            from .report import validate_catalog
            validate_catalog(catalog)
            check = next((c for c in catalog if c["id"] == args.check), None)
            if check is None:
                raise ValueError("Unknown check ID")
            argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
            record = run_check(check, identity, argv, args.cwd, args.out, args.timeout)
            print(f"Check {record['check_id']}: {record['status']} (exit {record['exit_code']})")
            return int(record["exit_code"] != 0)
        if args.command == "validate":
            from .report import validate_catalog
            validate_catalog(catalog)
            evidence = read(args.evidence)
            check = next((c for c in catalog if c["id"] == evidence["check_id"]), None)
            if check is None:
                raise ValueError("Unknown check ID")
            validate_evidence(evidence, check, identity)
            print("Evidence contract valid; this does not mean the check passed.")
            return 0
        if args.command == "report":
            report = aggregate(catalog, read(args.evidence), identity, args.matrix_result)
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            write(out / "assurance.json", report)
            (out / "index.html").write_text(render_html(report))
            print("Evidence assessment: " + report["assessment"])
            return 0 if reporting_ok(report) else 2
        policy_bytes = Path(args.policy).read_bytes()
        policy = json.loads(policy_bytes)
        report = read(args.report)
        from .report import validate_catalog
        from .evidence import IDENTITY_KEYS
        validate_catalog(catalog)
        if set(identity) != set(IDENTITY_KEYS) or not all(isinstance(v, str) and v for v in identity.values()):
            raise ValueError("Invalid run identity")
        failures = evaluate(policy, catalog, report, identity, args.matrix_result, args.report_result)
        decision = {"schema_version": "0.1", **identity, "policy_id": policy["id"],
                    "policy_sha256": hashlib.sha256(policy_bytes).hexdigest(),
                    "scope": policy["scope"], "decision": "blocked" if failures else "allowed_within_scope",
                    "scope_limits": {cid: r["reason"] for cid, r in policy["checks"].items() if r["expect"] != "passed"},
                    "blocking_reasons": failures}
        write(args.out, decision)
        print("Assurance Gate: " + decision["decision"])
        return int(bool(failures))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"CSA input or configuration error: {type(error).__name__}: {error}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
