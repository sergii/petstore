# Continuous Software Assurance taxonomy v0.1

Working taxonomy for organizing native CI checks, not an external standard,
a maturity score, a new runtime, or a mandatory checklist for every project.
The eight domains are reporting categories, not sequential pipeline stages.
This document separates candidate capabilities from the Pet Store pilot.

## Classification rules

- Classify a check by its primary assurance question, not by tool name.
- Record secondary concerns in documentation or metadata when necessary.
- A check may contribute evidence to several domains without running twice.
- Execution stage (local, PR, merge candidate, main, release, deployment,
  scheduled, production) is independent of the assurance domain.
- Scope (component, integration, system), technique (example, property,
  static, dynamic, mutation), target and risk are independent dimensions.
- A passing job confirms only its configured assertions. Missing checks,
  partial coverage, and genuine not-applicable cases are distinct.
- Security, privacy, accessibility, compliance, risk and evidence provenance
  are cross-cutting concerns. For example, SAST belongs to CA, dependency
  vulnerabilities to SA, security behavior tests to SV, runtime alerts to OA.
- Do not add placeholder green checks for capabilities that are not implemented.
- A required check name is an interface to branch protection; rename with care.

## Capability catalog and Pet Store scope

Status legend: **Configured** = executable check exists (not necessarily
passing); **Partial** = explicitly limited check exists; **Gap** = candidate
not implemented; **N/A** = no applicable target in the present application.
Gap does not automatically mean a merge blocker. Requirements and risk
determine which capabilities should become required.

### 01 Requirements Assurance (RA)

Question: Are we solving the right problem with sufficiently clear requirements?

| Capability | Pet Store scope |
| --- | --- |
| Requirements inventory | Partial: Gherkin feature/scenario inventory |
| Completeness and consistency review | Gap: human/domain review |
| Acceptance criteria and traceability | Partial: executable scenarios exist; no formal requirement-to-test mapping |
| Business and stakeholder validation | Gap: approval and requirement-change review |

Executable scenario results belong to SV/BV. RA concerns whether the
specified behavior is appropriate, not whether the implementation passes it.

### 02 Architecture Assurance (AA)

Question: Does the system structure satisfy its declared architectural constraints?

| Capability | Pet Store scope |
| --- | --- |
| Namespace and autoload consistency | Configured: Zeitwerk |
| Module boundaries and dependency direction | Gap: no declared boundaries or dependency rules |
| Dependency cycles and component coupling | Gap: no declared constraints |
| Architectural decision/contract conformance | Gap: no enforceable ADR rules |
| Architecture fitness functions | Gap: architecture-specific assertions |

A performance budget that measures user-visible latency belongs primarily
to SV/QV; a constraint on architectural dependencies belongs to AA.

### 03 Code Assurance (CA)

Question: Does source code meet declared static correctness and safety rules?

| Capability | Pet Store scope |
| --- | --- |
| Syntax validation | Configured: Ruby 4.0.10 and shell syntax |
| Static lint and coding rules | Configured: RuboCop lint-only, not a style gate |
| Static typing | Gap: no type contract selected |
| Static application security | Configured: Brakeman |
| Secret detection | Configured: Gitleaks snapshot and PR history |
| Static complexity/maintainability | Gap: no agreed limits |

Runtime behavior checks, even security-related ones, belong primarily to SV.
A scanner warning is not automatically proof of an exploitable vulnerability.

### 04 Software Verification (SV)

Question: Does the software behave correctly and meet its quality attributes?

| Subgroup | Capability | Pet Store scope |
| --- | --- | --- |
| BV - Behavioral Verification | Business acceptance, executable scenarios | Configured: Turnip |
| BV | User journeys in a real browser | Configured: Selenium and Domstride |
| BV | External consumer contract acceptance | N/A for independently released consumers; no such consumer defined |
| IV - Implementation Verification | Unit, model, request, integration, component/system behavior | Configured: full non-system Minitest suite and RSpec; scope varies by test |
| IV | API and persistence integration | Partial: Rails request/database behavior, no separate external API contract |
| PV - Property Verification | Invariants and generated inputs | Configured: seeded listing-price property |
| PV | Stateful, metamorphic and broader generated testing | Gap: no additional properties defined |
| QV - Quality Attribute Verification | Accessibility | Configured: axe-core on three pages; not full WCAG conformance |
| QV | Performance and capacity budgets | Gap: System Benchmark exists separately, no product performance budget |
| QV | Dynamic security, resilience and reliability | Gap: no dedicated suite or fault model |
| QV | Compatibility | Partial: two browser drivers, not a browser/device compatibility matrix |
| VV - Verification of Verification | Coverage evidence | Configured: separate Minitest/RSpec reports; no threshold; browser excluded |
| VV | Mutation adequacy | Configured: scoped ListingsController#index experiment |
| VV | Flakiness, repeatability, isolation, assertion quality | Gap: no dedicated assurance policy |

