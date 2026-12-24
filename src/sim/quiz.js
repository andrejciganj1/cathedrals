// Quiz state: which questions were answered and whether the first answer was right. Pure: no
// three.js, no DOM. States are not mutated; answer() returns a new one.
// serialize() gives { v: 1, answers: { <id>: { correct } } }, which the page keeps in localStorage.
const VERSION = 1;

function savedAnswers(saved, known) {
  const out = {};
  if (!saved || typeof saved !== "object" || saved.v !== VERSION) return out;
  const a = saved.answers;
  if (!a || typeof a !== "object" || Array.isArray(a)) return out;
  for (const [id, rec] of Object.entries(a)) {
    if (known.has(id) && rec && typeof rec.correct === "boolean") out[id] = { correct: rec.correct };
  }
  return out;
}

export function createQuiz(ids, saved) {
  const unique = [...new Set(ids)];
  return { ids: unique, answers: savedAnswers(saved, new Set(unique)) };
}

// The first answer to an id counts; later answers report `correct` for that attempt only.
export function answer(state, id, choice, correctIndex) {
  const correct = choice === correctIndex;
  if (!state.ids.includes(id) || state.answers[id]) return { state, correct };
  return { state: { ...state, answers: { ...state.answers, [id]: { correct } } }, correct };
}

export function isAnswered(state, id) {
  return !!state.answers[id];
}

export function score(state) {
  const list = Object.values(state.answers);
  return { answered: list.length, correct: list.filter((r) => r.correct).length, total: state.ids.length };
}

export function serialize(state) {
  return { v: VERSION, answers: Object.fromEntries(Object.entries(state.answers).map(([id, r]) => [id, { correct: r.correct }])) };
}
