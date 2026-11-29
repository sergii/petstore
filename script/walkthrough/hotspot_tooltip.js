const accents = {blue:"#2563eb", teal:"#0f766e", purple:"#7c3aed", orange:"#c2410c"};
const stage = document.querySelector(".stage");
const tooltip = byId("hotspot-tooltip");
const hotspotElement = byId("hotspot");
function placeTooltip() {
  if (hotspotElement.hidden) { tooltip.hidden = true; return; }
  const s = stage.getBoundingClientRect(), h = hotspotElement.getBoundingClientRect();
  const x = h.left + h.width / 2 - s.left, y = h.top + h.height / 2 - s.top;
  if (x < 0 || x > s.width || y < 0 || y > s.height) { tooltip.hidden = true; return; }
  // Measure independently of the previous step and previous viewport position.
  tooltip.style.left = "10px";
  tooltip.style.top = "10px";
  tooltip.hidden = false;
  const bounds = tooltip.getBoundingClientRect();
  const w = bounds.width, height = bounds.height, margin = 10, gap = 29;
  const clamp = (v, min, max) => Math.max(min, Math.min(v, max));
  const candidates = [
    [x - w / 2, y + gap],
    [x - w / 2, y - gap - height],
    [x + gap, y - height / 2],
    [x - gap - w, y - height / 2]
  ];
  const positions = candidates.map(([left, top]) => [
    clamp(left, margin, s.width - w - margin),
    clamp(top, margin, s.height - height - margin)
  ]);
  const chosen = positions.find(([left, top]) =>
    x + 22 <= left || x - 22 >= left + w || y + 22 <= top || y - 22 >= top + height);
  if (!chosen || s.width < w + margin * 2 - 0.1 || s.height < height + margin * 2) { tooltip.hidden = true; return; }
  tooltip.style.left = chosen[0] + "px";
  tooltip.style.top = chosen[1] + "px";
}
function updateTooltip(step) {
  stage.style.setProperty("--hotspot-color", accents[step.accent] || accents.blue);
  byId("tooltip-title").textContent = step.title;
  byId("tooltip-description").textContent = step.description;
  placeTooltip();
}
new ResizeObserver(placeTooltip).observe(stage);
