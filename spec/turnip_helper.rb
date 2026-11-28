require "rails_helper"
require "turnip/capybara"

Capybara.default_driver = :rack_test

RSpec.configure do |config|
  config.raise_error_for_unimplemented_steps = true
end

require_relative "steps/listing_steps"
