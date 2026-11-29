require "selenium-webdriver"
require_relative "check_tooltip"
require_relative "check_action_animation"
require_relative "check_frame_transition"
require_relative "check_smart_focus"
require_relative "check_smart_pan"
require_relative "check_transition_policy"
require_relative "check_adaptive_viewport"

path = File.expand_path(ARGV.fetch(0))
raise "Player missing" unless File.file?(path)
options = Selenium::WebDriver::Chrome::Options.new
options.add_argument("--headless")
options.add_argument("--window-size=1280,900")
driver = Selenium::WebDriver.for(:chrome, options: options)
wait = Selenium::WebDriver::Wait.new(timeout: 10)

begin
  driver.navigate.to("file://#{path}")
  check_transition_policy(driver)
  element = ->(id) { driver.find_element(id: id) }
  wait.until { driver.execute_script("return document.querySelector('#screen').complete && document.querySelector('#screen').naturalWidth > 0") }
  raise "Wrong initial frame" unless element.call("counter").text == "1 / 4"
  raise "Back should be disabled" if element.call("back").enabled?

  # Check alignment against the actual rendered screenshot after resizing.
  [1000, 720].each do |width|
    driver.manage.window.resize_to(width, 900)
    delta = driver.execute_script(<<~JS)
      const s = document.querySelector("#screen").getBoundingClientRect();
      const h = document.querySelector("#hotspot").getBoundingClientRect();
      const step = JSON.parse(document.querySelector("#manifest").textContent).steps[0];
      return Math.max(Math.abs(h.left + h.width / 2 - s.left - step.hotspot.x * s.width),
                      Math.abs(h.top + h.height / 2 - s.top - step.hotspot.y * s.height));
    JS
    raise "Hotspot alignment error: #{delta}px" unless delta < 2
    check_tooltip_stale_position(driver, wait, 0)
  end

  3.times do |index|
    check_tooltip(driver, wait, index)
    element.call("hotspot").click
    wait.until { element.call("counter").text == "#{index + 2} / 4" }
    wait.until { driver.execute_script("return document.querySelector('#screen').complete && document.querySelector('#screen').naturalWidth > 0") }
  end
  check_tooltip(driver, wait, 3)
  raise "Terminal hotspot must be hidden" if element.call("hotspot").displayed?
  raise "Next should be disabled" if element.call("next").enabled?
  element.call("back").click
  raise "Back failed" unless element.call("counter").text == "3 / 4"
  element.call("restart").click
  raise "Restart failed" unless element.call("counter").text == "1 / 4"
  element.call("next").click
  raise "Next failed" unless element.call("counter").text == "2 / 4"
  check_tooltip(driver, wait, 1)
  check_reduced_motion(driver)
  check_action_animation(driver, wait, dom: false)
  check_frame_transition(driver, wait)
  check_smart_focus(driver, wait, dom: false)
  check_smart_pan(driver, wait, dom: false)
  check_adaptive_viewport(driver, wait, dom: false)
  puts "Player checks passed: four frames, hotspot navigation, responsive alignment, terminal state, back, restart, next."
ensure
  driver.quit
end
