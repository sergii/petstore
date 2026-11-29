// Presentation only: fade an already loaded recorded/reconstructed frame.
let frameTransition = null;
function cancelFrameTransition() {
  if (frameTransition) frameTransition.cancel();
  frameTransition = null;
  delete stage.dataset.transitioning;
}
function showFrameTransition(screen, guided) {
  cancelFrameTransition();
  if (!guided || reducedMotion.matches || typeof screen.animate !== "function") return;
  const animation = screen.animate([{opacity:.55},{opacity:1}], {duration:240,easing:"ease-out"});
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
