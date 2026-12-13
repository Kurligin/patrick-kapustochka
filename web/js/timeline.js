/* План сессии -> порядок показа и отрезки дорожки. Без обращений к странице. */

// реплика без озвучки идёт по таймеру, длину прикидываем по тексту
export const lineDuration = (line) => line.duration || Math.max(1.5, line.text.length * 0.065);
export const itemDuration = (item) =>
  item.type === "scene" ? item.lines.reduce((sum, line) => sum + lineDuration(line), 0) : 0;

export const topicTitle = (plan, id) => plan.topics.find((topic) => topic.id === id)?.title ?? "";
export const topicOn = (plan, id) => plan.topics.find((topic) => topic.id === id)?.enabled !== false;

/* cuts: {item_id: [{at, ids}]} — сцену прервали на секунде at и показали сцены ids, потом досмотр.
   Сервер ставит новое после текущей сцены, а ученик видит его сразу, с места остановки. */
export function buildEntries(plan, cuts = {}) {
  const items = plan.items.filter((item) => topicOn(plan, item.topic_id));
  const byId = new Map(items.map((item) => [item.id, item]));
  const nested = new Set(
    Object.keys(cuts)
      .filter((id) => byId.has(id))
      .flatMap((id) => cuts[id].flatMap((cut) => cut.ids)),
  );
  const entries = [];
  const added = new Set();
  let start = 0;
  const push = (item, from, to) => {
    if (item.type === "scene" && to - from < 0.05) return;
    entries.push({ item, from, to, start });
    start += to - from;
  };
  const add = (item) => {
    if (!item || added.has(item.id)) return;
    added.add(item.id);
    let from = 0;
    for (const cut of [...(cuts[item.id] ?? [])].sort((a, b) => a.at - b.at)) {
      if (item.type === "scene") {
        push(item, from, cut.at);
        from = cut.at;
      }
      cut.ids.forEach((id) => add(byId.get(id)));
    }
    push(item, from, itemDuration(item));
  };
  items.forEach((item) => nested.has(item.id) || add(item));
  items.forEach(add); // взаимно вложенные сцены не теряем
  return entries;
}

export const totalOf = (entries) => entries.reduce((sum, entry) => sum + entry.to - entry.from, 0);

export function indexOfItem(entries, itemId, offset = 0) {
  const last = entries.findLastIndex((e) => e.item.id === itemId && e.from <= offset + 0.001);
  return last >= 0 ? last : entries.findIndex((e) => e.item.id === itemId);
}

/* Реплики куска и секунда, с которой начинается каждая. */
export function linesOf(entry) {
  let at = 0;
  return entry.item.lines
    .map((line) => {
      const start = at;
      at += lineDuration(line);
      return { line, start };
    })
    .filter(({ start }) => start >= entry.from - 0.001 && start < entry.to - 0.001);
}

export function lineAt(entry, offset) {
  const lines = linesOf(entry);
  const index = Math.max(
    0,
    lines.findLastIndex(({ start }) => start <= offset + 0.001),
  );
  return { index, start: lines[index].start, offset: Math.max(0, offset - lines[index].start) };
}

/* Отрезки дорожки: соседние сцены темы вместе, вопросы точками, сцены по вопросам ученика отдельно. */
export function segmentsOf(entries, plan) {
  const order = new Map(plan.items.map((item, i) => [item.id, i]));
  const recaps = new Map(
    plan.items.filter((i) => i.kind === "recap").map((i) => [i.topic_id, order.get(i.id)]),
  );
  const kindOf = (item) => {
    if (item.type === "quiz") return "quiz";
    if (item.kind === "recap") return "covered";
    if (item.kind === "insert" || item.kind === "answer") return "own";
    return recaps.get(item.topic_id) > order.get(item.id) ? "moved" : "topic";
  };
  const used = new Map();
  const segments = [];
  for (const entry of entries) {
    const { item } = entry;
    const kind = kindOf(item);
    let last = segments.at(-1);
    const sameTopic = last?.topicId === item.topic_id;
    const joins =
      sameTopic &&
      (kind === "quiz" ||
        (kind === last.kind && kind !== "own") ||
        (kind === "topic" && last.kind === "quiz"));
    if (!joins) {
      const base = kind === "own" ? item.id : `${kind === "quiz" ? "topic" : kind}:${item.topic_id}`;
      const count = used.get(base) ?? 0;
      used.set(base, count + 1);
      const title = topicTitle(plan, item.topic_id);
      last = {
        key: `${base}:${count}`,
        kind,
        topicId: item.topic_id,
        title: kind === "own" ? item.title : title,
        rest: count > 0,
        start: entry.start,
        duration: 0,
        entries: [],
        dots: [],
      };
      segments.push(last);
    } else if (kind === "topic") last.kind = "topic";
    if (kind === "quiz") last.dots.push({ at: last.duration, done: item.status !== "todo" });
    last.entries.push(entry);
    last.duration += entry.to - entry.from;
  }
  return segments;
}
