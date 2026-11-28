require "rails_helper"

RSpec.describe "Listing search", type: :request do
  fixtures :users, :listings

  it "displays an empty state when no listing matches the query" do
    get root_path, params: { q: "unmatched-marketplace-item" }

    expect(response).to have_http_status(:ok)
    expect(response.body).to include("No listings found")
    expect(response.body).not_to include("Travel carrier", "Cat bed")
  end
end
