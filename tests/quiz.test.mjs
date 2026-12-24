import { test } from "node:test";
import assert from "node:assert/strict";
import { createQuiz, answer, score, serialize, isAnswered } from "../src/sim/quiz.js";

test("first answer counts, score totals", () => {
  let s = createQuiz(["a", "b"]);
  ({ state: s } = answer(s, "a", 1, 1));
  ({ state: s } = answer(s, "a", 0, 1));
  assert.deepEqual(score(s), { answered: 1, correct: 1, total: 2 });
  assert.deepEqual(score(createQuiz(["a", "b"], serialize(s))), { answered: 1, correct: 1, total: 2 });
});

test("a corrupt save is ignored", () => {
  assert.deepEqual(score(createQuiz(["a"], { nonsense: true })), { answered: 0, correct: 0, total: 1 });
  for (const bad of [null, 7, "x", [], { v: 1, answers: 3 }, { v: 1, answers: { a: { correct: "yes" } } }]) {
    assert.deepEqual(score(createQuiz(["a"], bad)), { answered: 0, correct: 0, total: 1 }, JSON.stringify(bad));
  }
});

test("answer reports this attempt; a wrong first answer stays wrong", () => {
  let s = createQuiz(["a"]);
  let r = answer(s, "a", 0, 2);
  assert.equal(r.correct, false);
  r = answer(r.state, "a", 2, 2);
  assert.equal(r.correct, true);
  assert.deepEqual(score(r.state), { answered: 1, correct: 0, total: 1 });
  assert.equal(isAnswered(r.state, "a"), true);
});

test("answers to unknown ids do not count, and saved answers to ids no longer in the quiz are dropped", () => {
  let s = createQuiz(["a"]);
  ({ state: s } = answer(s, "zzz", 0, 0));
  assert.deepEqual(score(s), { answered: 0, correct: 0, total: 1 });
  const saved = { v: 1, answers: { a: { correct: true }, gone: { correct: true } } };
  assert.deepEqual(score(createQuiz(["a", "b"], saved)), { answered: 1, correct: 1, total: 2 });
});

test("answer does not mutate the given state; serialize is plain JSON", () => {
  const s = createQuiz(["a"]);
  answer(s, "a", 0, 0);
  assert.deepEqual(score(s), { answered: 0, correct: 0, total: 1 });
  const out = serialize(answer(s, "a", 0, 0).state);
  assert.deepEqual(JSON.parse(JSON.stringify(out)), out);
});

test("duplicate ids count once", () => {
  assert.equal(score(createQuiz(["a", "a", "b"])).total, 2);
});
