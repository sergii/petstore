# Verify measured reflow between two genuine filtered-listing checkpoints.
def check_dom_morph(driver, wait)
  element = ->(id) { driver.find_element(id: id) }
  driver.manage.window.resize_to(1100, 1000)
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "no-preference"}])
  start = -> {
    element.call("restart").click
    wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
    element.call("next").click
    wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? }
  }
  start.call
  before = driver.execute_script(<<~JS)
    return [...document.querySelector("#screen").contentDocument.querySelectorAll(".listing-grid > article")].map(n => ({key:n.dataset.walkthroughKey, title:n.querySelector("h3").textContent, width:n.getBoundingClientRect().width}));
  JS
  raise "Missing unique listing identities" unless before.size == 2 && before.all? { |card| card["key"] } && before.map { |card| card["key"] }.uniq.size == 2
  carrier = before.find { |card| card["title"] == "Travel carrier" }
  raise "Carrier missing" unless carrier
  driver.execute_script(<<~JS)
    window.morphSamples = [];
    window.morphSampler = setInterval(() => {
      const d = document.querySelector("#screen").contentDocument;
      const n = d.querySelector(".listing-grid > article");
      const active = document.querySelector(".stage").dataset.morphing === "true";
      window.morphSamples.push({active, transform:n ? d.defaultView.getComputedStyle(n).transform : null, hotspot:!document.querySelector("#hotspot").hidden});
    }, 12);
  JS
  element.call("hotspot").click
  wait.until { element.call("counter").text == "3 / 4" && element.call("hotspot").displayed? }
  samples = driver.execute_script("clearInterval(window.morphSampler); return window.morphSamples;")
  raise "Measured card reflow missing" unless samples.any? { |sample| sample["active"] && sample["transform"] && sample["transform"] != "none" }
  raise "Hotspot visible during card reflow" if samples.any? { |sample| sample["active"] && sample["hotspot"] }
  after = driver.execute_script(<<~JS)
    const d = document.querySelector("#screen").contentDocument;
    return [...d.querySelectorAll(".listing-grid > article")].map(n => ({key:n.dataset.walkthroughKey, title:n.querySelector("h3").textContent, width:n.getBoundingClientRect().width, transform:d.defaultView.getComputedStyle(n).transform}));
  JS
  raise "Wrong filtered checkpoint" unless after.size == 1 && after.first["key"] == carrier["key"] && after.first["title"] == "Travel carrier" && after.first["transform"] == "none"
  raise "Expected expanded card" unless after.first["width"] > carrier["width"] + 2
  check_tooltip(driver, wait, 2)

  start.call
  result = driver.execute_async_script(<<~JS)
    const done = arguments[arguments.length-1], started = performance.now();
    document.querySelector("#hotspot").click();
    function poll() {
      if (document.querySelector(".stage").dataset.morphing === "true") {
        document.querySelector("#restart").click();
        done(true);
      } else if (performance.now() - started > 3000) done(false);
      else requestAnimationFrame(poll);
    }
    poll();
  JS
  raise "Could not cancel active morph" unless result
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  raise "Morph survived restart" if driver.execute_script("return !!document.querySelector('.stage').dataset.morphing")
  start.call
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  element.call("hotspot").click
  wait.until { element.call("counter").text == "3 / 4" && element.call("hotspot").displayed? }
  raise "Reduced motion did not skip morph" if driver.execute_script("return !!document.querySelector('.stage').dataset.morphing")
  puts "W3 keyed DOM reflow, exact filtered state, hotspot alignment, cancellation and reduced motion verified"
ensure
  driver.execute_script("clearInterval(window.morphSampler)")
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
