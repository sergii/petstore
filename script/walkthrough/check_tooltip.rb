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
end

def check_reduced_motion(driver)
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  raise "Pulse did not respect reduced motion" unless driver.execute_script("return getComputedStyle(document.querySelector('#hotspot'), '::before').animationName === 'none'")
ensure
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
