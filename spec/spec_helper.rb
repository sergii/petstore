RSpec.configure do |config|
  config.expect_with :rspec do |expectations|
    expectations.syntax = :expect
  end

  config.order = :random
  config.seed = Integer(ENV.fetch("ASSURANCE_RSPEC_SEED")) if ENV.key?("ASSURANCE_RSPEC_SEED")
  Kernel.srand config.seed
end
