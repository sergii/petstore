# Camera and overlay coordinates must agree throughout the derived movement.
def check_smart_pan(driver, wait, dom:)
  element = ->(id) { driver.find_element(id: id) }
  driver.manage.window.resize_to(1100, 1000)
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "no-preference"}])
  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  element.call("next").click
  wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? }
  driver.execute_script(<<~JS)
    window.panSamples = [];
    window.panSampler = setInterval(() => {
      const screen = document.querySelector("#screen"), a = screen.getBoundingClientRect();
      const h = document.querySelector("#hotspot").getBoundingClientRect(), s = document.querySelector(".stage").getBoundingClientRect();
      const scale = a.width / screen.offsetWidth;
      const point = steps[index].hotspot;
      const target = screen.contentDocument?.querySelector("[data-walkthrough-target]")?.getBoundingClientRect();
      if (!target && !point) return;
      const x = target ? (target.left+target.width/2)*scale : point.x*a.width;
      const y = target ? (target.top+target.height/2)*scale : point.y*a.height;
      window.panSamples.push({active:!!document.querySelector(".stage").dataset.panning, scale,
        dx:Math.abs(a.left+x-h.left-h.width/2), dy:Math.abs(a.top+y-h.top-h.height/2),
        fills:a.left<=s.left+1 && a.top<=s.top+1 && a.right>=s.right-1 && a.bottom>=s.bottom-1,
        center:Math.hypot(h.left+h.width/2-(s.left+s.width/2),h.top+h.height/2-(s.top+s.height/2))});
    }, 12);
  JS
  element.call("follow-target").click
  wait.until { driver.execute_script("return !!panPose && !panMoving && panPose.scale > 1.1") }
  samples = driver.execute_script("clearInterval(window.panSampler); return window.panSamples;")
  moving = samples.select { |sample| sample["active"] }
  raise "No intermediate camera positions" unless moving.map { |sample| sample["scale"] }.uniq.size > 2
  raise "Overlay drift or blank camera edge" unless moving.all? { |sample| sample["dx"] < 2 && sample["dy"] < 2 && sample["fills"] }
  raise "Target did not move toward center" unless samples.last["center"] < moving.first["center"]
  check_tooltip(driver, wait, 1)
  raise "Manual focus should be disabled while following" if element.call("focus-target").enabled?
  element.call("hotspot").click
  wait.until { element.call("counter").text == "3 / 4" && element.call("hotspot").displayed? && driver.execute_script("return !panMoving && !!panPose") }
  raise "Follow preference lost during navigation" unless element.call("follow-target").attribute("aria-pressed") == "true"
  element.call("follow-target").click
  raise "Camera transform survived toggle off" if driver.execute_script("return !!document.querySelector('#screen').style.transform || !!panPose || panMoving")
  check_tooltip(driver, wait, 2)

  element.call("restart").click
  wait.until { element.call("counter").text == "1 / 4" && element.call("hotspot").displayed? }
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  element.call("follow-target").click
  raise "Reduced motion started camera animation" if driver.execute_script("return panMoving")
  element.call("next").click
  wait.until { element.call("counter").text == "2 / 4" && element.call("hotspot").displayed? && driver.execute_script("return !!panPose") }
  raise "Reduced-motion navigation started camera animation" if driver.execute_script("return panMoving")
  driver.manage.window.resize_to(1000, 900)
  wait.until { driver.execute_script("return !!panPose && !panMoving") }
  element.call("follow-target").click
  raise "Follow mode remained active" unless element.call("follow-target").attribute("aria-pressed") == "false"
  puts "W3.4 follow-camera interpolation, bounded viewport, anchor alignment, navigation and reduced motion verified (DOM: #{dom})"
ensure
  driver.execute_script("clearInterval(window.panSampler)")
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
