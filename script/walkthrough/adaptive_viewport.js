// The reader's viewport and demonstrated application viewport are independent.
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
let viewportFit = 1;
function updateViewportLabel() {
  const width = viewportScreen.clientWidth, height = viewportScreen.clientHeight;
  const fit = viewportFit < 1 ? " · fitted " + Math.round(viewportFit*100) + "%" : "";
  byId("viewport-size").textContent = width+" × "+height+" px · "+(domViewport ? "DOM reflow" : "Scaled capture")+fit;
}
function fitLogicalViewport() {
  if (!domViewport) return false;
  const preset = viewportPresets[viewportSelect.value] || viewportPresets.auto;
  const wrapper = byId("viewport-fit");
  const old = viewportFit;
  viewportFit = preset.width ? Math.min(1,stage.clientWidth/preset.width) : 1;
  if (viewportFit <= 0) viewportFit = 1;
  viewportScreen.style.width = preset.width ? preset.width+"px" : "100%";
  if (viewportFit < 1) {
    Object.assign(wrapper.style,{position:"absolute",left:"0",top:"0",width:preset.width+"px",height:preset.height+"px",transform:"scale("+viewportFit+")",transformOrigin:"0 0"});
    stage.style.height = (preset.height*viewportFit)+"px";
  } else {
    wrapper.removeAttribute("style");
    stage.style.height = "";
  }
  stage.dataset.fitted = String(viewportFit < 1);
  byId("follow-target").disabled = viewportFit < 1;
  updateViewportLabel();
  return old !== viewportFit;
}
function applyViewport() {
  const preset = viewportPresets[viewportSelect.value] || viewportPresets.auto;
  resetPan();
  resetFocus();
  stage.style.maxWidth = preset.width ? preset.width+"px" : "";
  if (domViewport) viewportScreen.style.height = preset.height+"px";
  fitLogicalViewport();
  render(false);
  updateViewportLabel();
}
viewportSelect.addEventListener("change", applyViewport);
new ResizeObserver(updateViewportLabel).observe(viewportScreen);
new ResizeObserver(() => {
  if (!domViewport || !viewportPresets[viewportSelect.value]?.width) return;
  if (fitLogicalViewport()) render(false);
}).observe(stage);
updateViewportLabel();
