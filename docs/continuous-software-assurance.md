# Continuous Software Assurance (preview)

This is an opt-in PR visualization experiment, not a new required merge gate.
The existing CI retains its test scope; its triggers and dependency cache were optimized. The system benchmark workflow remains unchanged.

The workflow uses a matrix to display eight assurance domains and five
software verification subgroups. GitHub renders them as named jobs, not a
custom collapsible tree. Each executed job uploads a distinct
`csa-<check-id>-evidence` artifact containing a JSON result and log.

| Domain | Implemented scope |
| --- | --- |
| RA | Gherkin specification inventory; execution checked in BV; no independent requirements validation |
| AA | Zeitwerk autoload consistency |
| CA | Ruby syntax; RuboCop lint; Brakeman SAST; Gitleaks secret scanning |
| SV/BV | Existing Selenium business system tests; executable Gherkin via Turnip |
| SV/IV | Existing Minitest model and HTTP integration tests; independent RSpec request job |
| SV/PV | Seeded generated price property checks |
| SV/QV | Automated accessibility checks on three guest pages |
| SV/VV | SimpleCov line/branch baseline; targeted Mutant experiment |
| SA | Frozen dependency check; Bundler Audit advisory scan |
| DA | Rails production asset compilation and boot; production Docker image build and HTTP smoke |
| OA | Not applicable to this PR demo |
| DCA | Markdown relative links, source diff and rendered before/after preview |

Green inventory jobs mean the inventory command succeeded, not that
unimplemented controls passed. Setup failures may prevent evidence creation;
GitHub job failure remains visible. No aggregate assurance gate is enabled.
Mobile clients, an independent API contract,
full-suite mutation, performance budgets and reproducible builds are not claimed.
The additional workflow intentionally duplicates selected baseline checks
for visual comparison; consolidate only after reviewing the experiment.

## Test runners

Minitest remains the baseline (`bin/rails test`, `bin/rails test:system`).
RSpec is a separate test-only runner (`bundle exec rspec`), with its own
GitHub Actions job and JSON report. The first request example checks a search
with no matching listings. No Minitest tests were migrated or removed.
RSpec lock entries were taken from the existing TestBench lockfile and must
pass frozen Bundler installation in CI.

## Production image

```sh
docker build -t petstore:local .
docker volume create petstore-storage
export SECRET_KEY_BASE="$(openssl rand -hex 64)"
docker run --rm -e SECRET_KEY_BASE -v petstore-storage:/rails/storage petstore:local bin/rails db:prepare
docker run --rm -p 127.0.0.1:3000:3000 -e SECRET_KEY_BASE -v petstore-storage:/rails/storage petstore:local
```

Production enforces HTTPS; use a TLS reverse proxy for real deployment.
The CI smoke test simulates the proxy's HTTPS forwarding header only on
localhost. The image excludes test dependencies, uses a non-root user,
precompiles assets and stores SQLite data in the storage volume. Run database
preparation separately before starting the server. No production secrets
are embedded, and the CI image is not pushed to a registry.
Base image and apt inputs are not digest/snapshot pinned; reproducibility
is not verified. No separate Dockerfile.ci is necessary for this experiment.
Host-run tests remain the default; a test image would be useful if OS or
browser dependencies become difficult to reproduce.

## Quality tool baseline

- RuboCop 1.93.0 runs lint cops only; no auto-correction or generated exclusions.
- Brakeman 8.1.1 scans the Rails application and uploads JSON findings.
- Bundler Audit 0.9.3 checks the application lock against an updated advisory database.
- SimpleCov 1.2.0 collects independent line and branch coverage for Minitest and RSpec, without a minimum threshold. System and benchmark coverage is excluded.
- Mutant 0.17.1 targets `ListingsController#index` using its RSpec request examples, with a ten-minute execution timeout. Surviving mutations or tool errors fail the job.

These jobs preserve nonzero exit codes. The experiment does not add branch protection.
Tool-only Gemfiles resolve from the existing application lock and retain the resulting
lock in the evidence artifact. Direct tool versions are pinned, but tool transitive
dependencies are not frozen until a reviewed lockfile is committed. The app lockfile
is unchanged. No security finding or mutation is suppressed.

## First quality baseline (run 46186372849)

- RuboCop: 46 inspected files, three offenses. The two controller assignments
  and benchmark script permissions are addressed without disabling cops.
- Brakeman: four warnings remain under review; none are suppressed. Three
  medium-confidence command-injection warnings are in benchmark/profile scripts
  using process argument arrays and generated paths. Their input boundaries need
  review before deciding whether they are false positives. One weak-confidence
  HTTP verb confusion warning is in authentication: HEAD and GET are treated
  differently when storing a return URL. Do not alter that behavior solely
  to silence the scanner.
- Mutant: 81/91 killed, 10 survived, no timeouts (89.01%). The first reported
  survivor substitutes fetch(:category) for [:category] inside a guard that
  already checks the category value. This is plausibly equivalent; do not
  manufacture a test to kill an equivalent mutation. Additional request tests
  cover title-only search, filter composition, ordering and underscore escaping.
