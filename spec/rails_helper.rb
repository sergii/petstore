ENV["RAILS_ENV"] ||= "test"
abort("RSpec must run in the test environment") unless ENV["RAILS_ENV"] == "test"

require_relative "spec_helper"
require_relative "../config/environment"
require "rspec/rails"

ActiveRecord::Migration.maintain_test_schema!

RSpec.configure do |config|
  config.fixture_paths = [Rails.root.join("test/fixtures").to_s]
  config.use_transactional_fixtures = true
  config.infer_spec_type_from_file_location!
end
