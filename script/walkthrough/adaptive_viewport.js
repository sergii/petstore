// Viewport presets constrain the preview, not the original capture or its provenance.
const viewportPresets = Object.freeze({
  auto:{width:null,height:720},
  desktop:{width:1024,height:720},
  tablet:{width:768,height:1024},
  mobile:{width:390,height:844},
  landscape:{width:844,height:390}
});
const viewportSelect = byId("viewport-mode");
const viewportScreen = byId("screen");
const domViewport = viewportScreen.tagName === "IFRAME";
function updateViewportLabel() {
  const width = viewportScreen.clientWidth, height = viewportScreen.clientHeight;
  byId("viewport-size").textContent = width+" × "+height+" px · "+(domViewport ? "DOM reflow" : "Scaled capture");
}
function applyViewport() {
  const preset = viewportPresets[viewportSelect.value] || viewportPresets.auto;
  resetPan();
  resetFocus();
  stage.style.maxWidth = preset.width ? preset.width+"px" : "";
  if (domViewport) viewportScreen.style.height = preset.height+"px";
  // Reload the current checkpoint to cancel stale actions and measure the new layout.
  render(false);
  updateViewportLabel();
}
viewportSelect.addEventListener("change", applyViewport);
new ResizeObserver(updateViewportLabel).observe(viewportScreen);
updateViewportLabel();
