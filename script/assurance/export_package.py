"""Export a standalone CSA preview without application source or Git history."""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def export(destination):
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError("Export directory must not already exist")
    destination.mkdir(parents=True)
    package = destination / "src/csa_core"
    shutil.copytree(ROOT / "script/assurance/csa_core", package,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(ROOT / "assurance/schemas", package / "schemas")
    adapter = (ROOT / "script/assurance/reusable.py").read_text()
    (package / "github.py").write_text(adapter)
    workflow = (ROOT / ".github/workflows/csa-reusable.yml").read_text()
    workflow = workflow.replace("      core_ref:\n", """      core_repository:
        description: Public repository containing the standalone CSA source
        required: true
        type: string
      core_ref:
""")
    workflow = workflow.replace("repository: sergii/petstore", "repository: ${{ inputs.core_repository }}")
    workflow = workflow.replace("sparse-checkout: script/assurance", "sparse-checkout: src/csa_core")
    workflow = workflow.replace("python3 .csa-engine/script/assurance/reusable.py",
                                "PYTHONPATH=.csa-engine/src python3 -m csa_core.github")
    workflows = destination / ".github/workflows"
    workflows.mkdir(parents=True)
    (workflows / "csa-reusable.yml").write_text(workflow)
    for name in ("pyproject.toml", "README.md", "smoke.py"):
        shutil.copyfile(ROOT / "script/assurance/distribution" / name, destination / name)
    print(f"Standalone source exported: {destination}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    export(parser.parse_args().destination)
