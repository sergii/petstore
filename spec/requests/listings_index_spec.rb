require "rails_helper"

RSpec.describe ListingsController, type: :request do
  fixtures :users, :listings

  describe "#index" do
    it "lists all items without a filter" do
      get root_path
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("Travel carrier", "Cat bed")
    end

    it "filters by supported category" do
      get root_path, params: { category: "Dogs" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("Travel carrier")
      expect(response.body).not_to include("Cat bed")
    end

    it "ignores an unsupported category" do
      get root_path, params: { category: "Unknown" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("Travel carrier", "Cat bed")
    end

    it "searches titles and descriptions" do
      get root_path, params: { q: "  gently  " }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("Travel carrier")
      expect(response.body).not_to include("Cat bed")
    end

    it "treats percent as a literal character rather than a wildcard" do
      get root_path, params: { q: "%" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("No listings found")
    end
  end
end
