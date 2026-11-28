require "bundler/setup"
require "simplecov"

SimpleCov.command_name ENV.fetch("COVERAGE_SUITE")
SimpleCov.coverage_dir "tmp/assurance/coverage/#{ENV.fetch("COVERAGE_SUITE")}"
SimpleCov.start "rails" do
  enable_coverage :branch
end
