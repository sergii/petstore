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
| CA | Ruby syntax; RuboCop lint; Brakeman SAST |
| SV/BV | Existing Selenium business system tests |
| SV/IV | Existing Minitest model and HTTP integration tests; independent RSpec request job |
| SV/PV | Seeded generated price property checks |
| SV/QV | Not configured |
| SV/VV | SimpleCov line/branch baseline; targeted Mutant experiment |
| SA | Frozen dependency check; Bundler Audit advisory scan |
| DA | Rails production asset compilation and boot; production Docker image build and HTTP smoke |
| OA | Not applicable to this PR demo |
| DCA | Markdown relative links and source diff; no rendered site |

Green inventory jobs mean the inventory command succeeded, not that
unimplemented controls passed. Setup failures may prevent evidence creation;
GitHub job failure remains visible. No aggregate assurance gate is enabled.
Mobile clients, an independent API contract, real Gherkin execution,
full-suite mutation, secret scanning and reproducible builds are not claimed.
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
