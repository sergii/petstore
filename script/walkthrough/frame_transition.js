// Presentation only: fade an already loaded recorded/reconstructed frame.
let frameTransition = null;
function cancelFrameTransition() {
  if (frameTransition) frameTransition.cancel();
  frameTransition = null;
  delete stage.dataset.transitioning;
}
function showFrameTransition(screen, guided) {
  cancelFrameTransition();
  if (currentPolicy(steps[index-1]?.action, guided).frame === "none" || typeof screen.animate !== "function") return;
  const animation = screen.animate([{opacity:.55},{opacity:1}], {duration:motionDurations.fade,easing:"ease-out"});
  frameTransition = animation;
  stage.dataset.transitioning = "true";
  const finish = () => {
    if (frameTransition !== animation) return;
    frameTransition = null;
    delete stage.dataset.transitioning;
  };
  animation.finished.then(finish, finish);
}
reducedMotion.addEventListener("change", event => {
  if (event.matches) cancelFrameTransition();
});
