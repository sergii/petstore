#!/usr/bin/env bash
set -euo pipefail
export RAILS_ENV=test
export BUNDLE_GEMFILE="$PWD/Gemfile.gherkin"
export BUNDLE_FROZEN=false
export BUNDLE_DEPLOYMENT=false
cp Gemfile.lock "$BUNDLE_GEMFILE.lock"
bundle install
cp "$BUNDLE_GEMFILE.lock" tmp/assurance/resolved-gherkin.lock
bundle exec bin/rails db:prepare
rc=0
bundle exec rspec -I spec --require turnip/rspec --pattern 'features/**/*.feature' features \
  --format documentation --format json --out tmp/assurance/gherkin.json || rc=$?
python3 script/assurance/gherkin_report.py
exit "$rc"
