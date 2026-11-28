# Continuous Software Assurance (preview)

This is an opt-in PR visualization experiment, not a new required merge gate.
The existing CI and system benchmark workflows remain unchanged.

The workflow uses a matrix to display eight assurance domains and five
software verification subgroups. GitHub renders them as named jobs, not a
custom collapsible tree. Each executed job uploads a distinct
`csa-<check-id>-evidence` artifact containing a JSON result and log.

| Domain | Implemented scope |
| --- | --- |
| RA | Gherkin specification inventory only; no requirements validation |
| AA | Zeitwerk autoload consistency |
| CA | Ruby syntax |
| SV/BV | Existing Selenium business system tests |
| SV/IV | Existing model and HTTP integration tests |
| SV/PV | Seeded generated price property checks |
| SV/QV | Not configured |
| SV/VV | Not configured |
| SA | Frozen dependency check only |
| DA | Rails production asset compilation and boot |
| OA | Not applicable to this PR demo |
| DCA | Markdown relative links and source diff; no rendered site |

Green inventory jobs mean the inventory command succeeded, not that
unimplemented controls passed. Setup failures may prevent evidence creation;
GitHub job failure remains visible. No aggregate assurance gate is enabled.
Docker, mobile clients, an independent API contract, real Gherkin execution,
mutation, security audits and reproducible builds are not claimed.
The additional workflow intentionally duplicates selected baseline checks
for visual comparison; consolidate only after reviewing the experiment.
