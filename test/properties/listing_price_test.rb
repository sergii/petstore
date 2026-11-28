require "test_helper"

class ListingPricePropertyTest < ActiveSupport::TestCase
  test "price validity agrees with the published range for generated values" do
    seed = Integer(ENV.fetch("PROPERTY_SEED", "20261128"))
    random = Random.new(seed)
    listing = listings(:carrier)
    samples = [-1, 0, 1, 100000, 100001] +
      Array.new(100) { random.rand(1..100000) } +
      Array.new(100) { -random.rand(0..100000) } +
      Array.new(100) { random.rand(100001..200000) }
    samples.each do |price|
      listing.price = price
      listing.valid?
      expected = price.positive? && price <= 100000
      assert_equal expected, listing.errors[:price].empty?, "seed=#{seed}, price=#{price}"
    end
    puts "Property seed=#{seed}; generated/boundary cases=#{samples.size}"
  end
end
