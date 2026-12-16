/* Урок: показ сцен, перебивание вопросом, тесты, перестройка дорожки. */
import { api, features, loadSession, newSession, saved } from "./api.js";
import { $, calm, hideToast, html, icon, mmss, toast } from "./dom.js";
import { moveMouths } from "./hosts.js";
import { cancelMic, mic, startMic, stopMic } from "./mic.js";
import * as speech from "./speech.js";
import { caption, fit, focusField, highlight, nameOf, pair, slide } from "./stage.js";
import {
  buildEntries,
  indexOfItem,
  itemDuration,
  lineAt,
  linesOf,
  segmentsOf,
  topicTitle,
  totalOf,
} from "./timeline.js";

const HOLD_MS = 300; // дольше — запись голоса, короче — поле ввода
const NOTICE_MS = 5000;

export async function openLesson(courseId, render) {
  let session = await loadSession(courseId);
  if (!session) {
    // во время озвучки сервер дал бы сессию без части тем
    const { status } = await api(`courses/${courseId}`);
    if (status !== "published") throw new Error("Урок ещё не опубликован");
    session = await newSession(courseId);
  }
  return lesson({ session, render, back: { href: `#/learn/${courseId}`, title: session.title } });
}

/* Просмотр готовой темы владельцем: без вопросов и без сохранения места. */
export async function openTopic(courseId, topicId, render) {
  const course = await api(`courses/${courseId}`);
  const items = (course.plan?.items ?? []).filter(
    (item) => item.topic_id === topicId && item.type === "scene",
  );
  if (!items.length) throw new Error("В этой теме пока нет сцен");
  return lesson({
    session: { ...course, plan: { ...course.plan, items }, cursor: null },
    render,
    back: { href: `#/owner/course/${courseId}/build`, title: "Сборка урока" },
    viewOnly: true,
  });
}

