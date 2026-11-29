require "selenium-webdriver"
require_relative "check_tooltip"
require_relative "check_action_animation"
require_relative "check_frame_transition"
require_relative "check_smart_focus"
require_relative "check_smart_pan"
require_relative "check_transition_policy"
require_relative "check_adaptive_viewport"
require_relative "check_dom_morph"

path = File.expand_path(ARGV.fetch(0))
options = Selenium::WebDriver::Chrome::Options.new
options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1280,900")
driver = Selenium::WebDriver.for(:chrome, options: options)
wait = Selenium::WebDriver::Wait.new(timeout: 15)
begin
  driver.navigate.to("file://#{path}")
  check_transition_policy(driver)
  element = ->(id) { driver.find_element(id: id) }
  expected = ["Find an item", "Search the marketplace", "View the matching result", "Inspect the listing"]
  expected.each_with_index do |title, index|
    wait.until { element.call("step-title").text == title }
    wait.until do
      driver.execute_script(<<~JS)
        const frame = document.querySelector("#screen");
        const doc = frame.contentDocument;
        return !!doc?.body?.hasAttribute("inert") &&
          (#{index} === 3 ? doc.querySelector("h1")?.textContent === "Travel carrier" : !document.querySelector("#hotspot").hidden);
      JS
    end
    if index == 1
      raise "Live field state lost" unless driver.execute_script("return document.querySelector('#screen').contentDocument.querySelector('input[type=search]').value") == "carrier"
    end
    if index == 2
      raise "Filtered result incorrect" unless driver.execute_script("return document.querySelector('#screen').contentDocument.body.textContent.includes('Travel carrier') && !document.querySelector('#screen').contentDocument.body.textContent.includes('Cat bed')")
    end
    check_tooltip(driver, wait, index)
    next if index == 3
    [1000, 720].each do |width|
      driver.manage.window.resize_to(width, 900)
      wait.until do
        driver.execute_script(<<~JS)
          const f = document.querySelector("#screen"), h = document.querySelector("#hotspot");
          const t = f.contentDocument.querySelector("[data-walkthrough-target]");
          if (!t) return false;
          const a = f.getBoundingClientRect(), b = t.getBoundingClientRect(), c = h.getBoundingClientRect();
          return Math.abs(a.left + b.left + b.width/2 - c.left - c.width/2) < 2 &&
                 Math.abs(a.top + b.top + b.height/2 - c.top - c.height/2) < 2;
        JS
      end
    end
    check_tooltip_stale_position(driver, wait, index)
    element.call("hotspot").click
  end
  raise "Terminal hotspot visible" if element.call("hotspot").displayed?
  element.call("back").click
  wait.until { element.call("counter").text == "3 / 4" && element.call("hotspot").displayed? }
  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  check_tooltip(driver, wait, 0)
  check_reduced_motion(driver)
  check_action_animation(driver, wait, dom: true)
  check_frame_transition(driver, wait)
  check_dom_morph(driver, wait)
  check_smart_focus(driver, wait, dom: true)
  check_smart_pan(driver, wait, dom: true)
  driver.manage.window.resize_to(720, 900)

  # Force a small preview height to make the next verified target require scrolling.
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "no-preference"}])
  driver.execute_script("document.querySelector('#screen').style.height = '320px'")
  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  driver.execute_script(<<~JS)
    window.scrollSamples = [];
    window.scrollSampler = setInterval(() => {
      const f = document.querySelector("#screen");
      window.scrollSamples.push({active: document.querySelector(".stage").dataset.scrolling === "true", y: f.contentWindow.scrollY, hotspot: !document.querySelector("#hotspot").hidden});
    }, 15);
  JS
  element.call("hotspot").click
  wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? }
  samples = driver.execute_script("clearInterval(window.scrollSampler); return window.scrollSamples;")
  moving = samples.select { |sample| sample["active"] }
  raise "Guided scroll absent" unless moving.map { |sample| sample["y"] }.uniq.size > 2
  raise "Hotspot exposed during scroll" if moving.any? { |sample| sample["hotspot"] }
  puts "W2 DOM guided scroll verified at constrained viewport"
  check_adaptive_viewport(driver, wait, dom: true)
  puts "DOM reconstruction player verified: four states, search value, filtered result, responsive hotspot alignment, back and restart."
ensure
  driver.quit
end
