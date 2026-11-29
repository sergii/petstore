require "application_system_test_case"
require_relative "../support/walkthrough_capture"

class MarketplaceSystemTest < ApplicationSystemTestCase
  test "register, publish, edit and delete a listing" do
    visit root_path
    click_on "Create account"
    fill_in "Name", with: "Taylor"
    fill_in "Email address", with: "taylor@example.com"
    fill_in "Password", with: "test-password", exact: true
    fill_in "Confirm password", with: "test-password"
    within("main") { click_on "Create account" }
    assert_text "Welcome to Pet Store!"
    within("nav") { click_on "Sell an item" }
    fill_in "Title", with: "Dog harness"
    fill_in "Description", with: "Almost new"
    assert_text "10 / 1000"
    select "Dogs", from: "Category"
    select "Good", from: "Condition"
    fill_in "Price (USD)", with: "15.50"
    assert_text "Price preview: $15.50"
    click_on "Publish listing"
    assert_text "Listing published."
    assert_text "Dog harness"
    click_on "Edit listing"
    fill_in "Title", with: "Adjustable dog harness"
    click_on "Save changes"
    assert_text "Adjustable dog harness"
    accept_confirm { click_on "Delete listing" }
    assert_text "Listing removed."
    assert_text "You haven't listed anything yet."
    click_on "Sign out"
    assert_text "Signed out."
  end

  test "password visibility and sign in" do
    visit new_session_path
    fill_in "Email address", with: "alex@example.com"
    fill_in "Password", with: "test-password"
    click_on "Show password"
    assert_selector "input[name=password][type=text]"
    click_on "Hide password"
    assert_selector "input[name=password][type=password]"
    within("main") { click_on "Sign in" }
    assert_text "Welcome back!"
    assert_text "Alex"
  end

  test "filter listings" do
    walkthrough = WalkthroughCapture.new(page, id: "find-a-listing", title: "Pet Store: Find a listing")
    visit root_path
    if ENV["CAPTURE_WALKTHROUGH"] == "1"
      walkthrough.capture("Find an item", description: "Click the search field to enter carrier.", target: find_field("Search"), selector: 'input[type="search"]', action: "fill-search")
    end
    fill_in "Search", with: "carrier"
    if ENV["CAPTURE_WALKTHROUGH"] == "1"
      walkthrough.capture("Search the marketplace", description: "Click Search listings to filter the results.", target: find_button("Search listings"), selector: 'input[type="submit"][value="Search listings"]', accent: "teal", action: "filter-listings")
    end
    click_on "Search listings"
    assert_text "Travel carrier"
    assert_no_text "Cat bed"
    if ENV["CAPTURE_WALKTHROUGH"] == "1"
      walkthrough.capture("View the matching result", description: "Click Travel carrier to see the item details.", target: find("a.card-link", text: "Travel carrier"), selector: "a.card-link")
    end
    click_on "Travel carrier"
    assert_selector "h1", text: "Travel carrier"
    assert_text "A gently used dog carrier."
    walkthrough.capture("Inspect the listing", description: "The listing shows its description, price and seller.")
    walkthrough.finish!
  end
end
