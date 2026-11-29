# Exercise derived motion independently of the business test runner.
def check_action_animation(driver, wait, dom:)
  element = ->(id) { driver.find_element(id: id) }
  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "no-preference"}])
  driver.execute_script(<<~JS)
    window.motionSamples = [];
    const sample = () => {
      const screen = document.querySelector("#screen");
      const field = screen.contentDocument?.querySelector('input[type="search"]');
      window.motionSamples.push({cursor: !document.querySelector("#guide-cursor").hidden,
        ripple: !document.querySelector("#guide-ripple").hidden, value: field?.value,
        step: document.querySelector("#counter").textContent});
    };
    window.motionSampler = setInterval(sample, 15);
  JS
  element.call("hotspot").click
  wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? }
  samples = driver.execute_script("clearInterval(window.motionSampler); return window.motionSamples;")
  raise "Cursor animation absent" unless samples.any? { |sample| sample["cursor"] }
  raise "Click ripple absent" unless samples.any? { |sample| sample["ripple"] }
  if dom
    raise "Derived typing absent" unless samples.any? { |sample| sample["step"] == "1 / 4" && %w[c ca car carr carri carrie].include?(sample["value"]) }
    raise "Incorrect final value" unless driver.execute_script("return document.querySelector('#screen').contentDocument.querySelector('input[type=search]').value") == "carrier"
  end

  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  driver.execute_script("document.querySelector('#hotspot').click(); document.querySelector('#hotspot').click(); document.querySelector('#restart').click();")
  driver.execute_async_script("const done = arguments[arguments.length - 1]; setTimeout(done, 1200);")
  raise "Cancelled action advanced" unless element.call("counter").text == "1 / 4"
  raise "Cursor remained visible" if element.call("guide-cursor").displayed?
  raise "Ripple remained visible" if element.call("guide-ripple").displayed?
  if dom
    raise "Cancelled typing changed state" unless driver.execute_script("return document.querySelector('#screen').contentDocument.querySelector('input[type=search]').value") == ""
  end

  driver.execute_script("document.querySelector('#hotspot').click(); document.querySelector('#next').click();")
  driver.execute_async_script("const done = arguments[arguments.length - 1]; setTimeout(done, 1200);")
  raise "Next did not skip exactly one action" unless element.call("counter").text == "2 / 4"

  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  immediate = driver.execute_script("document.querySelector('#hotspot').click(); return document.querySelector('#counter').textContent;")
  raise "Reduced motion did not skip animation" unless immediate == "2 / 4"
  puts "W2 cursor, ripple, cancellation, skip and reduced motion verified (DOM typing: #{dom})"
ensure
  driver.execute_script("clearInterval(window.motionSampler)")
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
