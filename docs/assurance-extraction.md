# CSA extraction boundary

Status: in-repository core, generic report engine and offline CLI; not a published framework.

| Layer | Responsibility | Current location |
| --- | --- | --- |
| Core | Evidence contract and validation, aggregation, generic HTML rendering, scoped policy evaluation | `script/assurance/csa_core/` |
| Provider adapter | GitHub run identity, matrix result, artifact transport, summaries | `evidence.py`, `gate.py`, workflow |
| Report adapter | Artifact collection, Rails/tool metric readers, attachment copying | `report.py` |
| Project profile | Expected checks, scope, commands, execution policy | `assurance/`, `check_catalog.json`, `check.sh` |
| Tool adapters | Rails, Selenium, RSpec, Mutant, Docker, Gitleaks | `script/assurance/` |

Core is pure standard-library Python: no GitHub API, Rails, process execution,
filesystem or environment access. The provider adapter supplies run identity
and observed job outcomes. A project defines its own policy identifier.
The wire schema stays at 0.1 for this extraction. The gate still requires
the actual matrix and report jobs to pass.

Next extraction steps: schemas and contract fixtures, a provider-independent check execution interface,
then validate on a second repository before publishing a separate package.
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
authorize anything. The CLI does not execute project checks yet.
Seven tests include an offline subprocess round trip from another directory,
missing/duplicate/unexpected evidence and escaped HTML.
