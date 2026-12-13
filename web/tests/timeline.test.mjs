// node web/tests/timeline.test.mjs
import assert from "node:assert/strict";
import { buildEntries, indexOfItem, lineAt, linesOf, segmentsOf, totalOf } from "../js/timeline.js";

const line = { speaker: "host", text: "реплика", duration: 5 };
const scene = (id, topic_id, kind = "lesson") => ({
  id,
  type: "scene",
  kind,
  topic_id,
  title: id,
  lines: [line, line],
});
const quiz = (id, topic_id) => ({ id, type: "quiz", topic_id, status: "todo", intro: [line] });
const plan = (...items) => ({ topics: ["a", "b"].map((id) => ({ id, title: id.toUpperCase() })), items });
const keys = (list) => list.map((s) => s.key);
const order = (list) => list.map((e) => `${e.item.id}[${e.from}-${e.to}]`);

const base = plan(scene("a1", "a"), scene("a2", "a"), quiz("aq", "a"), scene("b1", "b"), quiz("bq", "b"));
let entries = buildEntries(base);
let parts = segmentsOf(entries, base);
assert.equal(totalOf(entries), 30);
assert.deepEqual(keys(parts), ["topic:a:0", "topic:b:0"]);
assert.deepEqual(parts[0].dots, [{ at: 20, done: false }]);

// вставка посреди сцены: начало, вставка, досмотр
const inserted = plan(scene("a1", "a"), scene("new", "a", "insert"), quiz("aq", "a"));
entries = buildEntries(inserted, { a1: [{ at: 5, ids: ["new"] }] });
assert.deepEqual(order(entries), ["a1[0-5]", "new[0-10]", "a1[5-10]", "aq[0-0]"]);
assert.deepEqual(keys(segmentsOf(entries, inserted)), ["topic:a:0", "new:0", "topic:a:1"]);
assert.equal(indexOfItem(entries, "a1", 3), 0);
assert.equal(indexOfItem(entries, "a1", 5), 2);
assert.equal(linesOf(entries[2]).length, 1);
assert.deepEqual(lineAt(entries[0], 2), { index: 0, start: 0, offset: 2 });

// тема перенесена вперёд, на старом месте короткий итог
const moved = plan(
  scene("a1", "a"),
  scene("b1", "b"),
  quiz("aq", "a"),
  scene("b-recap", "b", "recap"),
  quiz("bq", "b"),
);
parts = segmentsOf(buildEntries(moved), moved);
assert.deepEqual(keys(parts), ["topic:a:0", "moved:b:0", "topic:a:1", "covered:b:0"]);
assert.equal(parts[3].dots.length, 1);

// вопрос во время теста: сначала новая сцена, потом сам тест; взаимные вставки не теряют сцен
const atQuiz = plan(quiz("aq", "a"), scene("new", "a", "insert"));
assert.deepEqual(order(buildEntries(atQuiz, { aq: [{ at: 0, ids: ["new"] }] })), ["new[0-10]", "aq[0-0]"]);
assert.equal(buildEntries(base, { a1: [{ at: 5, ids: ["a2"] }], a2: [{ at: 5, ids: ["a1"] }] }).length, 7);
assert.equal(buildEntries({ ...base, topics: [{ id: "a", enabled: false }, { id: "b" }] }).length, 2);
console.log("timeline: ok");
