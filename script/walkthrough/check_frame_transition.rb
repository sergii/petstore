# Verify an actual incoming-frame fade without changing recorded state or geometry.
def check_frame_transition(driver, wait)
  element = ->(id) { driver.find_element(id: id) }
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "no-preference"}])
  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  driver.execute_script(<<~JS)
    window.transitionSamples = [];
    window.transitionSampler = setInterval(() => {
      const screen = document.querySelector("#screen");
      window.transitionSamples.push({active: document.querySelector(".stage").dataset.transitioning === "true",
        opacity: Number(getComputedStyle(screen).opacity), step: document.querySelector("#counter").textContent});
    }, 12);
  JS
  element.call("hotspot").click
  wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? }
  wait.until do
    driver.execute_script("return window.transitionSamples.some(s => s.active && s.step === '2 / 4' && s.opacity > .55 && s.opacity < 1) && !document.querySelector('.stage').dataset.transitioning")
  end
  raise "Frame opacity not restored" unless driver.execute_script("return Number(getComputedStyle(document.querySelector('#screen')).opacity)") == 1
  driver.execute_script("clearInterval(window.transitionSampler)")
  element.call("restart").click
  wait.until { element.call("hotspot").displayed? }
  element.call("hotspot").click
  wait.until { driver.execute_script("return document.querySelector('.stage').dataset.transitioning === 'true'") }
  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  raise "Transition survived restart" if driver.execute_script("return !!document.querySelector('.stage').dataset.transitioning")
  raise "Restart opacity incorrect" unless driver.execute_script("return Number(getComputedStyle(document.querySelector('#screen')).opacity)") == 1

  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  element.call("hotspot").click
  wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? }
  raise "Reduced-motion transition not skipped" if driver.execute_script("return !!document.querySelector('.stage').dataset.transitioning || Number(getComputedStyle(document.querySelector('#screen')).opacity) !== 1")
  puts "W3 incoming-frame fade, cancellation and reduced motion verified"
ensure
  driver.execute_script("clearInterval(window.transitionSampler)")
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
