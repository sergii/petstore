"""Execute a trusted, explicit argv and emit the existing evidence contract."""
import json
import os
import signal
import subprocess
import time
from pathlib import Path
from .evidence import build_evidence
from .report import validate_catalog

def run_check(check, identity, argv, cwd, out, timeout_seconds, env=None):
    validate_catalog([check])
    build_evidence(check, identity, 0, 0)
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and "\0" not in a for a in argv) or not argv[0]:
        raise ValueError("A nonempty command argument vector is required")
    if type(timeout_seconds) is not int or timeout_seconds <= 0:
        raise ValueError("Timeout must be a positive integer")
    cwd = Path(cwd).resolve(strict=True)
    if not cwd.is_dir():
        raise ValueError("Working directory is not a directory")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "check.log"
    evidence_path = out / "evidence.json"
    if log_path.exists() or evidence_path.exists():
        raise ValueError("Refusing to overwrite previous evidence")
    started = time.monotonic()
    with log_path.open("xb") as log:
        try:
            process = subprocess.Popen(argv, cwd=cwd, env=env, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=(os.name == "posix"))
            try:
                code = process.wait(timeout=timeout_seconds)
                code = 128 - code if code < 0 else code
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    process.kill()
                process.wait()
                log.write(b"\nCSA: check timed out.\n")
                code = 124
        except OSError as error:
            log.write(f"CSA: process startup failed ({type(error).__name__}).\n".encode())
            code = 127
    record = build_evidence(check, identity, code, int(time.monotonic() - started))
    with evidence_path.open("x", encoding="utf-8") as evidence:
        json.dump(record, evidence, indent=2)
        evidence.write("\n")
    return record
