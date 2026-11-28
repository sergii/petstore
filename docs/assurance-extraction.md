# CSA extraction boundary

Status: in-repository core, generic report engine and offline CLI; not a published framework.

| Layer | Responsibility | Current location |
| --- | --- | --- |
| Core | Evidence contract and validation, aggregation, generic HTML rendering, scoped policy evaluation | `script/assurance/csa_core/` |
| Provider adapter | GitHub run identity, matrix result, artifact transport, summaries | `evidence.py`, `gate.py`, workflow |
| Report adapter | Artifact collection, Rails/tool metric readers, attachment copying | `report.py` |
| Project profile | Expected checks, scope, commands, execution policy | `assurance/`, `check_catalog.json`, `check.sh` |
| Tool adapters | Rails, Selenium, RSpec, Mutant, Docker, Gitleaks | `script/assurance/` |

Evidence, aggregation, rendering and policy evaluation are standard-library pure functions. CLI and runner are I/O adapters in the same package; they do not depend on Rails or GitHub APIs. The provider adapter supplies run identity
and observed job outcomes. A project defines its own policy identifier.
The wire schema stays at 0.1 for this extraction. The gate still requires
the actual matrix and report jobs to pass.

Next extraction steps: validate the contracts and runner in CI, reusable GitHub workflows, then a second repository before publishing a separate package.
Do not copy Pet Store check IDs or business rules into the core.

## Open reference-application findings

- Brakeman reports four warnings. Three diagnostic-process warnings need
  a reviewed disposition; HEAD/GET return-path semantics need a product
  decision. No scanner suppressions have been added.
- Mutant remains red (81/91 in run 46191217444). Fixed seed has not
  eliminated observed variation. Several survivors appear equivalent for
  normal scalar form input, but the accepted parameter domain has not
  been formalized. Do not claim full mutation adequacy.
- Tool-only lockfiles are not frozen; trusted gate policy and branch
  protection are not configured. The PR remains a preview, not release approval.

Docker cache measurements: see [cache experiment](../assurance/measurements/2026-11-28-docker-cache.json).

## Offline CLI

The core aggregates plain JSON evidence records without provider I/O. The
renderer receives optional attachment links and an optional HTTPS run URL.
The GitHub adapter retains tool-specific metric readers and artifact copying.
The CLI is callable outside the repository working directory and does not
require Rails, GitHub credentials or a network connection.

```sh
bin/csa --help
bin/csa validate --catalog catalog.json --identity identity.json --evidence record.json
bin/csa report --catalog catalog.json --identity identity.json --evidence records.json --matrix-result success --out report
bin/csa gate --catalog catalog.json --identity identity.json --policy policy.json --report report/assurance.json --matrix-result success --report-result success --out decision.json
```

Input files must be supplied by the caller. The identity JSON contains
repository, commit, run_id, run_attempt and event strings. Report evidence
is an array; validation accepts one record. Upstream outcomes are explicit
caller assertions, not fetched or independently authenticated by the CLI.
Validation exit 0 means contract validity, not test success. Report exit 0
means report generation with consistent evidence, including genuine failed
checks; exit 2 indicates incomplete/inconsistent inputs. Gate exit 0 means
allowed within scope, 1 blocked, 2 invalid input. Invalid CLI input does not
authorize anything. The CLI also executes an explicit trusted command via the runner described below.
Seven tests include an offline subprocess round trip from another directory,
missing/duplicate/unexpected evidence and escaped HTML.

## JSON contracts and generic runner

Six JSON Schema Draft 2020-12 contracts live in `assurance/schemas/`:
identity, catalog, evidence, report, gate-policy and gate-decision. CI uses
jsonschema 4.23.0 in a separate contract-test step; runtime remains
standard-library-only. Schema validity covers wire shape, while the core
checks cross-record identity, uniqueness and policy semantics. The schemas
do not authenticate evidence. The validator dependency is test-only and its
transitive dependencies are not frozen yet.

```sh
bin/csa run --catalog catalog.json --identity identity.json --check example --out evidence/example --timeout 60 -- python3 -m unittest
```

The command is explicit argv, not an implicit shell expression. The caller
must trust it, the working directory and inherited environment. The runner
records output and monotonic elapsed seconds, preserves nonzero exit codes,
uses 124 for timeouts and 127 for process startup errors, and refuses to
overwrite existing evidence. On POSIX, timeouts kill the process group;
on other systems only the child is killed. Output is captured to a file,
not streamed live. No sandbox or secret redaction is provided by the runner;
tool adapters remain responsible for sanitized output.

GitHub now calls the same runner with the existing project check.sh and a
1200-second timeout, preserving the 25-minute outer job timeout and original
exit code. Logs are replayed at completion. Local hooks remain network-free:
the schema validator is installed only by the separate CI contract step.
Six runner tests and four JSON contract tests are added. No test scope,
gate policy or artifact naming is changed.

## Reusable GitHub workflow pilot

`.github/workflows/csa-reusable.yml` accepts a caller-owned profile and
gate policy plus a pinned core commit. It checks out the caller revision
and the engine separately. The plan builds a matrix from catalog entries;
commands are explicit argv with a timeout and an optional Ruby setup.
Each check runs on a separate runner. Aggregation and the scoped gate
use the same core as Pet Store. Artifacts are namespaced by run attempt.

The reusable workflow is initially tested by TestBench; Pet Store retains
its existing richer workflow and tool metrics. The caller profile may
cover only a subset of domains; it must not claim full assurance. The
caller must pin the workflow and core to the same reviewed commit.
This pilot is not a trusted security boundary: commands and policy are
caller-controlled, and branch protection remains unchanged. No secrets
are inherited or passed explicitly. GitHub-hosted Ubuntu and optional
Ruby setup are the only supported environment profile for this pilot.

## Standalone distribution candidate

TestBench run 46199567068 completed all ten jobs, including an
allowed_within_scope gate. Pet Store run 46199511337 produced its report
and correctly blocked Brakeman and Mutant. Both baseline workflows passed.
This validates the shared engine on two Rails configurations, not on
different programming languages or CI providers.

The source exporter creates a src-layout Python package, six packaged
schemas, installed csa entry point, reusable workflow and standalone smoke
test. The exported workflow takes the core repository as an input instead
of hardcoding Pet Store. The separate package-preview CI builds a wheel,
installs it into a fresh virtual environment and runs positive and
negative round trips outside the repository. Source tarball and wheel are
uploaded only after success. No publication occurs. Distribution name
csa-core-preview is provisional; license and final repository name remain
owner decisions. Pet Store has no detected license, so no license grant is
inferred. Both reference PRs continue to use their existing pinned code.
