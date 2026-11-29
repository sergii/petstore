# Verify identical checkpoints across preview sizes and a narrow outer browser viewport.
def check_adaptive_viewport(driver, wait, dom:)
  element = ->(id) { driver.find_element(id: id) }
  driver.manage.window.resize_to(1280, 1000)
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [{name: "prefers-reduced-motion", value: "reduce"}])
  choose = ->(mode) {
    driver.execute_script("const s=document.querySelector('#viewport-mode'); s.value=arguments[0]; s.dispatchEvent(new Event('change'));", mode)
  }
  ready = ->(step) {
    wait.until do
      driver.execute_script(<<~JS, step)
        const i = arguments[0], screen = document.querySelector("#screen"), h = document.querySelector("#hotspot");
        if (index !== i || document.querySelector("#counter").textContent !== (i+1)+" / 4") return false;
        if (screen.tagName === "IFRAME") {
          const d=screen.contentDocument;
          if (d?.body?.dataset.walkthroughGeneration !== String(frameGeneration)) return false;
        } else if (!screen.complete || !screen.naturalWidth || screen.src !== steps[i].src) return false;
        if (i===3) return h.hidden;
        if (h.hidden) return false;
        const a=screen.getBoundingClientRect(), b=h.getBoundingClientRect();
        const target=screen.contentDocument?.querySelector("[data-walkthrough-target]")?.getBoundingClientRect();
        const p=steps[i].hotspot;
        const fit=target ? a.width/screen.clientWidth : 1;
        const x=target ? (target.left+target.width/2)*fit : p.x*a.width;
        const y=target ? (target.top+target.height/2)*fit : p.y*a.height;
        return Math.abs(a.left+x-b.left-b.width/2)<2 && Math.abs(a.top+y-b.top-b.height/2)<2;
      JS
    end
  }
  sizes = {"desktop"=>[1024,720], "tablet"=>[768,1024], "mobile"=>[390,844], "landscape"=>[844,390]}
  sizes.each do |mode,(width,height)|
    element.call("restart").click
    ready.call(0)
    choose.call(mode)
    ready.call(0)
    dimensions=driver.execute_script(<<~JS)
      const f=document.querySelector("#screen"), d=f.contentDocument;
      return {width:f.clientWidth,height:f.clientHeight,ratio:f.clientWidth/f.clientHeight,
        originalRatio:f.naturalWidth/f.naturalHeight, innerWidth:d?.defaultView?.innerWidth,
        heroPadding:d?.querySelector(".hero") ? d.defaultView.getComputedStyle(d.querySelector(".hero")).paddingTop : null,
        label:document.querySelector("#viewport-size").textContent};
    JS
    raise "Wrong preview width: #{dimensions.inspect}" unless dimensions["width"] == width
    if dom
      raise "Wrong DOM viewport" unless dimensions["height"] == height && dimensions["innerWidth"] == width
      expected_padding = width <= 650 ? "30px" : "48px"
      raise "App CSS did not reflow" unless dimensions["heroPadding"] == expected_padding
    else
      raise "Screenshot distorted" unless (dimensions["ratio"]-dimensions["originalRatio"]).abs < 0.02
    end
    wait.until { element.call("viewport-size").text.include?("#{width} × #{dimensions["height"]} px") }
    3.times do |i|
      element.call("hotspot").click
      ready.call(i+1)
      if dom
        state=driver.execute_script("const d=document.querySelector('#screen').contentDocument;return {value:d.querySelector('input[type=search]')?.value, text:d.body.textContent, heading:d.querySelector('h1')?.textContent};")
        raise "Lost search value" if i==0 && state["value"]!="carrier"
        raise "Wrong filtered state" if i==1 && (!state["text"].include?("Travel carrier") || state["text"].include?("Cat bed"))
        raise "Wrong detail" if i==2 && state["heading"]!="Travel carrier"
      end
    end
    choose.call("auto")
    ready.call(3)
    raise "Viewport switch reset scenario" unless element.call("counter").text=="4 / 4"
  end
  driver.execute_cdp("Emulation.setDeviceMetricsOverride", width:390,height:844,deviceScaleFactor:2,mobile:false)
  element.call("restart").click
  ready.call(0)
  wait.until do
    driver.execute_script("return document.documentElement.scrollWidth <= innerWidth && document.querySelector('#screen').clientWidth <= innerWidth")
  end
  if dom
    # The same 390 px host must preserve either desktop or mobile application layout.
    {"desktop"=>[1024,"48px"],"mobile"=>[390,"30px"]}.each do |mode,(width,padding)|
      choose.call(mode)
      ready.call(0)
      wait.until do
        driver.execute_script(<<~JS, width, padding)
          const f=document.querySelector("#screen"), d=f.contentDocument;
          return d.defaultView.innerWidth===arguments[0] &&
            d.defaultView.getComputedStyle(d.querySelector(".hero")).paddingTop===arguments[1] &&
            f.getBoundingClientRect().width<=innerWidth &&
            document.documentElement.scrollWidth<=innerWidth;
        JS
      end
      3.times do |i|
        element.call("hotspot").click
        ready.call(i+1)
      end
      element.call("restart").click
      ready.call(0)
    end
    choose.call("auto")
    ready.call(0)
  end
  # Keyboard navigation remains available when the preview is narrow.
  driver.execute_script("document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'}));")
  ready.call(1)
  driver.execute_script("document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft'}));")
  ready.call(0)
  puts "W4 four preview presets, exact checkpoint navigation, viewport reflow/aspect ratio, narrow host and keyboard verified (DOM: #{dom})"
ensure
  driver.execute_cdp("Emulation.clearDeviceMetricsOverride")
  driver.execute_cdp("Emulation.setEmulatedMedia", features: [])
end
