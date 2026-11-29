// Optional camera follow: a bounded transform of an already available frame.
const panButton = byId("follow-target");
let panEnabled = false, panAnchor = null, panPose = null, panRequest = 0, panMoving = false;
const panClamp = (value, min, max) => Math.max(min, Math.min(max, value));
function applyPan(pose) {
  if (!panAnchor) return;
  panPose = pose;
  focusScreen.style.transformOrigin = "0 0";
  focusScreen.style.transform = "translate("+pose.tx+"px,"+pose.ty+"px) scale("+pose.scale+")";
  hotspotElement.style.left = (panAnchor.x*pose.scale+pose.tx)+"px";
  hotspotElement.style.top = (panAnchor.y*pose.scale+pose.ty)+"px";
  placeTooltip();
}
function resetPan() {
  cancelAnimationFrame(panRequest);
  panMoving = false;
  delete stage.dataset.panning;
  if (panAnchor) {
    focusScreen.style.transform = "";
    focusScreen.style.transformOrigin = "";
    hotspotElement.style.left = panAnchor.x+"px";
    hotspotElement.style.top = panAnchor.y+"px";
  }
  panAnchor = null;
  panPose = null;
  placeTooltip();
}
function followAnchor(x, y, animate = true) {
  if (!panEnabled || hotspotElement.hidden || stage.dataset.fitted === "true") return;
  const w = focusScreen.offsetWidth, h = focusScreen.offsetHeight;
  if (!w || !h || x < 0 || x > w || y < 0 || y > h) return;
  if (panAnchor && Math.abs(panAnchor.x-x)<.1 && Math.abs(panAnchor.y-y)<.1 && panAnchor.w===w && panAnchor.h===h) {
    applyPan(panPose);
    return;
  }
  resetPan();
  let scale = 1.5;
  if (focusScreen.tagName === "IFRAME") {
    const target = focusScreen.contentDocument?.querySelector("[data-walkthrough-target]");
    if (!target) return;
    const rect = target.getBoundingClientRect();
    scale = Math.max(1, Math.min(1.8, (w-24)/Math.max(1,rect.width), (h-24)/Math.max(1,rect.height)));
  }
  panAnchor = {x,y,w,h};
  const end = {scale, tx:panClamp(w/2-x*scale,w*(1-scale),0), ty:panClamp(h/2-y*scale,h*(1-scale),0)};
  const start = {scale:1,tx:0,ty:0};
  if (currentPolicy(null, animate).camera !== "animate" || scale <= 1.001) { applyPan(end); return; }
  applyPan(start);
  panMoving = true;
  stage.dataset.panning = "true";
  const begun = performance.now();
  function tick(now) {
    if (!panAnchor || !panEnabled) return;
    const t = reducedMotion.matches ? 1 : Math.min(1,(now-begun)/motionDurations.pan);
    const ease = t*t*(3-2*t);
    applyPan({scale:1+(end.scale-1)*ease,tx:end.tx*ease,ty:end.ty*ease});
    if (t < 1) panRequest = requestAnimationFrame(tick);
    else {panMoving=false;delete stage.dataset.panning;}
  }
  panRequest = requestAnimationFrame(tick);
}
function followCurrentAnchor(animate = true) {
  if (!panEnabled || hotspotElement.hidden || !focusAvailable()) return;
  if (focusScreen.tagName === "IFRAME") {
    const r = focusScreen.contentDocument?.querySelector("[data-walkthrough-target]")?.getBoundingClientRect();
    if (r) followAnchor(r.left+r.width/2,r.top+r.height/2,animate);
  } else {
    const point = steps[index]?.hotspot;
    if (point) followAnchor(point.x*focusScreen.clientWidth,point.y*focusScreen.clientHeight,animate);
  }
}
panButton.addEventListener("click", () => {
  if (actionBusy) return;
  if (panEnabled) {
    panEnabled = false;
    delete stage.dataset.followTarget;
    resetPan();
  } else {
    resetFocus();
    panEnabled = true;
    stage.dataset.followTarget = "true";
    followCurrentAnchor();
  }
  panButton.setAttribute("aria-pressed",String(panEnabled));
  panButton.textContent = panEnabled ? "Stop following" : "Follow target";
  syncFocusButton();
});
new ResizeObserver(() => {
  if (!panEnabled) return;
  resetPan();
  followCurrentAnchor(false);
}).observe(stage);
