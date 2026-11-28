# CSA Core preview

Standalone extraction candidate for Continuous Software Assurance. This is
an unpublished preview, not a certified assurance system or release authority.
The temporary distribution name is csa-core-preview. Public release name
and license are pending owner approval; no license grant is implied.

## Local installation

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install .
csa --help
python smoke.py
```

Core uses the Python standard library. It provides explicit command
execution, evidence validation, report aggregation, HTML rendering and
scoped gate evaluation. The packaged schemas describe wire version 0.1.

The caller controls commands, identity and policy. The runner is not a
sandbox, does not redact secrets, and captures logs to files. Evidence
and upstream outcomes are not independently authenticated. Report success
does not imply successful checks. A scoped gate is not branch protection.

The included reusable GitHub workflow accepts a public core repository
and a pinned commit, plus caller-owned profile and gate-policy files.
Use the same reviewed commit for the workflow and core. It supports
GitHub-hosted Ubuntu runners and optional Ruby setup in this pilot.
No Pet Store or TestBench application code is included.

Before public release: choose name and license, review provenance and
security, expand packaging tests, and validate the new repository's
workflow on both reference applications.
