#!/usr/bin/env bash
set -euo pipefail

image=ghcr.io/gitleaks/gitleaks:v8.24.3
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch/snapshot" "$scratch/reports"
git archive HEAD | tar -x -C "$scratch/snapshot"

# Keep raw scanner reports outside the upload directory; publish only safe fields.
run_scan() {
  local mode="$1" source="$2"
  shift 2
  local rc=0
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/source \
    -v "$source:/source:ro" -v "$scratch/reports:/reports" \
    "$image" "$mode" --redact=100 --report-format json \
    --report-path "/reports/$mode.json" --exit-code 10 "$@" /source \
    > "$scratch/$mode.log" 2>&1 || rc=$?
  python3 script/assurance/secret_report.py "$scratch/reports/$mode.json" "$mode" "$rc" || return $?
  return "$rc"
}

rc=0
run_scan dir "$scratch/snapshot" || rc=$?
if [[ -n "${BASE_SHA:-}" ]]; then
  history_rc=0
  run_scan git "$PWD" --log-opts="$BASE_SHA..HEAD" || history_rc=$?
  if [[ "$history_rc" != 0 ]]; then rc="$history_rc"; fi
else
  echo "PR commit-range scan not applicable to workflow_dispatch; tracked snapshot scanned."
fi
exit "$rc"
