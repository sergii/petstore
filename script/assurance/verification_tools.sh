#!/usr/bin/env bash
set -euo pipefail
export RAILS_ENV=test
export BUNDLE_FROZEN=false
export BUNDLE_DEPLOYMENT=false

case "$1" in
  coverage) export BUNDLE_GEMFILE="$PWD/Gemfile.coverage" ;;
  mutation) export BUNDLE_GEMFILE="$PWD/Gemfile.mutation" ;;
  *) echo "Unknown verification tool" >&2; exit 2 ;;
esac

# Resolve only the extra tooling on top of the application lock.
cp Gemfile.lock "$BUNDLE_GEMFILE.lock"
bundle install
cp "$BUNDLE_GEMFILE.lock" tmp/assurance/resolved-tooling.lock
bundle exec bin/rails db:prepare

case "$1" in
  coverage)
    COVERAGE_SUITE=minitest RUBYOPT="-r$PWD/script/assurance/coverage_boot.rb" bundle exec bin/rails test test/models test/integration test/properties 2>&1 | tee tmp/assurance/coverage-minitest.log
    COVERAGE_SUITE=rspec RUBYOPT="-r$PWD/script/assurance/coverage_boot.rb" bundle exec rspec 2>&1 | tee tmp/assurance/coverage-rspec.log
    echo "Coverage is baseline-only; no arbitrary threshold. Browser and benchmark tests are excluded."
    ;;
  mutation)
    export ASSURANCE_RSPEC_SEED=20261128
    bundle exec rspec spec/requests/listings_index_spec.rb
    rc=0
    timeout 600 bundle exec mutant run --use rspec --usage opensource --require ./script/assurance/mutant_boot -j 1 'ListingsController#index' 2>&1 | tee tmp/assurance/mutant.log || rc=$?
    if [[ "$rc" == 1 ]]; then
      if bundle exec mutant session subject 'ListingsController#index' > tmp/assurance/mutation-survivors.txt 2>&1; then
        cat tmp/assurance/mutation-survivors.txt
      else
        echo "Mutant session detail unavailable; inspect mutation-survivors.txt."
      fi
    fi
    exit "$rc"
    ;;
esac
