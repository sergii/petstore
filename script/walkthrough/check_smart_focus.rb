# Verify the focus transform against the actual target and preserve the unzoomed evidence.
def check_smart_focus(driver, wait, dom:)
  element = ->(id) { driver.find_element(id: id) }
  driver.manage.window.resize_to(1100, 1000)
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "no-preference"}])
  start = -> {
    element.call("restart").click
    wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
    element.call("next").click
    wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? && element.call("focus-target").enabled? }
  }
  geometry = -> {
    driver.execute_script(<<~JS)
      const screen = document.querySelector("#screen"), a = screen.getBoundingClientRect();
      const h = document.querySelector("#hotspot").getBoundingClientRect();
      const scale = a.width / screen.offsetWidth;
      const step = JSON.parse(document.querySelector("#manifest").textContent).steps[1];
      const t = screen.contentDocument?.querySelector("[data-walkthrough-target]")?.getBoundingClientRect();
      const x = t ? (t.left+t.width/2)*scale : step.hotspot.x*a.width;
      const y = t ? (t.top+t.height/2)*scale : step.hotspot.y*a.height;
      return {scale, dx:Math.abs(a.left+x-h.left-h.width/2), dy:Math.abs(a.top+y-h.top-h.height/2),
        hotspotX:h.left+h.width/2, hotspotY:h.top+h.height/2,
        active:document.querySelector(".stage").dataset.focused === "true"};
    JS
  }
  start.call
  before = geometry.call
  element.call("focus-target").click
  wait.until { geometry.call["scale"] > 1.1 && !driver.execute_script("return !!focusAnimation") }
  zoomed = geometry.call
  raise "Zoom anchor moved" unless zoomed["active"] && zoomed["dx"] < 2 && zoomed["dy"] < 2 &&
    (zoomed["hotspotX"] - before["hotspotX"]).abs < 2 && (zoomed["hotspotY"] - before["hotspotY"]).abs < 2
  raise "Zoom exceeded cap" unless zoomed["scale"] <= 1.81
  raise "Wrong focus label" unless element.call("focus-target").text == "Full frame"
  check_tooltip(driver, wait, 1)
  element.call("focus-target").click
  wait.until { geometry.call["scale"].between?(0.99, 1.01) && !geometry.call["active"] }

  element.call("focus-target").click
  wait.until { geometry.call["active"] }
  driver.manage.window.resize_to(1000, 1000)
  wait.until { !geometry.call["active"] && geometry.call["scale"].between?(0.99, 1.01) }
  start.call
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  element.call("focus-target").click
  raise "Reduced motion started zoom animation" if driver.execute_script("return !!focusAnimation")
  raise "Reduced motion did not apply focus" unless geometry.call["scale"] > 1.1
  element.call("hotspot").click
  wait.until { element.call("counter").text == "3 / 4" && element.call("hotspot").displayed? }
  raise "Zoom survived navigation" if driver.execute_script("return !!document.querySelector('.stage').dataset.focused || !!document.querySelector('#screen').style.transform")
  element.call("next").click
  wait.until { element.call("counter").text == "4 / 4" && !element.call("focus-target").enabled? }
  puts "W3.3 anchor-preserving smart focus, reset, resize, navigation and reduced motion verified (DOM: #{dom})"
ensure
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
