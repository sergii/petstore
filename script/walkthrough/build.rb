require "json"
require "base64"
require "erb"

directory = File.expand_path(ARGV.fetch(0))
manifest = JSON.parse(File.read(File.join(directory, "walkthrough.json")))
raise "Invalid manifest version" unless manifest.fetch("version") == 1
steps = manifest.fetch("steps")
raise "Expected at least two frames" unless steps.size >= 2
steps.each_with_index do |step, index|
  image = step.fetch("image")
  raise "Invalid screenshot path" unless image.match?(/\A\d+\.png\z/)
  bytes = File.binread(File.join(directory, image))
  raise "Invalid PNG" unless bytes.start_with?("\x89PNG\r\n\x1a\n".b)
  width, height = bytes.byteslice(16, 8).unpack("NN")
  viewport = step.fetch("viewport")
  raise "Screenshot and viewport aspect ratio differ" unless (width.to_f / height - viewport.fetch("width").to_f / viewport.fetch("height")).abs < 0.01
  hotspot = step["hotspot"]
  if index == steps.size - 1
    raise "Terminal frame must not have a hotspot" if hotspot
  else
    raise "Invalid hotspot" unless hotspot && %w[x y].all? { |axis| hotspot[axis].is_a?(Numeric) && hotspot[axis].between?(0, 1) }
  end
  step["src"] = "data:image/png;base64,#{Base64.strict_encode64(bytes)}"
end
# Keep JSON safe inside a script element, even if labels contain HTML.
payload = JSON.generate(manifest).gsub("<", "\\u003c")
template_dir = File.expand_path(__dir__)
template = File.read(File.join(template_dir, "player.html.erb"))
File.write(File.join(directory, "index.html"), ERB.new(template).result(binding))
puts "Built #{steps.size} frames: #{File.join(directory, 'index.html')}"
