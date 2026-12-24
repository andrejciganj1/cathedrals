// One full-screen HTML overlay shared by the info panel, the period menu, the start screen and the quiz.
// Only one is open at a time. Keys: E, T or Escape close it (by event.code); walking resumes. A click outside the card
// closes it too; a click on the card itself (text, scrollbar) or on a button or link does
// not. A modal overlay (the start screen) closes only from code. While input is locked (pointer lock
// or the page-check free mode) the main loop handles E and T through input.consume(), so this
// listener stays out of the way and no key is handled twice.
// Arrow keys move the focus between the card's buttons of class "nav" (the period menu); Enter
// presses the focused one (the browser does that for a focused button).
export function createOverlay(root, { inputActive, resume, onChange = () => {} }) {
  let kind = null;
  let modal = false;
  const card = document.createElement("div");
  card.className = "card";
  root.appendChild(card);
  root.hidden = true;

  // opts.modal: no key or outside click closes it. opts.focus: the button to focus first.
  // opts.book: the card is the lectern's open book (ui/book.js), with these CSS custom properties;
  // opts.reading: the camera leans over the book on the lectern, so the scene is not dimmed.
  let bookVars = [];
  function show(k, node, opts = {}) {
    kind = k;
    modal = !!opts.modal;
    card.dataset.kind = k;
    for (const v of bookVars) card.style.removeProperty(v);
    bookVars = Object.keys(opts.book ?? {});
    for (const [v, val] of Object.entries(opts.book ?? {})) card.style.setProperty(v, val);
    card.classList.toggle("book", !!opts.book);
    root.classList.toggle("reading", !!opts.reading);
    card.replaceChildren(node);
    card.scrollTop = 0;
    root.hidden = false;
    onChange(kind);
    opts.focus?.focus({ preventScroll: true });
  }
  // However it is closed (key, click, button), walking resumes: a paused input hears no key, so a
  // close that forgot to would leave the page dead. Not when onChange opened another part.
  function close() {
    if (!kind) return;
    kind = null;
    modal = false;
    root.hidden = true;
    card.replaceChildren();
    onChange(kind);
    if (!kind) resume();
  }

  root.addEventListener("click", (e) => {
    if (modal || e.target.closest("button, a") || card.contains(e.target)) return;
    close();
  });
  const NAV = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 };
  const DIGIT = { Digit1: 0, Digit2: 1, Digit3: 2 };
  window.addEventListener("keydown", (e) => {
    if (!kind || inputActive()) return;
    if (NAV[e.code]) {
      const list = [...card.querySelectorAll("button.nav")];
      if (!list.length) return;
      e.preventDefault();
      const i = list.indexOf(document.activeElement);
      const next = i < 0 ? (NAV[e.code] > 0 ? 0 : list.length - 1) : (i + NAV[e.code] + list.length) % list.length;
      list[next].focus();
      return;
    }
    if (modal || e.repeat) return;
    if (kind === "quiz" && DIGIT[e.code] !== undefined && !e.ctrlKey && !e.metaKey && !e.altKey) {
      const btn = card.querySelectorAll("button.option")[DIGIT[e.code]];
      if (btn && !btn.disabled) {
        e.preventDefault();
        btn.click();
      }
      return;
    }
    if (e.code === "Escape" || e.code === "KeyE" || e.code === "KeyT") {
      e.preventDefault();
      close();
    }
  });

  return { show, close, isOpen: () => kind !== null, isModal: () => modal, kind: () => kind };
}

export function el(tag, className, text) {
  const n = document.createElement(tag);
  if (className) n.className = className;
  if (text !== undefined) n.textContent = text;
  return n;
}