- SimpleCov baseline: Minitest line 77.24%, branch 40.90%; RSpec line 64.13%,
  branch 22.72%. These are distinct suites, not combined coverage.
- Bundler Audit: no known vulnerabilities in the application lockfile at scan time.

RuboCop and Brakeman now print finding locations in the job log as well as
retaining their full JSON reports. No findings are converted to success.

## Second quality baseline (run 46186713091)

- RuboCop passed after the three fixes.
- Mutant: 83/91 killed, eight survived (91.20%); no timeouts.
- All ten RSpec examples passed.
- Brakeman retains the same four warnings. The three process calls in diagnostic
  scripts pass a fixed executable and multiple discrete arguments (not an
  interpolated shell command). The inputs inspected are local runner options,
  integer seeds and generated paths; these are candidate false positives, not
  formally dismissed warnings. HTTP HEAD/GET return-path behavior remains a
  separate review item. No Brakeman ignore entries are introduced.

## Additional checks

- Gitleaks v8.24.3 scans the tracked snapshot and, for PRs, the base-to-HEAD
  commit range. Raw scanner logs and secret-bearing reports are not uploaded;
  evidence contains only rule/location metadata. The scanner image tag is pinned
  by version, not digest. A manual run has snapshot coverage only.
- axe-core 4.14.1 runs in Selenium on the marketplace, sign-in and registration
  pages. The separate assurance script does not change the existing browser
  benchmark suite or its expected test count. JSON reports include violations,
  passes and incomplete/manual-review rules. Automated checks do not prove
  WCAG compliance.
- Mutant now attempts to export detailed surviving mutations via the session
  command, preserving the original mutation exit code.

## Executable specifications (Turnip)

The original listing feature runs via Turnip 4.4.1 and RSpec in a separate
tooling bundle, using Capybara RackTest. The existing four examples
(one happy path and three outline rows) are mandatory; zero examples,
pending examples, or failures fail the check. A field/value header was added
to the original tables for reliable table mapping. No business expectation
was removed.

RackTest submits invalid input directly to Rails, including non-numeric prices
that a native browser may prevent from being submitted. This validates server
behavior, not browser constraint validation. Existing Selenium acceptance
tests still cover JavaScript and browser behavior separately.

The job uploads raw RSpec JSON and a standalone escaped HTML report with
scenario outcomes and feature source. This is a downloadable living-specification
report, not a hosted documentation site. Tooling resolution is not frozen yet.

Run 46187311687 confirmed Gitleaks and axe-core passed. Brakeman and Mutant
remain red. Mutant returned 81/91 after previously reporting 83/91; the
cause of the variation is not yet established. The mutation job now uses
a fixed RSpec seed to make subsequent comparisons more controlled.

## Unified assurance report and documentation preview

Run 46187625718 confirmed all four Turnip examples passed. Mutant measured
82/91 killed (90.10%) with a fixed RSpec seed; the previous variation is
still unresolved.

The report job runs after the assurance matrix, including on failure.
It validates one record per expected check and binds each record to the
repository, tested commit, workflow run, attempt and event. Missing or
inconsistent evidence is unknown, not passed. A failed upstream check
remains failed even if the report itself is generated successfully.
The report is informational, not a new required merge gate.

Download `csa-unified-report`, unzip and open `index.html`. The archive
includes a JSON assessment, a grouped HTML dashboard, a living-specification
report and a rendered Markdown documentation preview with before/after
links. No external hosting, visual pixel diff or general diagram rendering
is implemented. The Markdown renderer is pinned; external links are not
fetched. Coverage remains separate by suite and mutation results retain
their observed scope. Reports are retained for 14 days.

The check catalog is checked against the matrix to detect drift. A partial
rerun may leave earlier-attempt evidence, which is deliberately rejected.
Use a full workflow rerun when generating a fresh complete report.

## Execution policy and local hooks

Run 46188259507 generated the first unified HTML report: 15 passed,
two failed, three partial and one not applicable check. The report job
itself passed. No aggregate gate is active.

The versioned execution policy lives in `assurance/execution-policy.json`.
The PR profile still runs every existing check. No impact-based skipping or
evidence reuse is enabled. The baseline CI runs on PRs, main pushes and manual dispatch.
Merge queue, nightly schedules and release checks are explicitly planned,
not active. Deployment and production checks are not applicable yet.

```sh
bin/assurance policy
bin/assurance local
bin/assurance install-hooks
```

Hook installation is opt-in and refuses to overwrite an existing hooksPath
or existing pre-commit/pre-push hooks. Pre-commit checks staged whitespace
and staged Ruby, JSON and shell syntax. If Gitleaks is installed locally it
also scans staged changes; otherwise the PR scanner remains authoritative.
No network install is performed in hooks.

