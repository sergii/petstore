step "a registered seller named :name exists" do |name|
  @seller = User.create!(name: name, email_address: "gherkin-seller@example.test",
                         password: "test-password", password_confirmation: "test-password")
end

step "the seller is signed in" do
  visit new_session_path
  fill_in "Email address", with: @seller.email_address
  fill_in "Password", with: "test-password", exact: true
  within("main") { click_on "Sign in" }
  expect(page).to have_text("Welcome back!")
end

step "the seller has no listing titled :title" do |title|
  expect(@seller.listings.where(title: title)).not_to exist
end

step "the seller creates a listing" do
  visit new_listing_path
  expect(page).to have_button("Publish listing")
end

step "enters the following listing details:" do |table|
  fields = table.hashes.to_h { |row| [row.fetch("field"), row.fetch("value")] }
  @listing_title = fields.fetch("title")
  fill_in "Title", with: @listing_title
  fill_in "Description", with: fields.fetch("description")
  select fields.fetch("category"), from: "Category"
  select fields.fetch("condition"), from: "Condition"
  fill_in "Price (USD)", with: fields.fetch("price")
end

step "enters a price of :price" do |price|
  fill_in "Price (USD)", with: price
end

step "publishes the listing" do
  click_button "Publish listing"
end

step "attempts to publish the listing" do
  click_button "Publish listing"
end

step "a publication confirmation should be displayed" do
  expect(page).to have_text("Listing published.")
  expect(page).to have_css("h1", text: @listing_title)
end

step "the listing price should be :price" do |price|
  expect(page).to have_css(".detail .price", exact_text: price)
end

step "the listing should appear in the seller's listings" do
  visit my_listings_path
  expect(page).to have_css(".listing-card h3", exact_text: @listing_title)
end

step "the listing should be visible to a guest buyer" do
  Capybara.using_session(:guest_buyer) do
    visit root_path
    expect(page).to have_link("Sign in")
    expect(page).to have_css(".listing-card h3", exact_text: @listing_title)
  end
end

step "a price validation error should be displayed" do
  expect(page).to have_css("[role=alert] li", text: /Price/)
end

step "the listing :title should not be published" do |title|
  expect(Listing.where(title: title)).not_to exist
end
