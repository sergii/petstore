#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  01-ra)
    echo "Inventory only: business requirements and scenario IDs, not requirements validation."
    git ls-files 'features/*.feature' 'features/**/*.feature'
    grep -R -nE 'Feature:|Scenario:|Scenario Outline:|@scenario:' features
    echo "Gherkin step execution and independent human approval are not configured."
    ;;
  02-aa)
    RAILS_ENV=test bin/rails zeitwerk:check
    echo "Namespace/autoload consistency checked; package boundaries are not configured."
    ;;
  03-ca)
    git ls-files -z '*.rb' | xargs -0 -r -n 1 ruby -c
    echo "Ruby syntax only; lint, SAST and secrets scanning are not configured."
    ;;
  04-bv)
    RAILS_ENV=test bin/rails db:prepare
    SYSTEM_TEST_DRIVER=selenium bin/rails test:system
    echo "Browser business flows executed; Gherkin is not an executable suite here."
    ;;
  04-iv)
    RAILS_ENV=test bin/rails db:prepare
    bin/rails test test/models/listing_test.rb test/integration
    ;;
  04-iv-rspec)
    RAILS_ENV=test bin/rails db:prepare
    bundle exec rspec --format documentation --format json --out tmp/assurance/rspec.json
    ;;
  04-pv)
    RAILS_ENV=test bin/rails db:prepare
    bin/rails test test/properties/listing_price_test.rb
    ;;
  04-qv)
    echo "NOT CONFIGURED: performance budgets, accessibility and security runtime checks."
    ;;
  04-vv)
    echo "NOT CONFIGURED: mutation testing, coverage and flakiness measurement."
    ;;
  05-sa)
    BUNDLE_FROZEN=true bundle check
    echo "Locked dependency availability checked; vulnerability audit, SBOM, signing and reproducibility are not configured."
    ;;
  06-da)
    RAILS_ENV=production SECRET_KEY_BASE_DUMMY=1 bin/rails assets:precompile
    RAILS_ENV=production SECRET_KEY_BASE_DUMMY=1 bin/rails runner 'puts "Production boot: #{Rails.env}"'
    echo "Asset compilation and application boot checked; Docker is checked separately; deployment is not configured."
    ;;
  06-da-docker)
    bash script/assurance/docker_smoke.sh
    ;;
  07-oa)
    echo "NOT APPLICABLE: no deployed production target is defined for this PR demo."
    ;;
  08-dca)
    python3 script/assurance/docs.py
    if [[ -n "${BASE_SHA:-}" ]]; then
      git diff "$BASE_SHA" HEAD -- README.md docs features > tmp/assurance/documentation.diff
    else
      echo "No PR base: documentation diff not available." > tmp/assurance/documentation.diff
    fi
    echo "Documentation source and internal links checked; rendered site preview is not configured."
    ;;
  *) echo "Unknown check: $1" >&2; exit 2 ;;
esac
