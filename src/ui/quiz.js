// Quiz overlay content: the question and three option buttons. After a choice the buttons lock,
// the right option is marked (and the chosen one if it was wrong), and the verdict, explanation and
// score show. `onAnswer(choice)` records the answer and returns { correct, scoreText }.
// `next` (optional) adds a "Next question" button. Returns a DOM node; `node.choose(i)` answers
// as a click would (debug and page checks).
import { el } from "./overlay.js";

export function quizContent(q, ui, { onAnswer, answeredBefore = false, next = null }) {
  const root = el("article", "quiz");
  root.appendChild(el("h1", "", q.question));
  if (answeredBefore) root.appendChild(el("p", "note", ui.answeredBefore));
  const list = el("div", "options");
  const buttons = q.options.map((text, i) => {
    const b = el("button", "option", text);
    b.type = "button";
    b.addEventListener("click", () => choose(i));
    list.appendChild(b);
    return b;
  });
  root.appendChild(list);
  const result = el("div", "result");
  result.hidden = true;
  root.appendChild(result);
  const actions = el("div", "actions");
  root.appendChild(actions);
  root.appendChild(el("p", "hint", ui.close));

  let done = false;
  function choose(i) {
    if (done) return;
    done = true;
    const { correct, scoreText } = onAnswer(i);
    buttons.forEach((b, j) => {
      b.disabled = true;
      if (j === q.answer) b.classList.add("right");
      else if (j === i) b.classList.add("wrong");
    });
    result.append(
      el("p", correct ? "verdict right" : "verdict wrong", correct ? ui.correct : ui.incorrect),
      el("p", "body", q.explain),
      el("p", "score", scoreText),
    );
    result.hidden = false;
    if (next) {
      const b = el("button", "action", ui.nextQuestion);
      b.type = "button";
      b.addEventListener("click", next);
      actions.appendChild(b);
    }
  }
  root.choose = choose;
  return root;
}
