#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  01-ra)
    echo "Inventory only: business requirements and scenario IDs, not requirements validation."
    git ls-files 'features/*.feature' 'features/**/*.feature'
    grep -R -nE 'Feature:|Scenario:|Scenario Outline:|@scenario:' features
    echo "Executable Gherkin is checked separately; independent human approval is not configured."
    ;;
  02-aa)
    RAILS_ENV=test bin/rails zeitwerk:check
    echo "Namespace/autoload consistency checked; package boundaries are not configured."
    ;;
  03-ca)
    git ls-files -z '*.rb' | xargs -0 -r -n 1 ruby -c
    python3 script/assurance/policy.py
    python3 script/assurance/test_policy.py
    python3 script/assurance/test_gate.py
    python3 script/assurance/test_core.py
    python3 script/assurance/test_report_cli.py
    python3 script/assurance/test_runner.py
    for hook in bin/assurance bin/csa .githooks/pre-commit .githooks/pre-push; do bash -n "$hook"; done
    python3 script/assurance/test_pre_commit.py
    bash -n script/assurance/docker_smoke.sh
    echo "Ruby syntax only; lint and SAST are checked separately. Secret scanning is checked separately."
    ;;
  03-ca-rubocop)
    gem install rubocop --version 1.93.0 --no-document
    rc=0
    rubocop _1.93.0_ --lint --format json --out tmp/assurance/rubocop.json app config test spec script || rc=$?
    python3 script/assurance/finding_summary.py rubocop
    exit "$rc"
    ;;
  03-ca-brakeman)
    gem install brakeman --version 8.1.1 --no-document
    rc=0
    brakeman _8.1.1_ -q --no-pager -f json -o tmp/assurance/brakeman.json || rc=$?
    python3 script/assurance/finding_summary.py brakeman
    exit "$rc"
    ;;
  03-ca-secrets)
    bash script/assurance/secrets.sh
    ;;
  04-bv)
    RAILS_ENV=test bin/rails db:prepare
    SYSTEM_TEST_DRIVER=selenium bin/rails test:system
    echo "Browser business flows executed; Executable Gherkin is checked separately."
    ;;
  04-bv-gherkin)
    bash script/assurance/gherkin.sh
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
  04-qv-accessibility)
    npm install --prefix tmp/assurance-tools --no-save --package-lock=false --ignore-scripts axe-core@4.14.1
    export AXE_SOURCE="$PWD/tmp/assurance-tools/node_modules/axe-core/axe.min.js"
    export SYSTEM_TEST_DRIVER=selenium
    RAILS_ENV=test bin/rails db:prepare
    RAILS_ENV=test bundle exec ruby -Itest script/assurance/accessibility_test.rb
    ;;
  04-vv-coverage)
    bash script/assurance/verification_tools.sh coverage
    ;;
  04-vv-mutant)
    bash script/assurance/verification_tools.sh mutation
    ;;
  05-sa)
    BUNDLE_FROZEN=true bundle check
    echo "Locked dependency availability checked; advisory audit is separate. SBOM, signing and reproducibility are not configured."
    ;;
  05-sa-audit)
    gem install bundler-audit --version 0.9.3 --no-document
    bundle-audit _0.9.3_ check --update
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
    echo "Documentation source and internal links checked; rendered preview is separate."
    ;;
  08-dca-build)
    python3 -m pip install --disable-pip-version-check --target tmp/assurance-tools markdown-it-py==3.0.0 mdurl==0.1.2
    PYTHONPATH="$PWD/tmp/assurance-tools" python3 script/assurance/docs_preview.py
    ;;
  *) echo "Unknown check: $1" >&2; exit 2 ;;
esac
