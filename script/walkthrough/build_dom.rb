require "json"
require "nokogiri"
require "erb"

directory = File.expand_path(ARGV.fetch(0))
path = File.join(directory, "walkthrough.json")
manifest = JSON.parse(File.read(path))
raise "Wrong evidence type" unless manifest.dig("source", "evidence") == "dom-reconstruction"
css = File.read(File.expand_path("../../app/assets/stylesheets/application.css", __dir__))
raise "Unsafe stylesheet" if css.match?(/<|@import|url\s*\(/i)
allowed = %w[header nav main footer section article div span p h1 h2 h3 strong small a form label input select option button br]
attributes = %w[class type placeholder selected data-walkthrough-target]
manifest.fetch("steps").each do |step|
  fragment = Nokogiri::HTML5.fragment(step.delete("dom"))
  fragment.traverse do |node|
    next unless node.element?
    unless allowed.include?(node.name)
      node.remove
      next
    end
    if node.name == "input" && !%w[search submit].include?(node["type"])
      node.remove
      next
    end
    # Preserve only the explicit synthetic listing identity needed for the reflow experiment.
    listing_key = nil
    if node.name == "article" && node["class"].to_s.split.include?("listing-card") && node["id"].to_s.match?(/\Alisting_\d{1,20}\z/)
      listing_key = node["id"]
    end
    node.attribute_nodes.each do |attr|
      next if attributes.include?(attr.name)
      next if node.name == "input" && attr.name == "value" && %w[search submit].include?(node["type"])
      attr.remove
    end
    node["data-walkthrough-key"] = listing_key if listing_key
    node["type"] = "button" if node.name == "button"
  end
  targets = fragment.css('[data-walkthrough-target="true"]')
  raise "Invalid target count" unless targets.size == (step["target"] ? 1 : 0)
  keys = fragment.css("[data-walkthrough-key]").map { |node| node["data-walkthrough-key"] }
  raise "Duplicate listing identity" unless keys.uniq.size == keys.size
  step["markup"] = fragment.to_html
end
# Publish the allowlisted representation only, never the raw snapshot.
File.write(path, JSON.pretty_generate(manifest))
payload = JSON.generate(manifest.merge("css" => css)).gsub(/[<>&]/) { |char| format('\\u%04x', char.ord) }
template_dir = File.expand_path(__dir__)
template = File.read(File.join(template_dir, "dom_player.html.erb"))
File.write(File.join(directory, "index.html"), ERB.new(template).result(binding))
puts "Built #{manifest.fetch('steps').size} reconstructed DOM frames (no captured pixels)"
