// Policy is independent of the DOM, rendering engine and artifact producer.
const motionDurations = Object.freeze({cursor:180, ripple:220, character:65, typingHold:120, fade:240, morph:320, scroll:350, focus:220, pan:320});
function transitionPolicy({renderer, action, guided = false, reduced = false, follow = false, hasTarget = false}) {
  const motion = guided && !reduced;
  const dom = renderer === "dom";
  return Object.freeze({
    cursor: motion && hasTarget,
    ripple: motion && hasTarget,
    typing: motion && hasTarget && dom && action === "fill-search",
    frame: !motion ? "none" : dom && action === "filter-listings" ? "morph-or-fade" : "fade",
    scroll: motion && dom && hasTarget,
    camera: !follow || !hasTarget ? "none" : motion ? "animate" : "instant"
  });
}
function currentPolicy(action, guided, hasTarget = true) {
  return transitionPolicy({renderer:byId("screen").tagName === "IFRAME" ? "dom" : "screenshot",
    action, guided, reduced:reducedMotion.matches, follow:stage.dataset.followTarget === "true", hasTarget});
}
