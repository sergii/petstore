RSpec.configure do |config|
  config.expect_with :rspec do |expectations|
    expectations.syntax = :expect
  end

  config.order = :random
  Kernel.srand config.seed
end
