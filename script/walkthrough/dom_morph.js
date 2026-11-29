// Scoped, derived FLIP reflow for the synthetic listing grid. No application scripts run.
let activeMorph = null;
function cancelDomMorph(reposition = false) {
  const current = activeMorph;
  activeMorph = null;
  delete stage.dataset.morphing;
  if (!current) return;
  for (const animation of current.animations) animation.cancel();
  if (reposition) current.onDone();
}
function gridLayout(doc) {
  if (!doc?.defaultView || doc.querySelectorAll(".listing-grid").length !== 1) return null;
  const grid = doc.querySelector(".listing-grid");
  const origin = grid.getBoundingClientRect();
  const cards = new Map();
  for (const node of grid.children) {
    const key = node.getAttribute("data-walkthrough-key");
    if (!node.matches("article.listing-card") || !key || cards.has(key)) return null;
    const rect = node.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    cards.set(key, {node, x:rect.left-origin.left, y:rect.top-origin.top, width:rect.width, height:rect.height});
  }
  return {width:doc.defaultView.innerWidth, cards};
}
function startDomMorph(previous, doc, onDone) {
  if (!previous || reducedMotion.matches) return false;
  const next = gridLayout(doc);
  if (!next || next.width !== previous.width || next.cards.size >= previous.cards.size) return false;
  // Only a known filter operation that retains a strict subset of uniquely identified cards.
  if ([...next.cards.keys()].some(key => !previous.cards.has(key))) return false;
  const animations = [];
  for (const [key, card] of next.cards) {
    const before = previous.cards.get(key);
    const dx = before.x-card.x, dy = before.y-card.y;
    const sx = before.width/card.width, sy = before.height/card.height;
    if (Math.max(Math.abs(dx), Math.abs(dy), Math.abs(before.width-card.width), Math.abs(before.height-card.height)) < 2) continue;
    if (sx < .25 || sx > 4 || sy < .25 || sy > 4 || typeof card.node.animate !== "function") continue;
    animations.push(card.node.animate([
      {transformOrigin:"top left", transform:`translate(${dx}px,${dy}px) scale(${sx},${sy})`},
      {transformOrigin:"top left", transform:"none"}
    ], {duration:motionDurations.morph, easing:"ease-out"}));
  }
  if (!animations.length) return false;
  const current = {animations, onDone};
  activeMorph = current;
  stage.dataset.morphing = "true";
  Promise.allSettled(animations.map(animation => animation.finished)).then(() => {
    if (activeMorph !== current) return;
    cancelDomMorph(true);
  });
  return true;
}
reducedMotion.addEventListener("change", event => {
  if (event.matches) cancelDomMorph(true);
});
