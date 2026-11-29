# Continuous Software Assurance: native GitHub Actions preview

This is a separate draft experiment from the original engine prototype in
PR #4. Eight native workflow names are numbered 01 through 08. The jobs
within Software Verification use BV, IV, PV, QV and VV prefixes. GitHub
controls the presentation and sort order: workflow names group jobs,
but arbitrary nested expandable subgroups are not available.

Each job runs tools directly using native steps, with tool-specific reports
as Actions artifacts. No CSA CLI, Python package, custom evidence collector,
aggregate gate, or external reusable CSA workflow is required. Some tools
use small local helper scripts for reports and smoke tests. Tool-only
dependency locks are resolved during CI as in the previous preview.

Partial inventories are named explicitly; they do not establish full
domain coverage. The Operational Assurance job is intentionally skipped
because there is no deployed target. GitHub may display skipped jobs as
successful for merge rules; this is not production verification.

The original 21 check slots are preserved, with one additional Domstride browser job migrated from baseline CI (21 execute, one is N/A).
Brakeman and Mutant retain their genuine failures; no suppression or
continue-on-error is added. Native Docker build runs without cross-run
BuildKit cache in this simple configuration. System Benchmark is unchanged. The former baseline CI workflow is replaced by the Software Verification workflow: the full default `bin/rails test` suite, Selenium system suite and Domstride setup/doctor/system suite are retained. Software Verification now also runs on pushes to main; the other seven domains remain PR/manual checks. Property testing and coverage deliberately repeat overlapping tests to expose distinct evidence. Feature branch pushes without a PR no longer run baseline CI automatically. No branch protection or repository settings change. Existing required-check configuration could not be read by the integration (403); review and migrate any old `test` and `domstride` required check names before merging.
Manual dispatch becomes available once the workflow exists on the default branch. The engine experiment is preserved in PR #4.

## Taxonomy and coverage

See [CSA taxonomy v0.1](assurance-taxonomy.md) for the eight domain capability catalog, current Pet Store scope, naming conventions, and priorities. It distinguishes configured checks from actual assurance coverage. No new engine or framework is required.

## Finding resolution and CI runtime update

Brakeman reported three local diagnostic CLI command-injection false-positive candidates and one GET/HEAD return-path discrepancy. Three exact fingerprints have documented review notes in `config/brakeman.ignore`; no file or scanner check is excluded. They remain visible in the job summary. The HEAD return path now follows GET, while mutating requests do not become sign-in destinations. Integration tests cover these decisions. Search now uses a single read of each filter, trims the query, avoids a redundant LIKE predicate for blank input, and explicitly escapes literal SQL wildcard characters with `ESCAPE '!'`. Request tests cover the literal characters and blank-query SQL shape. Mutation testing retains the original subject and full failure policy, using a single worker to reduce variation; no survivor is waived or threshold lowered. Actions checkout v5, upload-artifact v6 and setup-node v5 use Node 24 runtimes. The separate System Benchmark keeps its test commands and triggers unchanged but receives the same action runtime updates. CI must verify this change.

## Native GitHub reporting

Verified commit e05d55a: 21 active checks passed, one operational check
skipped, and all five benchmark jobs passed. Mutant killed 82/82 mutations
for ListingsController#index, Brakeman had zero active warnings and three
reviewed fingerprints. GitHub Checks API reported zero annotations.

Each verification job now has its own GitHub Job Summary. The nine jobs
report their actual Minitest/RSpec/Turnip totals, property seed/sample count,
axe results, separate coverage values or mutation counters. No extra
aggregate job, custom dashboard or gate is introduced. Static-analysis
findings use GitHub workflow commands with escaped file/line/message data.
Gitleaks publishes sanitized metadata only. Reporting is presentation,
not an independent assurance decision; missing report inputs are labeled
unavailable. Original check commands and failure policies remain unchanged.
The Minitest and mutation logs use Bash pipefail so tee cannot mask failures.
Artifacts use the existing NN-check-id convention with 14-day retention.
Minitest/property logs now have their own artifacts; browser diagnostics
and native JSON/HTML reports remain available. Three focused tests verify
annotation escaping and Markdown cell rendering. No external package.