function lesson({ session, render, back, viewOnly = false }) {
  const { hosts } = session;
  const cutsKey = `cuts:${session.id}`;
  const seenKey = `seen:${session.id}`;
  let { plan } = session;
  let cuts = viewOnly ? {} : (saved.get(cutsKey) ?? {});
  let entries = buildEntries(plan, cuts);
  let pos = { index: 0, offset: 0 }; // offset — секунда внутри сцены
  let mode = "lesson"; // lesson, think, answer, quiz, end
  let playing = false;
  let resumeAfterChat = false;
  let chat = false;
  let answer = null;
  let quiz = null;
  let said = null; // реплика, которая звучит в ответе или разборе
  let turn = 0; // номер вопроса: ответ на прошлый уже не перебивает урок
  let hushed = false; // ученик уже говорит или пишет дальше: пришедший ответ показываем без звука
  let busy = false;
  let closed = false;
  let segments = segmentsOf(entries, plan);
  const log = [];

  const entry = () => entries[pos.index];
  const refresh = () => closed || render();

  if (session.cursor) {
    const index = indexOfItem(entries, session.cursor.item_id, session.cursor.offset);
    if (index >= 0) pos = { index, offset: Math.min(session.cursor.offset, entries[index].to) };
  }

  /* --- место в уроке --- */

  function sync() {
    const now = mode === "lesson" && playing && speech.position();
    if (now) pos.offset = Math.min(entry().to, linesOf(entry())[now.index].start + now.offset);
  }
  const time = () => {
    sync();
    return entry().start + pos.offset - entry().from;
  };
  let savedCursor = "";
  function save() {
    if (viewOnly) return;
    sync();
    const cursor = { item_id: entry().item.id, offset: Math.max(0, pos.offset) };
    const text = JSON.stringify(cursor);
    if (text === savedCursor) return;
    savedCursor = text;
    api(`sessions/${session.id}/cursor`, { method: "PUT", json: cursor, keepalive: true }).catch(() => {
      savedCursor = ""; // сохранится со следующей репликой
    });
  }

  function rebuild() {
    sync();
    const { item, from } = entry();
    entries = buildEntries(plan, cuts);
    segments = segmentsOf(entries, plan);
    const same = entries.findIndex((e) => e.item.id === item.id && e.from === from && e.to >= pos.offset);
    pos.index = Math.max(0, same >= 0 ? same : indexOfItem(entries, item.id, pos.offset));
  }
  function apply(next) {
    if (!next || next.version < plan.version) return; // пришёл устаревший план
    plan = next;
    rebuild();
  }

  /* --- показ --- */

  const failed = (error) => {
    playing = false;
    toast(error.message, "Повторить", () => {
      resume();
      refresh();
    });
    refresh();
  };

  function playHere() {
    const { item } = entry();
    answer = null;
    said = null;
    if (item.type === "quiz") {
      openQuiz(item);
      return;
    }
    if (pos.offset >= entry().to - 0.05) {
      next();
      return;
    }
    const lines = linesOf(entry());
    const at = lineAt(entry(), pos.offset);
    mode = "lesson";
    playing = true;
    speech.play(
      lines.map(({ line }) => line),
      {
        index: at.index,
        offset: at.offset,
        onLine: (i) => {
          pos.offset = Math.max(pos.offset, lines[i].start);
          const after = entries[pos.index + 1]?.item;
          if (i === lines.length - 1 && after) speech.preload((after.lines ?? after.intro).slice(0, 2));
          if (notice()?.item_id === item.id) seen(notice());
          save();
          refresh();
        },
        onEnd: () => {
          pos.offset = entry().to;
          next();
          refresh();
        },
        onError: failed,
      },
    );
  }
  function next() {
    let index = pos.index + 1;
    while (entries[index]?.item.type === "quiz" && entries[index].item.status !== "todo") index++;
    if (index < entries.length) {
      pos = { index, offset: entries[index].from };
      playHere();
      return;
    }
    speech.stop();
    playing = false;
    pos = { index: entries.length - 1, offset: entries.at(-1).to };
    mode = "end";
    chat = false;
    answer = null;
    save();
  }
  function pause() {
    sync();
    if (mode === "lesson") speech.stop();
    playing = false;
    save();
  }
  /* Вернуться к уроку после вопроса: фразу, на которой перебили, повторяем целиком. */
  function resume() {
    turn++;
    hushed = false;
    cancelMic();
    speech.stop();
    chat = false;
    resumeAfterChat = false;
    const { item } = entry();
    if (item.type === "scene" && pos.offset < entry().to) pos.offset = lineAt(entry(), pos.offset).start;
    playHere();
  }
  /* Показать сцены ids сейчас, текущую досмотреть после них. */
  function detour(ids) {
    const { item } = entry();
    const at =
      item.type === "quiz" ? 0 : pos.offset < entry().to ? lineAt(entry(), pos.offset).start : entry().to;
    for (const list of Object.values(cuts))
      list.forEach((cut) => (cut.ids = cut.ids.filter((id) => !ids.includes(id))));
    (cuts[item.id] ??= []).push({ at, ids });
    saved.set(cutsKey, cuts);
    speech.stop();
    playing = false;
    chat = false;
    turn++;
    rebuild();
    const index = entries.findIndex((e) => e.item.id === ids[0]);
    pos = { index, offset: entries[index].from };
    playHere();
  }
  function seek(t) {
    let index = entries.findIndex((e) => t >= e.start && t < e.start + e.to - e.from);
    if (index < 0) index = entries.length - 1;
    jump(index, Math.min(entries[index].to, entries[index].from + t - entries[index].start));
  }
  function jump(index, offset) {
    const go = playing || mode !== "lesson" || entries[index].item.type === "quiz";
    speech.stop();
    playing = false;
    turn++;
    mode = "lesson";
    pos = { index, offset };
    if (go) playHere();
    save();
  }

  /* --- вопрос ученика --- */

  let pressed = false;
  let pressTimer;
  let releasedAt = 0;

  function interrupt() {
    if (mode === "lesson" && playing) resumeAfterChat = true;
    hushed = true;
    pause();
    speech.stop();
  }
  /* Нажали «Спросить»: речь обрывается сразу, а дальше смотрим, удерживают ли кнопку. */
  function press() {
    if (pressed) return;
    pressed = true;
    interrupt();
    refresh();
    if (!features.voice) return; // без распознавания удержание просто открывает чат
    pressTimer = setTimeout(() => {
      chat = true;
      record("hold", "#q");
    }, HOLD_MS);
  }
  function release() {
    if (!pressed) return;
    pressed = false;
    releasedAt = performance.now();
    clearTimeout(pressTimer);
    if (mic.owner !== "hold") openChat();
    else if (mic.state === "wait") {
      cancelMic();
      toast("Микрофон ещё включался. Удерживайте кнопку и говорите");
      openChat();
    } else stopMic();
  }
  function openChat() {
    interrupt();
    chat = true;
    refresh();
    focusField("#q");
  }
  function record(owner, field) {
    speech.stop();
    startMic(owner, {
      onChange: refresh,
      onText: (text) => {
        refresh();
        const input = $(field);
        if (!input) return;
        input.value = `${input.value} ${text}`.trim();
        focusField(field);
      },
      onError: (message) => {
        toast(message);
        refresh();
        focusField(field);
      },
    });
  }

  async function ask(text) {
    const my = ++turn;
    hushed = false;
    cancelMic();
    pause();
    speech.stop();
    answer = { question: text };
    mode = "think";
    chat = true;
    log.push({ mine: true, text });
    refresh();
    let result;
    try {
      result = await api(`sessions/${session.id}/ask`, {
        method: "POST",
        json: { text, item_id: entry().item.id },
      });
    } catch (error) {
      log.push({ text: `Вопрос не отправлен. ${error.message}` });
      if (my === turn) {
        mode = "answer";
        answer.error = error.message;
      }
      refresh();
      return;
    }
    if (closed) return;
    const known = new Set(plan.items.map((item) => item.id));
    apply(result.plan);
    const reply = {
      question: text,
      ...result,
      added: result.plan.items.filter((item) => !known.has(item.id)).map((item) => item.id),
    };
    if (result.route === "missing") waiting = true;
    // при вставке сам ответ звучит в новой сцене, в lines только подводка к ней
    const scene = plan.items.find((item) => item.id === reply.added[0] && item.kind === "insert");
    const full = scene ? scene.lines.filter((line) => line.speaker === "expert") : result.lines;
    log.push({
      text: full.map((line) => line.text).join(" "),
      note:
        result.route === "missing"
          ? "Вопрос передан владельцу курса"
          : result.source && `Раздел «${result.source.title}»`,
    });
    if (my === turn) showAnswer(reply);
    else if (mode === "lesson" || mode === "quiz" || mode === "end")
      toast("Ответ на ваш вопрос готов", "Показать", () => {
        pause();
        hushed = false;
        showAnswer(reply);
        refresh();
      });
    refresh();
  }
  function showAnswer(reply) {
    turn++;
    answer = reply;
    mode = "answer";
    playing = false;
    said = null;
    if (hushed) return;
    const shown = turn;
    say(reply.lines, () => {
      if (reply.route === "insert" && shown === turn && mode === "answer") actions.addins();
    });
  }
  function say(lines, onEnd) {
    said = lines[0] ?? null;
    speech.play(lines, {
      onLine: (i) => {
        said = lines[i];
        refresh();
      },
      onEnd: () => {
        onEnd?.();
        refresh();
      },
      onError: (error) => {
        toast(error.message);
        onEnd?.();
        refresh();
      },
    });
  }

  async function tellNow() {
    const my = turn;
    const { topic_id: topicId } = answer.later;
    const result = await api(`sessions/${session.id}/tell-now`, {
      method: "POST",
      json: { topic_id: topicId, item_id: entry().item.id },
    });
    if (closed) return;
    apply(result.plan);
    if (my !== turn) return;
    const from = plan.items.findIndex((item) => item.id === result.next_item_id);
    const ids = [];
    for (const item of plan.items.slice(from)) {
      if (item.topic_id !== topicId || item.type !== "scene" || item.kind === "recap") break;
      ids.push(item.id);
    }
    detour(ids);
    toast(`Тему «${topicTitle(plan, topicId)}» разбираем сейчас`);
  }

  /* --- ответ владельца --- */

  let waiting = session.questions?.some((question) => question.status === "open") ?? false;
  let told = null;
  const notice = () => {
    const done = saved.get(seenKey) ?? [];
    return session.notices?.find(
      (n) => !done.includes(n.id) && plan.items.some((item) => item.id === n.item_id),
    );
  };
  const seen = (n) => {
    saved.set(seenKey, [...(saved.get(seenKey) ?? []), n.id]);
    hideToast();
  };
  function watchNotice() {
    const n = notice();
    seen(n);
    pause();
    if (entry().item.id === n.item_id) resume();
    else detour([n.item_id]);
  }
  function announce() {
    const n = notice();
    if (!n || told === n.id) return;
    told = n.id;
    toast(`Владелец курса ответил на вопрос «${n.question}»`, "Посмотреть", () => {
      if (notice()) watchNotice();
      refresh();
    });
  }
  const poll = setInterval(async () => {
    if (!waiting || viewOnly) return;
    const fresh = await api(`sessions/${session.id}`).catch(() => null);
    if (!fresh || closed) return;
    session.notices = fresh.notices;
    waiting = fresh.questions.some((question) => question.status === "open");
    const version = plan.version;
    apply(fresh.plan);
    announce();
    if (plan.version !== version || notice()) refresh();
  }, NOTICE_MS);
  if (!viewOnly) setTimeout(() => closed || announce(), 600);

  /* --- вопросы урока --- */

  function openQuiz(item) {
    mode = "quiz";
    playing = false;
    // вернулись к начатому вопросу
    if (quiz?.id === item.id && (item.status === "todo" || quiz.result)) {
      if (quiz.phase === "talk") discuss(quiz);
      return;
    }
    if (item.status !== "todo") {
      next();
      return;
    }
    quiz = { id: item.id, phase: "ask", round: 1, pick: null, result: null };
    save();
    // после смены вводной прежнее вступление уже не подходит к вопросу
    if (speech.unlocked() && item.intro.some((line) => item.question.includes(line.text))) say(item.intro);
  }
  async function sendQuiz(json) {
    if (busy) return null;
    const mine = quiz;
    busy = true;
    speech.stop();
    refresh();
    try {
      const result = await api(`sessions/${session.id}/quiz/${mine.id}`, { method: "POST", json });
      if (closed) return null;
      apply(result.plan);
      return result;
    } catch (error) {
      // вопрос уже принят в другой вкладке: берём свежий план
      if (error.status === 409) apply((await api(`sessions/${session.id}`)).plan);
      throw error;
    } finally {
      busy = false;
    }
  }
  const here = (mine) => mode === "quiz" && quiz === mine && !chat;

  async function pick(index) {
    if (quiz.pick != null || busy) return;
    const mine = quiz;
    mine.pick = index;
    try {
      mine.result = await sendQuiz({ choice: index });
    } catch (error) {
      mine.pick = null;
      throw error;
    }
    if (mine.result && here(mine)) say(mine.result.lines);
  }
  async function solve(text) {
    const mine = quiz;
    const result = await sendQuiz({ text });
    if (!result) return;
    mine.result = result;
    mine.reply = text;
    if (result.done) mine.phase = "done";
    else mine.phase = "talk";
    if (!here(mine)) return;
    if (result.done) say(result.lines);
    else discuss(mine);
  }
  function discuss(mine) {
    say(mine.result.lines, () => mine.phase === "talk" && nextRound(mine));
  }
  function nextRound(mine) {
    speech.stop();
    mine.phase = "ask";
    mine.round++;
  }
  async function skip() {
    const mine = quiz;
    const count = plan.items.length;
    const result = await sendQuiz({ skip: true });
    if (!result) return;
    if (plan.items.length > count) toast("Этот вопрос вернётся в конце урока");
    if (quiz === mine && mode === "quiz") next();
  }

  /* --- разметка --- */

  const button = (action, text, main) =>
    html`<button class="btn ${main ? "pri" : ""}" data-a="${action}" ${busy ? "disabled" : ""}>
      ${text}
    </button>`;
  const quote = (source) =>
    source ? html`<div class="quote">${source.quote}<span>Раздел «${source.title}»</span></div>` : "";
  const micHint = (owner) =>
    ({
      wait: "Включаем микрофон…",
      rec:
        owner === "hold"
          ? "Говорите и отпустите, когда закончите"
          : "Говорите и нажмите ещё раз, когда закончите",
      stt: "Распознаём речь…",
    })[mic.state] ?? "";

  function answerView() {
    if (mode === "think")
      return html`<div class="answer" data-key="think">
        <div class="q">${answer.question}</div>
        <p class="mut">Ищу в материалах…</p>
      </div>`;
    if (answer.error)
      return html`<div class="answer" data-key="error">
        <div class="q">${answer.question}</div>
        <p>${answer.error}</p>
        <div class="acts">
          ${button("again", "Спросить ещё раз", true)}${button("resume", "Продолжить урок")}
        </div>
      </div>`;
    const go = mode === "answer" && entry().item.type === "quiz" ? "Вернуться к вопросу" : "Продолжить урок";
    const { later } = answer;
    const start = later && entries.find((e) => e.item.id === later.item_id)?.start;
    const acts =
      {
        later: () => [
          button("tellnow", "Рассказать сейчас", true),
          button("resume", `Подождать до ${mmss(start ?? 0)}`),
        ],
        insert: () => [button("addins", "Посмотреть подробнее", true), button("resume", go)],
      }[answer.route]?.() ?? button("resume", go, true);
    return html`<div class="answer" data-key="answer-${turn}">
      <div class="q">${answer.question}</div>
      <p>${answer.lines.map((line) => line.text).join(" ")}</p>
      ${quote(answer.source)}
      <div class="acts">${acts}</div>
    </div>`;
  }

  function quizView() {
    const { item } = entry();
    const { result } = quiz;
    if (item.mode === "situation") return situationView(item);
    const right = result?.correct;
    return html`<div class="answer" data-key="quiz-${item.id}">
      <p>${item.question}</p>
      <div class="quiz">
        ${item.options.map(
          (option, i) =>
            html`<button
              class="opt ${result && quiz.pick === i ? (right ? "right" : "wrong") : ""}"
              data-a="pick"
              data-i="${i}"
              aria-pressed="${String(quiz.pick === i)}"
              ${quiz.pick != null ? "disabled" : ""}
            >
              <span>${option}</span>${result && quiz.pick === i ? icon(right ? "ok" : "x") : ""}
            </button>`,
        )}
      </div>
      ${result ? html`<div class="why">${result.lines.map((line) => line.text).join(" ")}</div>` : ""}
      <div class="acts">
        ${result ? button("next", "Дальше", true) : quiz.pick == null ? button("skip", "Пропустить") : ""}
      </div>
    </div>`;
  }
  function situationView(item) {
    const { result } = quiz;
    if (quiz.phase === "talk")
      return html`<div class="answer" data-key="talk">
        <div class="q">Вы: ${quiz.reply}</div>
        <p><b class="who">${nameOf(hosts, said)}</b>${said?.text}</p>
        <div class="acts">${button("round", "Дальше", true)}</div>
      </div>`;
    if (quiz.phase === "done")
      return html`<div class="answer" data-key="done">
        <div class="q">Вы: ${quiz.reply}</div>
        <p>${result.lines.map((line) => line.text).join(" ")}</p>
        ${quote(result.source)}
        <div class="acts">${button("next", "Дальше", true)}</div>
      </div>`;
    const on = mic.owner === "sit";
    return html`<form class="answer" data-key="sit-${quiz.round}" data-a="solve">
      <p>${item.question}</p>
      <textarea
        id="sit"
        maxlength="1000"
        placeholder="Что вы сделаете?"
        aria-label="Ваше решение"
        ${busy ? "disabled" : ""}
      ></textarea>
      <div class="acts">
        <button class="btn pri" ${busy ? "disabled" : ""}>${busy ? "Разбираем…" : "Ответить"}</button>
        ${
          features.voice
            ? html`<button
                type="button"
                class="btn ${on ? "rec" : ""}"
                data-a="sitmic"
                ${busy ? "disabled" : ""}
              >
                ${icon("mic")}${on ? (mic.state === "rec" ? "Готово" : "Секунду…") : "Сказать"}
              </button>`
            : ""
        }
        ${button("skip", "Пропустить")}
      </div>
    </form>`;
  }
  const endView = () =>
    html`<div class="answer" data-key="end">
      <p>Урок пройден</p>
      <div class="acts">
        <a class="btn pri" href="${back.href}">К темам курса</a>
        ${viewOnly ? "" : button("restart", "Пройти заново")}
      </div>
    </div>`;

  function stage() {
    const { item } = entry();
    const over = mode !== "lesson";
    const line =
      item.type === "scene" && !over ? linesOf(entry())[lineAt(entry(), pos.offset).index]?.line : null;
    const box = { think: answerView, answer: answerView, quiz: quizView, end: endView }[mode]?.() ?? "";
    const speaker = over ? (speech.speaking() ? said?.speaker : null) : line?.speaker;
    return html`<section class="stage ${over ? "answering" : ""}" aria-label="Урок">
      ${item.type === "scene" ? slide(item) : ""}${box}
      ${line ? caption(hosts, line) : ""}${pair(hosts, speaker)}
    </section>`;
  }

  function chatView() {
    if (!chat) return "";
    const on = mic.owner === "hold" || mic.owner === "chat";
    return html`<aside class="card chat" data-key="chat" aria-label="Вопросы">
      <header>
        Вопросы<button class="round" style="background:none" data-a="closechat" aria-label="Закрыть вопросы">
          ${icon("x")}
        </button>
      </header>
      <div class="log">
        ${
          log.length
            ? log.map(
                (m) =>
                  html`<div class="msg ${m.mine ? "me" : ""}">
                    ${m.text}${m.note ? html`<small>${m.note}</small>` : ""}
                  </div>`,
              )
            : html`<div class="mut">
                ${features.voice ? "Спросите голосом или напишите" : "Напишите вопрос"}
              </div>`
        }
      </div>
      ${on ? html`<div class="michint" role="status">${micHint(mic.owner)}</div>` : ""}
      <form class="ask" data-a="send">
        <textarea id="q" rows="1" maxlength="500" placeholder="Ваш вопрос" aria-label="Ваш вопрос"></textarea>
        ${
          features.voice
            ? html`<button
                type="button"
                class="round ${on ? "rec" : ""}"
                data-a="chatmic"
                aria-label="${mic.state === "rec" ? "Закончить запись" : "Сказать голосом"}"
              >
                ${icon("mic")}
              </button>`
            : ""
        }
        <button class="round pri" aria-label="Отправить">${icon("send")}</button>
      </form>
    </aside>`;
  }

  function trackView() {
    const groups = [];
    for (const segment of segments) {
      const own = segment.kind === "own" || segment.kind === "moved";
      if (own && groups.at(-1)?.own) groups.at(-1).list.push(segment);
      else groups.push({ own, list: [segment] });
    }
    const grow = (segment) => Math.max(segment.duration, 5);
    const part = (s, label) =>
      html`<button
        class="part ${s.kind === "own" || s.kind === "moved" ? "ins" : ""} ${s.kind === "covered" ? "cov" : ""}"
        data-key="${s.key}"
        data-a="seek"
        style="flex-grow:${grow(s)}"
        title="${s.title}"
        aria-label="${s.title}, ${mmss(s.start)}"
      >
        <div class="rail"><div class="fill"></div></div>
        ${s.dots.map(
          (dot) =>
            html`<i
              class="qdot ${dot.done ? "done" : ""}"
              style="left:${s.duration ? (dot.at / s.duration) * 100 : 50}%"
            ></i>`,
        )}${label == null ? "" : html`<div class="lab"><span>${label}</span></div>`}
      </button>`;
    return groups.map((group) => {
      if (!group.own)
        return group.list.map((s) =>
          part(s, s.kind === "covered" ? "Уже разобрали" : s.rest ? (s.duration ? " " : "Вопрос") : s.title),
        );
      const names = [...new Set(group.list.map((s) => s.title))];
      return html`<div
        class="grp"
        data-key="grp-${group.list[0].key}"
        style="flex-grow:${group.list.reduce((sum, s) => sum + grow(s), 0)}"
      >
        <div class="grow">${group.list.map((s) => part(s))}</div>
        <div class="lab">
          <span>${names.length > 1 ? `По вашим вопросам: ${names.length}` : names[0]}</span>
        </div>
      </div>`;
    });
  }

  const view = () =>
    html`<div class="lesson" data-key="lesson">
      <div class="lhead">
        <a class="back" href="${back.href}">‹ ${back.title}</a>
        <div class="sp"></div>
        ${!viewOnly && notice() ? html`<button class="btn small" data-a="notice">Есть ответ на ваш вопрос</button>` : ""}<span
          class="mut num"
          id="clock"
        ></span>
      </div>
      <div class="stagewrap">${stage()}${chatView()}</div>
      <div class="card foot">
        <button class="play" data-a="play" aria-label="${playing ? "Остановить" : "Смотреть"}">
          ${icon(playing ? "pause" : "play")}
        </button>
        <div class="track">${trackView()}</div>
        ${
          viewOnly
            ? ""
            : html`<button
                class="btn pri askbtn ${mic.owner === "hold" ? "rec" : ""}"
                data-a="ask"
                data-ask
                title="Пробел"
              >
                ${features.voice ? icon("mic") : ""}Спросить
              </button>`
        }
      </div>
    </div>`;

  /* Мелкие изменения между перерисовками: время, заполнение дорожки, рот. */
  function tick() {
    const clock = $("#clock");
    if (!clock) return;
    const t = time();
    const text = `${mmss(t)} / ${mmss(totalOf(entries))}`;
    if (clock.textContent !== text) clock.textContent = text;
    const current = segments.findIndex((s) => s.entries.includes(entry()));
    document.querySelectorAll(".part").forEach((node) => {
      const index = segments.findIndex((s) => s.key === node.dataset.key);
      const s = segments[index];
      if (!s) return;
      const share = s.duration
        ? Math.max(0, Math.min(1, (t - s.start) / s.duration))
        : Number(index < current);
      $(".fill", node).style.width = `${share * 100}%`;
      node.classList.toggle("cur", index === current);
    });
    const { item } = entry();
    if (item.type === "scene") highlight(document, pos.offset / itemDuration(item));
    if (!calm()) moveMouths(document, speech.level());
  }

  /* Отрезки дорожки едут на новые места, а новые вырастают. */
  let rects = new Map();
  function before() {
    rects = new Map(
      [...document.querySelectorAll(".part")].map((n) => [n.dataset.key, n.getBoundingClientRect()]),
    );
  }
  let shownLog = 0;
  function after() {
    tick();
    const spring = { duration: 700, easing: "cubic-bezier(.2,.8,.2,1)" };
    document.querySelectorAll(".part").forEach((node) => {
      const label = $(".lab span", node);
      if (label)
        node.classList.toggle("tight", node.clientWidth < 64 && label.scrollWidth > node.clientWidth);
      if (!rects.size || calm()) return;
      const old = rects.get(node.dataset.key);
      const now = node.getBoundingClientRect();
      if (!old)
        node.animate(
          [
            { transform: "scaleX(0)", opacity: 0 },
            { transform: "none", opacity: 1 },
          ],
          spring,
        );
      else if (Math.abs(old.left - now.left) > 1 || Math.abs(old.width - now.width) > 1)
        node.animate(
          [
            {
              transformOrigin: "0 0",
              transform: `translateX(${old.left - now.left}px) scaleX(${old.width / now.width})`,
            },
            { transformOrigin: "0 0", transform: "none" },
          ],
          spring,
        );
    });
    fit(document);
    const list = $(".log");
    if (list && shownLog !== log.length) list.scrollTop = list.scrollHeight;
    shownLog = list ? log.length : 0;
  }

  const toggleMic = (owner, field) => (mic.owner === owner ? stopMic() : record(owner, field));
  const actions = {
    play() {
      if (mode === "lesson" && playing) return pause();
      if (mode === "end") return restart();
      if (mode === "lesson" && !chat) return playHere();
      return resume();
    },
    ask() {
      if (performance.now() - releasedAt > 500) openChat();
    },
    closechat() {
      cancelMic();
      chat = false;
      if (mode === "lesson" && resumeAfterChat) resume();
      else if (mode === "quiz" && quiz?.phase === "talk") discuss(quiz);
    },
    send(_, form) {
      const input = $("#q", form);
      const text = input.value.trim();
      if (!text) return undefined;
      input.value = "";
      ask(text);
      return undefined;
    },
    again: () => ask(answer.question),
    chatmic: () => toggleMic(mic.owner === "hold" ? "hold" : "chat", "#q"),
    sitmic: () => toggleMic("sit", "#sit"),
    resume,
    next: () => next(),
    skip,
    round: () => nextRound(quiz),
    pick: ({ i }) => pick(Number(i)),
    solve(_, form) {
      const text = $("#sit", form).value.trim();
      return text ? solve(text) : focusField("#sit");
    },
    tellnow: tellNow,
    addins() {
      const ids = answer.added.filter((id) => plan.items.some((item) => item.id === id));
      if (!ids.length) return resume();
      detour(ids);
      toast("В урок добавлена новая сцена");
      return undefined;
    },
    notice: watchNotice,
    seek(_, node, event) {
      const s = segments.find((part) => part.key === node.dataset.key);
      const box = node.getBoundingClientRect();
      // с клавиатуры координат нет: переходим к началу отрезка
      const share = event.detail ? Math.min(0.98, Math.max(0, (event.clientX - box.left) / box.width)) : 0;
      chat = false;
      cancelMic();
      if (s.duration) seek(s.start + share * s.duration);
      else jump(entries.indexOf(s.entries[0]), 0);
    },
    restart,
  };
  async function restart() {
    if (viewOnly) {
      mode = "lesson";
      pos = { index: 0, offset: 0 };
      playHere();
      return;
    }
    await newSession(session.course_id);
    window.dispatchEvent(new Event("hashchange")); // открыть урок заново с новой сессией
  }

  const onPointerUp = () => release();
  const onHide = () => save();
  const onBlur = () => {
    if (!pressed) return;
    pressed = false;
    clearTimeout(pressTimer);
    cancelMic();
    chat = true;
    refresh();
  };
  window.addEventListener("pointerup", onPointerUp);
  window.addEventListener("pointercancel", onPointerUp);
  window.addEventListener("pagehide", onHide);
  window.addEventListener("blur", onBlur);

  if (speech.unlocked() || entry().item.type === "quiz") playHere();

  return {
    title: session.title,
    view,
    actions,
    tick,
    before,
    after,
    pointerdown(event) {
      if (!viewOnly && event.button === 0 && event.target.closest("[data-ask]")) press();
    },
    keydown(event) {
      const field = /^(INPUT|TEXTAREA)$/.test(event.target.tagName);
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.target.id === "q") {
        event.preventDefault();
        event.target.form.requestSubmit();
        return;
      }
      if (event.code === "Space" && !viewOnly) {
        if (
          pressed ||
          (!field && (event.target.tagName !== "BUTTON" || event.target.hasAttribute("data-ask")))
        ) {
          event.preventDefault(); // и автоповтор, чтобы пробелы не попали в поле
          if (!event.repeat) press();
        }
      } else if (event.code === "Escape" && chat) {
        actions.closechat();
        refresh();
      } else if (!field && (event.code === "ArrowLeft" || event.code === "ArrowRight") && mode === "lesson") {
        seek(Math.max(0, Math.min(totalOf(entries) - 0.1, time() + (event.code === "ArrowRight" ? 5 : -5))));
        refresh();
      }
    },
    keyup(event) {
      if (event.code !== "Space" || !pressed) return;
      event.preventDefault();
      release();
    },
    close() {
      save();
      closed = true;
      clearInterval(poll);
      clearTimeout(pressTimer);
      cancelMic();
      speech.stop();
      window.removeEventListener("pointerup", onPointerUp);
      window.removeEventListener("pointercancel", onPointerUp);
      window.removeEventListener("pagehide", onHide);
      window.removeEventListener("blur", onBlur);
    },
  };
}
