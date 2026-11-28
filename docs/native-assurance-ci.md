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

All 21 previous check slots are preserved (20 execute, one is N/A).
Brakeman and Mutant retain their genuine failures; no suppression or
continue-on-error is added. Native Docker build runs without cross-run
BuildKit cache in this simple configuration. Existing baseline CI and
System Benchmark are unchanged for comparison; some tests are duplicated
during the preview. No branch protection or repository settings change.
Workflow execution starts on PRs or manual dispatch once available on
the default branch. The engine experiment is preserved in PR #4.
