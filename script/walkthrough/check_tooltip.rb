# Shared viewer contract for both renderers.
def check_tooltip(driver, wait, index)
  wait.until do
    driver.execute_script(<<~JS)
      const s = document.querySelector(".stage").getBoundingClientRect();
      const h = document.querySelector("#hotspot").getBoundingClientRect();
      const t = document.querySelector("#hotspot-tooltip");
      if (#{index} === 3) return t.hidden;
      if (t.hidden) return false;
      const r = t.getBoundingClientRect();
      const expected = #{index} === 1 ? "#0f766e" : "#2563eb";
      const noOverlap = r.right <= h.left || r.left >= h.right || r.bottom <= h.top || r.top >= h.bottom;
      return r.left >= s.left && r.right <= s.right && r.top >= s.top && r.bottom <= s.bottom &&
        noOverlap && t.querySelector("strong").textContent === document.querySelector("#step-title").textContent &&
        t.querySelector("span").textContent === document.querySelector("#description").textContent &&
        getComputedStyle(t).pointerEvents === "none" &&
        getComputedStyle(document.querySelector(".stage")).getPropertyValue("--hotspot-color").trim() === expected;
    JS
  end
rescue Selenium::WebDriver::Error::TimeoutError
  diagnostic = driver.execute_script(<<~JS)
    const rect = selector => {const e = document.querySelector(selector); return {hidden:e.hidden, rect:e.getBoundingClientRect().toJSON()};};
    return {stage:rect(".stage"), hotspot:rect("#hotspot"), tooltip:rect("#hotspot-tooltip"), title:document.querySelector("#step-title").textContent, accent:getComputedStyle(document.querySelector(".stage")).getPropertyValue("--hotspot-color")};
  JS
  warn "Tooltip diagnostic at step #{index}: #{diagnostic.inspect}"
  raise
end

def check_reduced_motion(driver)
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  raise "Pulse did not respect reduced motion" unless driver.execute_script("return getComputedStyle(document.querySelector('#hotspot'), '::before').animationName === 'none'")
ensure
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end

# A previous wide viewport can leave the floating box beyond the current stage.
def check_tooltip_stale_position(driver, wait, index)
  driver.execute_script(<<~JS)
    const box = document.querySelector("#hotspot-tooltip");
    box.style.left = (document.querySelector(".stage").clientWidth + 100) + "px";
    box.hidden = true;
    placeTooltip();
  JS
  check_tooltip(driver, wait, index)
end