VV is second-order: it assesses verification evidence and tests themselves.
Coverage is not a correctness score. Mutation score is scoped to the
selected subject and operators. Regression is a purpose of repeatable
tests, not a separate subgroup or directory. BV and IV may use the same
test framework and may overlap; classify by the primary question.

### 05 Supply Chain Assurance (SA)

Question: Can we trust the dependencies and artifacts that enter the system?

| Capability | Pet Store scope |
| --- | --- |
| Locked dependency availability | Partial: frozen bundle check, tool-only locks not frozen |
| Dependency vulnerability audit | Configured: Bundler Audit for application dependencies |
| License compliance | Gap: no policy |
| SBOM and dependency inventory | Gap: no SBOM |
| Integrity, signatures and provenance | Gap: no attestation policy |
| Independent reproducible build | Gap: no independent build comparison |
| Base image and OS-package security | Gap: no image vulnerability scan |

Building an image belongs to DA; establishing its integrity, provenance
and dependency trust belongs to SA. A green audit is not proof that every
dependency is safe.

### 06 Delivery Assurance (DA)

Question: Can this change be built, configured and delivered safely?

| Capability | Pet Store scope |
| --- | --- |
| Frontend/assets build | Configured: production asset compilation |
| Application boot | Configured: production Rails boot |
| Production container build and runtime smoke | Configured: non-root, health, marketplace and CSS |
| Test environment compatibility | Partial: actual CI runs; no separate environment contract |
| Configuration validation | Gap: no declared configuration schema |
| Migration safety and upgrade path | Gap: fresh database preparation is not production migration verification |
| Artifact promotion and deployment | N/A: no deployment target |
| Rollback readiness | N/A: no deployed release |

Do not require Docker for projects that do not deliver Docker images.

### 07 Operational Assurance (OA)

Question: Does the deployed system satisfy operational objectives?

| Capability | Pet Store scope |
| --- | --- |
| Availability, latency and error SLOs | N/A: no deployed target |
| Observability and alert delivery | N/A |
| Runtime business/data invariants | N/A |
| Backup restore and disaster recovery | N/A |
| Incident response and operational readiness | N/A |

The PR workflow is skipped, not passed. Future production checks need
real telemetry and an authorized test target. Pre-release recovery
exercises can also contribute to DA.

### 08 Documentation Assurance (DCA)

Question: Are documentation and executable examples usable and current?

| Capability | Pet Store scope |
| --- | --- |
| Documentation source and relative links | Partial: lightweight Markdown link check, no anchor validation |
| Rendered documentation build | Configured: before/after HTML pages |
| External links and anchors | Gap: no check |
| API and code example accuracy | Gap: no executable examples contract |
| Architecture diagrams and documentation drift | Gap: no automated consistency rule |
| Documentation review and ownership | Gap: no explicit review policy |

Rendered previews aid human review; they do not prove factual correctness.

## Native CI naming convention

- Workflow: `NN Domain Name`, e.g. `04 Software Verification`.
- SV job: `BV / Executable Gherkin`, `IV / RSpec`, etc.
- Other jobs: concise capability name with tool in parentheses where useful.
- Artifact: `NN-check-identifier`.
- Use explicit partial scope in job names or native step summaries.
- Do not assume alphabetical job order, arbitrary nested collapsible
  subgroups, or tri-state partial results in GitHub's native UI.
- Keep the existing job names stable unless a naming migration is agreed.

## Prioritized Pet Store review

1. Resolve Brakeman warnings and Mutant survivors with evidence, not suppression.
2. Review the required check names before replacing the baseline CI workflow.
3. Document accepted requirement scenarios and architectural constraints.
4. Decide whether the production image requires a vulnerability scan/SBOM.
5. Define migration safety and configuration checks only after the deployment
   contract is clear. Avoid inventing production targets or quality thresholds.
6. Retain selective System Benchmark; define a product performance budget
   separately if justified.

This catalog does not add jobs or change merge requirements. It is intended
to guide the next small, project-specific changes to the native workflows.

## Verified baseline

For commit dec8364abce47073716893a5fe3ac5cd7f8cc903:
19 successful assurance jobs, two failed (Brakeman and Mutant), and one
skipped (OA). All migrated Minitest/Selenium/Domstride checks passed.
System Benchmark also passed. See
[Software Verification](https://github.com/sergii/petstore/actions/runs/46202179953)
and [Code Assurance](https://github.com/sergii/petstore/actions/runs/46202179911).
The counts describe check execution, not the fraction of total assurance
capabilities covered.
