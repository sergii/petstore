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

    it "matches a title independently of the description" do
      get root_path, params: { q: "Travel" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("Travel carrier")
      expect(response.body).not_to include("Cat bed")
    end

    it "applies the category and search filters together" do
      get root_path, params: { category: "Cats", q: "carrier" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("No listings found")
      expect(response.body).not_to include("Travel carrier", "Cat bed")
    end

    it "returns recent listings before older listings" do
      listings(:carrier).update!(created_at: 1.day.ago)
      listings(:bed).update!(created_at: 2.days.ago)

      get root_path
      document = Nokogiri::HTML(response.body)
      expect(document.css(".listing-card h3").map(&:text)).to eq(["Travel carrier", "Cat bed"])
    end

    it "treats underscore as a literal character rather than a wildcard" do
      get root_path, params: { q: "_" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("No listings found")
    end

    it "treats percent as a literal character rather than a wildcard" do
      get root_path, params: { q: "%" }
      expect(response).to have_http_status(:ok)
      expect(response.body).to include("No listings found")
    end
  end
end
