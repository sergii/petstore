// Focus is a presentation transform. The active anchor remains stationary.
const focusButton = byId("focus-target");
const focusScreen = byId("screen");
let focusScale = 1, focusAnimation = null;
function focusAvailable() {
  return stage.dataset.fitted !== "true" && !hotspotElement.hidden && focusScreen.offsetWidth > 0 && focusScreen.offsetHeight > 0 &&
    (focusScreen.tagName !== "IMG" || (focusScreen.complete && focusScreen.naturalWidth > 0));
}
function syncFocusButton() {
  focusButton.disabled = !!stage.dataset.followTarget || !focusAvailable() || (focusScale === 1 && !focusGeometry());
  focusButton.textContent = focusScale > 1 ? "Full frame" : "Focus target";
  focusButton.setAttribute("aria-pressed", String(focusScale > 1));
}
function resetFocus() {
  if (focusScale === 1 && !focusAnimation) { syncFocusButton(); return; }
  if (focusAnimation) focusAnimation.cancel();
  focusAnimation = null;
  focusScale = 1;
  focusScreen.style.transform = "";
  focusScreen.style.transformOrigin = "";
  delete stage.dataset.focused;
  syncFocusButton();
}
function focusGeometry() {
  if (!focusAvailable()) return null;
  const s = stage.getBoundingClientRect(), h = hotspotElement.getBoundingClientRect();
  const x = h.left + h.width/2 - s.left, y = h.top + h.height/2 - s.top;
  let scale = 1.5;
  if (focusScreen.tagName === "IFRAME") {
    const target = focusScreen.contentDocument?.querySelector("[data-walkthrough-target]");
    if (!target) return null;
    const r = target.getBoundingClientRect();
    // Keep the whole target in view where its current anchor permits it.
    const roomX = Math.min(x, s.width-x), roomY = Math.min(y, s.height-y);
    scale = Math.min(1.8, (2*roomX-16)/Math.max(1,r.width), (2*roomY-16)/Math.max(1,r.height));
  }
  if (!Number.isFinite(scale) || scale < 1.05) return null;
  return {x,y,scale};
}
function focusTarget() {
  if (focusScale > 1) { resetFocus(); return; }
  if (actionBusy) return;
  const geometry = focusGeometry();
  if (!geometry) return;
  const {x,y,scale} = geometry;
  focusScale = scale;
  focusScreen.style.transformOrigin = x + "px " + y + "px";
  focusScreen.style.transform = "scale(" + scale + ")";
  stage.dataset.focused = "true";
  if (!reducedMotion.matches && typeof focusScreen.animate === "function") {
    const animation = focusScreen.animate([{transform:"scale(1)"},{transform:"scale("+scale+")"}], {duration:motionDurations.focus,easing:"ease-out"});
    focusAnimation = animation;
    const finish = () => { if (focusAnimation === animation) focusAnimation = null; };
    animation.finished.then(finish, finish);
  }
  syncFocusButton();
}
focusButton.addEventListener("click", focusTarget);
new MutationObserver(() => {
  if (hotspotElement.hidden && focusScale > 1) resetFocus();
  syncFocusButton();
}).observe(hotspotElement,{attributes:true,attributeFilter:["hidden"]});
new ResizeObserver(() => { resetFocus(); }).observe(stage);
focusScreen.addEventListener("load", syncFocusButton);
reducedMotion.addEventListener("change", event => {
  if (event.matches && focusAnimation) { focusAnimation.cancel(); focusAnimation = null; }
});
syncFocusButton();
