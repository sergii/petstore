"""Present tool-produced results in native GitHub Job Summary."""
import json
import re
import sys
from pathlib import Path
from github_reporting import annotation, summary

root = Path("tmp/assurance")
kind = sys.argv[1]

def read(name):
    return json.loads((root / name).read_text())

def log(name):
    return (root / name).read_text(errors="replace")

def minitest(name):
    text = log(name)
    matches = re.findall(r"(\d+) runs, (\d+) assertions, (\d+) failures, (\d+) errors, (\d+) skips", text)
    if not matches:
        raise ValueError("Minitest totals missing")
    rows = list(zip(("Runs", "Assertions", "Failures", "Errors", "Skips"), matches[-1]))
    for seed, samples in re.findall(r"Property seed=(\d+); generated/boundary cases=(\d+)", text):
        rows.extend([("Property seed", seed), ("Generated/boundary cases", samples)])
    return rows

try:
    if kind in ("minitest", "selenium", "domstride", "properties"):
        summary(kind.capitalize(), ["Metric", "Result"], minitest(f"{kind}.log"))
    elif kind in ("rspec", "gherkin"):
        data = read(f"{kind}.json")
        totals = data["summary"]
        summary(kind.upper(), ["Metric", "Result"], [
            ("Examples", totals["example_count"]), ("Failures", totals["failure_count"]),
            ("Pending", totals["pending_count"]), ("Duration (s)", round(totals["duration"], 3))
        ])
        for example in data["examples"]:
            if example["status"] == "failed":
                annotation("error", example["full_description"], example["file_path"], example["line_number"])
    elif kind == "accessibility":
        rows = []
        for name in ("marketplace", "sign-in", "registration"):
            data = read(f"axe-{name}.json")
            rows.append((name, len(data["passes"]), len(data["violations"]), len(data["incomplete"])))
            for item in data["violations"]:
                annotation("error", f"{name}: {item['id']} ({item['impact']})")
        summary("Accessibility", ["Page", "Passed rules", "Violations", "Manual review"], rows,
                "Automated axe-core results on three pages; not a WCAG conformance claim.")
    elif kind == "coverage":
        rows = []
        for suite in ("minitest", "rspec"):
            text = log(f"coverage-{suite}.log")
            line = re.findall(r"Line coverage: (\d+ / \d+ \([\d.]+%\))", text)
            branch = re.findall(r"Branch coverage: (\d+ / \d+ \([\d.]+%\))", text)
            rows.append((suite, line[-1] if line else "Unavailable", branch[-1] if branch else "Unavailable"))
        summary("SimpleCov", ["Suite", "Line coverage", "Branch coverage"], rows,
                "Separate suites, not combined; browser and benchmark tests excluded. No coverage threshold.")
    elif kind == "mutation":
        text = log("mutant.log")
        rows = []
        for field in ("Mutations", "Kills", "Alive", "Timeouts", "Runtime", "Coverage"):
            matches = re.findall(r"^" + field + r":\s+([^\r\n]+)", text, re.MULTILINE)
            rows.append((field, matches[-1] if matches else "Unavailable"))
        summary("Mutant", ["Metric", "Result"], rows,
                "Subject: ListingsController#index only. No whole-application mutation score.")
    else:
        raise ValueError("Unknown report")
except (OSError, ValueError, KeyError, TypeError) as error:
    summary("Report unavailable", ["Tool", "Reason"], [(kind, type(error).__name__)],
            "See the check step and its logs for the original outcome.")
    annotation("warning", f"{kind}: reporting data incomplete ({type(error).__name__})")
