import json
from pathlib import Path

def validate(root=Path(".")):
    policy = json.loads((root / "assurance/execution-policy.json").read_text())
    catalog = json.loads((root / "script/assurance/check_catalog.json").read_text())
    ids = [entry["id"] for entry in catalog]
    profiles = policy["profiles"]
    expected_profiles = {"local", "pre_commit", "pre_push", "pull_request",
                         "merge_candidate", "post_merge", "scheduled", "release",
                         "deploy", "production"}
    if policy["schema_version"] != "0.1" or set(profiles) != expected_profiles:
        raise ValueError("Invalid policy schema or profile names")
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate check identifiers")
    if profiles["pull_request"]["checks"] != ids:
        raise ValueError("PR policy must cover the entire check catalog")
    for name in ("local", "pre_push", "merge_candidate", "scheduled"):
        checks = profiles[name]["checks"]
        if len(checks) != len(set(checks)) or not set(checks).issubset(ids):
            raise ValueError(f"Invalid check list: {name}")
    if profiles["pre_push"]["checks"] != profiles["local"]["checks"]:
        raise ValueError("Local and pre-push fast profiles diverge")
    for name in ("merge_candidate", "scheduled", "release"):
        if profiles[name]["state"] != "planned":
            raise ValueError(f"Profile {name} needs an implementation before activation")
    return policy

if __name__ == "__main__":
    validate()
    print("Execution policy matches check catalog.")
