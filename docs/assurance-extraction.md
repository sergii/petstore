# CSA extraction boundary

Status: first in-repository extraction, not a published framework.

| Layer | Responsibility | Current location |
| --- | --- | --- |
| Core | Evidence contract and validation, scoped policy evaluation | `script/assurance/csa_core/` |
| Provider adapter | GitHub run identity, matrix result, artifact transport, summaries | `evidence.py`, `gate.py`, workflow |
| Report adapter | HTML/JSON rendering, Rails/tool metric readers | `report.py` |
| Project profile | Expected checks, scope, commands, execution policy | `assurance/`, `check_catalog.json`, `check.sh` |
| Tool adapters | Rails, Selenium, RSpec, Mutant, Docker, Gitleaks | `script/assurance/` |

Core is pure standard-library Python: no GitHub API, Rails, process execution,
filesystem or environment access. The provider adapter supplies run identity
and observed job outcomes. A project defines its own policy identifier.
The wire schema stays at 0.1 for this extraction. The gate still requires
the actual matrix and report jobs to pass.

Next extraction steps: generic report aggregation and CLI, schemas and
contract fixtures, a provider-independent check execution interface,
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
