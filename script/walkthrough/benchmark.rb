require "json"
require "fileutils"
require "rbconfig"

# Paired measurements on the same runner. Capture includes a fresh Rails/driver process.
iterations = Integer(ENV.fetch("WALKTHROUGH_BENCHMARK_ITERATIONS", "3"))
abort "Expected 2..10 iterations" unless (2..10).cover?(iterations)
root = File.expand_path("../..", __dir__)
Dir.chdir(root)
modes = {
  "screenshot" => {driver: "selenium", directory: "tmp/walkthroughs/find-a-listing", builder: ["ruby", "script/walkthrough/build.rb"]},
  "dom" => {driver: "domstride", directory: "tmp/walkthroughs/find-a-listing-dom", builder: ["bundle", "exec", "ruby", "script/walkthrough/build_dom.rb"]}
}
out = "tmp/walkthrough-benchmark"
FileUtils.mkdir_p(out)
clock = -> { Process.clock_gettime(Process::CLOCK_MONOTONIC) }
measure = ->(env, command) {
  started = clock.call
  abort "Failed: #{command.join(' ')}" unless system(env, *command)
  (clock.call - started).round(6)
}
samples = []
# Warm both modes once; do not compare download/setup cost with capture.
(0..iterations).each do |iteration|
  order = iteration.odd? ? modes.keys.reverse : modes.keys
  order.each do |mode|
    config = modes.fetch(mode)
    env = {"RAILS_ENV"=>"test", "SYSTEM_TEST_DRIVER"=>config.fetch(:driver), "CAPTURE_WALKTHROUGH"=>"1"}
    capture = measure.call(env, ["bin/rails","test","test/system/marketplace_test.rb","-n","test_filter_listings"])
    directory = config.fetch(:directory)
    build = measure.call(env, config.fetch(:builder) + [directory])
    manifest = JSON.parse(File.read(File.join(directory,"walkthrough.json")))
    abort "Unexpected checkpoint count" unless manifest.fetch("steps").size == 4
    sizes = Dir.glob(File.join(directory,"*")).select { |p| File.file?(p) }.to_h { |p| [File.basename(p),File.size(p)] }
    sample = {iteration: iteration, warmup: iteration.zero?, renderer: mode, capture_seconds: capture, build_seconds: build,
              standalone_html_bytes: sizes.fetch("index.html"), directory_bytes: sizes.values.sum, files: sizes}
    samples << sample
    puts JSON.generate(sample)
  end
end
median = ->(xs) { sorted = xs.sort; n = sorted.size; (sorted[(n-1)/2]+sorted[n/2])/2.0 }
summary = modes.keys.to_h do |mode|
  measured = samples.select { |s| s[:renderer]==mode && !s[:warmup] }
  fields = %i[capture_seconds build_seconds standalone_html_bytes directory_bytes]
  [mode, fields.to_h { |field| [field, median.call(measured.map { |s| s.fetch(field) })] }]
end
report = {schema: 1, commit: ENV["GITHUB_SHA"], run_id: ENV["GITHUB_RUN_ID"], ruby: RUBY_DESCRIPTION,
          platform: RUBY_PLATFORM, iterations: iterations, scope: "fresh process capture and standalone build; warmed dependencies, no playback or visual fidelity benchmark",
          samples: samples, median: summary}
File.write(File.join(out,"results.json"),JSON.pretty_generate(report))
puts JSON.pretty_generate(summary)