Pre-push runs the local profile for clean HEAD branch updates. It refuses
dirty tracked or nonignored untracked files to avoid testing different
sources from those pushed. Other ref updates do not claim local evidence.
The fast profile runs Zeitwerk, Ruby syntax, Minitest models/requests,
RSpec and generated price checks. It requires installed dependencies
and a usable local test database; it does not build Docker or run browser
tests. Hooks are bypassable and do not replace CI.

Budgets of five seconds for pre-commit and sixty seconds for pre-push are
targets only. They have not been measured or enforced. No production
artifact is created by these local commands. CI checks the policy catalog
and rejects incomplete PR policies.

## CI optimization baseline

The baseline is recorded in `assurance/measurements/2026-11-28-ci-baseline.json`.
For commit 1e8813e, CSA took 122 seconds wall time and 374 summed job seconds,
including 133 seconds of environment setup. The two baseline CI runs took
101 and 100 summed job seconds. The System Benchmark took 336 seconds wall
time and 1072 summed job seconds. An earlier CSA run took 83 seconds wall
time; runner variance is substantial.

The first optimization keeps every existing test and every CSA check.
Baseline CI runs on pull requests, main pushes and manual dispatch, removing
the duplicate feature-branch push run when a PR is updated. Branches without
a PR no longer get automatic baseline push CI; use local verification or
open a draft PR. The manual workflow becomes available from the default branch
after merge. The baseline uses ruby/setup-ruby Bundler caching instead of
unconditional bundle install, with bundle check still required. CSA uses
shallow checkout except for the secret scan and two documentation comparisons.
Each evidence record now includes measured check command duration and the
unified report ranks its slowest checks. That duration excludes runner setup
and upload but includes tool installation. The historical API measurement
and per-check command duration are distinct metrics.

System Benchmark is intentionally unchanged: it is an independent experiment,
and narrowing its trigger paths or moving it to nightly requires a separate
coverage decision. Docker caching and test consolidation are deferred until
the new baseline is measured. No checks or findings are suppressed.

## Docker cache experiment

The baseline CI optimization was observed in run 46190466038: one PR
workflow rather than two branch/PR workflows, 70 summed job seconds
versus 201 before, and 40 setup seconds versus 129. PR workflow wall
time increased from 58 to 126 seconds, so faster feedback is not proven.
The observation is recorded in `assurance/measurements/2026-11-28-ci-optimization-01.json`.

The Docker check now uses a dedicated Buildx builder and a local BuildKit
layer cache restored through GitHub Actions cache. Keys include OS,
architecture, calendar week, Dockerfile and lockfile hash, and tested SHA.
A previous build within the same week and dependency key can seed a new
commit. Exact cache hits still build/load an image and run the unchanged
non-root, database, HTTP health, marketplace and CSS smoke checks.
The cache is replaced on export rather than continually growing the
local directory. The build refreshes the base image reference with --pull;
cached apt layers can still be stale within a week. This is not a
reproducibility or vulnerability guarantee. The cache holds build layers,
not production secrets or runtime state. No deployment image is published.

Docker evidence records cache state, number of cached BuildKit steps,
build seconds (including local cache import/export and image load), and
smoke seconds. The Actions cache restore/save and builder setup overhead
must also be counted in job-duration comparisons. The unified report
includes these fields. Local execution without a cache path still uses
the original docker build route.

The Docker build context excludes CSA-only sources, hooks, tool-only
Gemfiles and local vendored bundles. The application Gemfile.lock and
production source remain included. All existing smoke assertions remain.
A cold and a warm run must be measured before claiming a net improvement.

## Scoped PR Assurance Gate

The final job evaluates `assurance/gate-policy.json` against the catalog,
unified report, current run identity and actual matrix/report job outcomes.
All configured full checks must pass; missing, duplicate, stale, unknown
or unexpectedly partial evidence blocks the gate. The three limited-scope
checks and one operational N/A have explicit scope reasons. These are not
waivers of failing checks. Brakeman and Mutant remain required, with no
suppression. The gate writes `csa-gate-decision/gate-decision.json` with
the decision, policy SHA-256, scope limitations and blocking reasons.
Twelve unit tests cover the policy evaluator's positive and negative cases.

This gate is a workflow check, not configured as required branch protection.
It does not independently aggregate baseline CI, enforce release policy,
verify evidence cryptographically, or protect policy files from PR edits.
A future required gate needs a trusted policy source, protected changes,
and explicit treatment of baseline CI and merge-queue state. Existing
reports remain available when the gate fails. No repository setting is changed.

## Verified cache and gate, first core extraction

Run 46191217444 restored the BuildKit cache: 21 seconds build, five
seconds smoke, 50 seconds total job and 11 cached steps. The cold run
was 92 seconds total; the original build was 60 seconds total. These
are single observations. Gate unit tests passed and the gate blocked
Brakeman and Mutant as intended.

See [CSA extraction boundary](assurance-extraction.md) for the first
provider-independent core extraction and unresolved findings. The
existing workflow still uses the same evidence format and project
policy. No external package or repository has been created.
