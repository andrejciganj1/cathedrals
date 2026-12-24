// Touch screens: fullscreen and landscape from the first tap, and the screen kept awake while a
// period is open (Wake Lock API). Each is best effort: browsers that refuse simply leave it.

const installed = () => typeof matchMedia === "function" &&
  (matchMedia("(display-mode: fullscreen)").matches || matchMedia("(display-mode: standalone)").matches);

const lockLandscape = () => Promise.resolve(screen.orientation?.lock?.("landscape")).catch(() => {});

// Fullscreen needs a user gesture (pointerup or click); after it, lock landscape where allowed.
// The installed app opens fullscreen from its manifest but locks landscape here: the manifest sets no
// orientation (docs/architecture.md, Installable app and offline).
export function fullscreenOnTap() {
  const root = document.documentElement;
  if (installed()) {
    lockLandscape();
    // Some browsers allow the lock only after a gesture.
    window.addEventListener("pointerup", lockLandscape, { once: true, passive: true });
    return;
  }
  if (!root.requestFullscreen) return;
  // Once per page load: a player who leaves fullscreen (back gesture) is not pulled back in by every tap.
  const go = () => {
    for (const ev of ["pointerup", "click"]) window.removeEventListener(ev, go);
    if (document.fullscreenElement) return;
    root.requestFullscreen({ navigationUI: "hide" }).then(lockLandscape).catch(() => {});
  };
  for (const ev of ["pointerup", "click"]) window.addEventListener(ev, go, { passive: true });
}

// Keep the screen on; the lock is released when the page is hidden, so take it again on return.
export function keepAwake() {
  if (!navigator.wakeLock) return;
  let lock = null;
  const take = async () => {
    if (document.visibilityState !== "visible" || (lock && !lock.released)) return;
    try { lock = await navigator.wakeLock.request("screen"); } catch { /* refused (battery saver, policy) */ }
  };
  document.addEventListener("visibilitychange", take);
  // Some browsers grant it only after a user gesture.
  window.addEventListener("pointerup", take, { passive: true });
  take();
}
