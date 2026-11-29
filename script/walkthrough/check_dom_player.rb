require "selenium-webdriver"
require_relative "check_tooltip"
require_relative "check_action_animation"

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
    check_tooltip(driver, wait, index)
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
  puts "DOM reconstruction player verified: four states, search value, filtered result, responsive hotspot alignment, back and restart."
ensure
  driver.quit
end
