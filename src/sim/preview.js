// Preview live reload (?preview): has a new --preview build landed? Pure: no three.js, no DOM.
// loaded: the manifest each church loaded at page start (null when it could not be read: not built
// yet); now: the manifest read now (null when it cannot be read: missing, or mid-write).
// A church counts as changed when its manifest now reads and either was missing at start or carries
// another builtAt.
export function previewChanged(loaded, now) {
  return now.some((m, i) => !!m && (!loaded[i] || m.builtAt !== loaded[i].builtAt));
}
