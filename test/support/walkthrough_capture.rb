require "json"
require "fileutils"

# Capture only explicitly selected, synthetic system-test checkpoints.
class WalkthroughCapture
  def initialize(page, id:, title:)
    @page = page
    @id = id
    @title = title
    @enabled = ENV["CAPTURE_WALKTHROUGH"] == "1"
    @steps = []
    @directory = Rails.root.join("tmp", "walkthroughs", id)
    if @enabled
      raise "Walkthrough capture requires Selenium" unless page.driver.is_a?(Capybara::Selenium::Driver)
      FileUtils.rm_rf(@directory)
      FileUtils.mkdir_p(@directory)
    end
  end

  def capture(title, description:, target: nil)
    return unless @enabled

    if target
      @page.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'})", target.native)
    end
    geometry = @page.evaluate_script(<<~JS, target&.native)
      (() => {
        const target = arguments[0];
        const viewport = {width: window.innerWidth, height: window.innerHeight};
        if (!target) return {viewport, hotspot: null};
        const r = target.getBoundingClientRect();
        const left = Math.max(0, r.left), right = Math.min(viewport.width, r.right);
        const top = Math.max(0, r.top), bottom = Math.min(viewport.height, r.bottom);
        if (right <= left || bottom <= top) throw new Error("Walkthrough target is outside viewport");
        return {viewport, hotspot: {x: (left + right) / 2 / viewport.width, y: (top + bottom) / 2 / viewport.height}};
      })()
    JS
    id = format("%02d", @steps.size + 1)
    image = "#{id}.png"
    @page.driver.browser.save_screenshot(@directory.join(image).to_s)
    @steps << {id: id, title: title, description: description, image: image,
               viewport: geometry.fetch("viewport"), hotspot: geometry["hotspot"]}
  end

  def finish!
    return unless @enabled

    raise "Walkthrough needs a terminal frame" if @steps.empty? || @steps.last[:hotspot]
    raise "Missing intermediate hotspot" unless @steps[0...-1].all? { |step| step[:hotspot] }

    manifest = {version: 1, id: @id, title: @title,
                source: {commit: ENV["GITHUB_SHA"], runner: "selenium"},
                steps: @steps}
    File.write(@directory.join("walkthrough.json"), JSON.pretty_generate(manifest))
  end
end
