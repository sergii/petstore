import json
import os
import shutil
import subprocess

def git(*args):
    return subprocess.check_output(["git", *args])

def run():
    subprocess.run(["git", "diff", "--cached", "--check"], check=True)
    paths = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split(b"\0")
    checked = 0
    for raw in filter(None, paths):
        path = os.fsdecode(raw)
        if path.endswith(".rb") or path in ("Gemfile", "Rakefile") or path.startswith("Gemfile.") and not path.endswith(".lock"):
            command = ["ruby", "-c"]
        elif path.endswith(".sh") or path.startswith(".githooks/") or path == "bin/assurance":
            command = ["bash", "-n"]
        elif path.endswith(".json"):
            command = None
        else:
            continue
        # Read the index rather than the potentially different working-tree file.
        data = git("show", ":" + path)
        if path.endswith(".json"):
            json.loads(data)
        else:
            subprocess.run(command, input=data, check=True, stdout=subprocess.DEVNULL)
        checked += 1
    print(f"Pre-commit: staged whitespace and {checked} syntax checks passed.")
    if shutil.which("gitleaks"):
        # Scan the staged diff; never download tooling in a local hook.
        result = subprocess.run(["gitleaks", "git", "--staged", "--redact=100", "--no-banner"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode:
            raise SystemExit("Gitleaks staged scan failed; inspect locally with redaction enabled.")
        print("Pre-commit: staged Gitleaks scan passed.")
    else:
        print("Pre-commit: Gitleaks not installed; authoritative PR scan remains required.")

if __name__ == "__main__":
    run()
