const cursor = byId("guide-cursor"), ripple = byId("guide-ripple");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
let actionGeneration = 0, actionBusy = false, activeAnimations = [], typingField = null, typingOriginal = "";
function cancelAction() {
  actionGeneration++;
  for (const animation of activeAnimations) animation.cancel();
  activeAnimations = [];
  if (typingField) typingField.value = typingOriginal;
  typingField = null;
  cursor.hidden = true;
  ripple.hidden = true;
  actionBusy = false;
  stage.removeAttribute("aria-busy");
}
function pauseAction(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }
async function animateOverlay(element, keyframes, duration) {
  const animation = element.animate(keyframes, {duration, easing:"ease-out", fill:"forwards"});
  activeAnimations.push(animation);
  try { await animation.finished; } catch { /* Navigation cancels the animation. */ }
}
function recordedTyping(step, nextStep) {
  // Only the explicitly supported synthetic search field; never execute application scripts.
  if (step.action !== "fill-search" || !nextStep?.markup) return null;
  const field = byId("screen").contentDocument?.querySelector('input[type="search"][data-walkthrough-target="true"]');
  if (!field) return null;
  const template = document.createElement("template");
  template.innerHTML = nextStep.markup;
  const nextField = template.content.querySelector('input[type="search"]');
  const value = nextField?.getAttribute("value");
  if (typeof value !== "string" || value.length > 80 || !value.startsWith(field.value)) return null;
  return {field, value};
}
async function playAction() {
  if (actionBusy || panMoving || index >= steps.length - 1 || hotspotElement.hidden) return;
  const policy = currentPolicy(steps[index].action, true);
  if (!policy.cursor || typeof cursor.animate !== "function") { move(1); return; }
  cancelAction();
  const generation = actionGeneration, step = steps[index];
  actionBusy = true;
  stage.setAttribute("aria-busy", "true");
  const valid = () => actionGeneration === generation;
  try {
    const s = stage.getBoundingClientRect(), h = hotspotElement.getBoundingClientRect();
    const x = h.left + h.width / 2 - s.left, y = h.top + h.height / 2 - s.top;
    cursor.style.left = x + "px";
    cursor.style.top = y + "px";
    cursor.hidden = false;
    await animateOverlay(cursor, [{transform:"translate(-28px,18px)",opacity:0},{transform:"translate(-3px,-3px)",opacity:1}], motionDurations.cursor);
    if (!valid()) return;
    ripple.style.left = x + "px";
    ripple.style.top = y + "px";
    ripple.hidden = false;
    await animateOverlay(ripple, [{transform:"translate(-50%,-50%) scale(.5)",opacity:1},{transform:"translate(-50%,-50%) scale(1.45)",opacity:0}], motionDurations.ripple);
    if (!valid()) return;
    ripple.hidden = true;
    const typing = policy.typing ? recordedTyping(step, steps[index + 1]) : null;
    if (typing) {
      typingField = typing.field;
      typingOriginal = typingField.value;
      const prefix = typingOriginal;
      for (const character of Array.from(typing.value.slice(prefix.length))) {
        if (!valid()) return;
        typingField.value += character;
        await pauseAction(motionDurations.character);
      }
      if (!valid()) return;
      await pauseAction(motionDurations.typingHold);
    }
    if (valid()) move(1, true);
  } finally {
    if (valid()) cancelAction();
  }
}
reducedMotion.addEventListener("change", event => {
  if (event.matches && actionBusy) move(1);
});
