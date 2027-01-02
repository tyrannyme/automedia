import { animate } from "motion";

const playback = animate("#box", { left: "560px" }, { duration: 2, ease: "linear" });
playback.pause();
window.automedia.registerRenderer((context) => {
  playback.time = context.timeSeconds;
});
