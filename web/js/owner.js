/* Кабинет владельца: курсы, загрузка, план, озвучка, вопросы без ответа. */
import { api, features, saved, sessionKey } from "./api.js";
import { $, html, icon, mmss, plural, toast } from "./dom.js";
import { cancelMic, mic, startMic, stopMic } from "./mic.js";
import { fit, focusField, preview } from "./stage.js";
import { itemDuration, topicOn, topicTitle } from "./timeline.js";

const back = (href = "#/owner", title = "Курсы") => html`<a class="back" href="${href}">‹ ${title}</a>`;
const openConflicts = (course) =>
  (course.issues ?? []).filter((issue) => issue.id && issue.kind === "conflict" && issue.answer == null);
const minutes = (course) =>
  course.plan.items.reduce(
    (sum, item) => sum + (topicOn(course.plan, item.topic_id) ? itemDuration(item) : 0),
    0,
  );
const documentLink = (id) =>
  html`<a class="btn" href="/api/courses/${id}/document.md" download>${icon("doc")}Скачать документ</a>`;

/* Обновлять курс раз в секунду, пока он меняется сам. */
function follow(id, active, onCourse) {
  let course;
  const timer = setInterval(async () => {
    if (!active()) return;
    course = await api(`courses/${id}`).catch(() => null);
    if (course) onCourse(course);
  }, 1000);
  return () => clearInterval(timer);
}

/* --- список курсов --- */

export async function openOwner() {
  const list = await api("courses");
  const cards = await Promise.all(
    list.map(async ({ id, status }) => {
      const [course, questions] = await Promise.all([
        api(`courses/${id}`),
        status === "processing" || status === "failed" ? [] : api(`courses/${id}/questions`),
      ]);
      return { ...course, open: questions.filter((q) => q.status === "open") };
    }),
  );
  const questions = cards
    .flatMap((course) => course.open.map((q) => ({ ...q, course })))
    .sort((a, b) => b.count - a.count);

  const state = (course) => {
    const left = openConflicts(course).length;
    const pill = (kind, text) => html`<span class="pill ${kind}">${text}</span>`;
    if (course.status === "processing") return pill("w", "Разбираем материалы");
    if (course.status === "failed") return pill("w", "Не удалось разобрать");
    if (course.status === "voicing") return pill("w", "Собираем урок");
    if (left) return pill("w", `Уточнить: ${left}`);
    if (course.open.length) return pill("w", `Ждут ответа: ${course.open.length}`);
    return course.status === "draft" ? pill("g", "Можно собирать урок") : pill("g", "Все вопросы закрыты");
  };
  const about = (course) =>
    course.status === "published"
      ? "Открыт сотрудникам"
      : course.status === "failed" || course.status === "processing"
        ? "Новый курс"
        : "Черновик";

  return {
    title: "Курсы",
    view: () =>
      html`<div class="page" data-key="owner">
        <div style="display:flex;align-items:center">
          <h1>Курсы</h1>
          <div class="sp"></div>
          ${features.uploads ? html`<a class="btn pri" href="#/owner/new">Новый курс</a>` : ""}
        </div>
        <div class="own">
          <div class="col">
            ${
              cards.length
                ? cards.map(
                    (course) =>
                      html`<a
                        class="card course"
                        href="#/owner/course/${course.id}${course.status === "voicing" ? "/build" : ""}"
                        ><b>${course.title}</b><span class="mut">${about(course)}</span
                        ><br />${state(course)}</a
                      >`,
                  )
                : html`<p class="mut">Загрузите материалы, чтобы собрать первый урок</p>`
            }
          </div>
          <div>
            <h2 style="margin:0 0 12px">Вопросы без ответа</h2>
            <div class="card" style="overflow:hidden">
              ${
                questions.length
                  ? questions.map(
                      (q) =>
                        html`<a class="qrow" href="#/owner/question/${q.course.id}/${q.id}"
                          ><span class="n num" title="Сколько раз спросили">${q.count}</span>
                          <div>
                            <b>${q.text}</b><br /><span class="mut"
                              >${q.topic_title}${cards.length > 1 ? ` · ${q.course.title}` : ""}</span
                            >
                          </div>
                          <span class="btn">Ответить</span></a
                        >`,
                    )
                  : html`<div style="padding:28px" class="mut">Новых вопросов нет</div>`
              }
            </div>
          </div>
        </div>
      </div>`,
  };
}

/* --- загрузка --- */

const uploaded = new Map(); // имена файлов, пока курс разбирается

export async function openUpload(render) {
  if (!features.uploads) throw new Error("Новые документы здесь не загружаются");
  let sending = null;
  let over = false;
  async function upload(files) {
    if (sending || !files.length) return;
    sending = [...files].map((file) => file.name);
    render();
    const body = new FormData();
    for (const file of files) body.append(files.length === 1 ? "file" : "files", file);
    try {
      const { id } = await api("courses", { method: "POST", body });
      uploaded.set(id, sending);
      if (!screen.closed) location.hash = `#/owner/course/${id}`;
    } catch (error) {
      sending = null;
      toast(error.message);
      if (!screen.closed) render();
    }
  }
  const screen = {
    title: "Новый курс",
    view: () =>
      html`<div class="page" data-key="upload">
        ${back()}
        <h1 style="margin-top:12px">Новый курс</h1>
        <button class="drop ${over ? "over" : ""}" data-a="choose" ${sending ? "disabled" : ""}>
          ${icon("up")}<b>${sending ? "Загружаем…" : "Перетащите сюда материалы"}</b
          ><span class="mut"
            >${
              sending ? sending.join(", ") : "Word, PDF, презентации, текст или архив. Можно всё сразу"
            }</span
          >${sending ? "" : html`<span class="btn pri" style="margin-top:8px">Выбрать файлы</span>`}
        </button>
        <input type="file" id="files" multiple accept=".pdf,.docx,.pptx,.md,.txt,.zip" hidden />
      </div>`,
    actions: {
      choose() {
        const input = $("#files");
        input.onchange = () => upload([...input.files]);
        input.click();
      },
    },
    dragover() {
      if (!over) {
        over = true;
        render();
      }
    },
    dragleave(event) {
      if (event.relatedTarget) return;
      over = false;
      render();
    },
    drop(event) {
      over = false;
      render();
      upload([...event.dataTransfer.files]);
    },
    close() {
      screen.closed = true;
    },
  };
  return screen;
}

/* --- план курса --- */

export async function openPlan(id, render) {
  let [course, presets] = await Promise.all([api(`courses/${id}`), api("presets")]);
  let selected = null;
  let saving = null; // какое замечание сейчас применяется
  let closed = false;

  const show = (next) => {
    course = next;
    if (!closed) render();
  };
  const stopFollowing = follow(id, () => course.status === "processing", show);

  const issuesOf = (topicId) =>
    (course.issues ?? []).filter((issue) => issue.topic_id === topicId && issue.id);
  const current = () => {
    const { topics } = course.plan;
    const wanted = topics.find((topic) => topic.id === selected);
    return (
      wanted ?? topics.find((t) => issuesOf(t.id).some((i) => openConflicts(course).includes(i))) ?? topics[0]
    );
  };

  function reading() {
    const [, done, all] = course.stage.match(/(\d+) из (\d+)/) ?? [];
    const share = all ? 0.3 + (0.7 * (done - 1)) / all : 0.15;
    const files = uploaded.get(id) ?? [course.title];
    return html`<div class="page" data-key="reading">
      ${back()}
      <h1 style="margin-top:12px">Читаем материалы</h1>
      <div class="files" style="margin-top:26px">
        ${files.map((name) => html`<span class="file">${icon("doc")}${name}</span>`)}
      </div>
      <div class="prog" style="max-width:640px">
        <i style="width:${share * 100}%;transition:width .5s"></i>
      </div>
      <p class="mut" role="status">${course.stage}</p>
    </div>`;
  }
  const broken = () =>
    html`<div class="page" data-key="broken">
      ${back()}
      <h1 style="margin-top:12px">Не удалось разобрать материалы</h1>
      <p style="margin:14px 0 24px;font-size:18px">${course.error}</p>
      ${features.uploads ? html`<a class="btn pri" href="#/owner/new">Загрузить другие файлы</a>` : ""}
    </div>`;

  function issueView(issue) {
    const off = saving ? "disabled" : "";
    if (issue.options?.length)
      return html`<div class="fix" data-key="${issue.id}">
        <span>${issue.title}. Как верно?</span>
        <div class="vs">
          ${issue.options.map(
            (option, i) =>
              html`<button
                data-a="option"
                data-id="${issue.id}"
                data-i="${i}"
                aria-pressed="${String(issue.answer === option.text)}"
                ${off}
              >
                ${option.text}<small>${option.section_title}</small>
              </button>`,
          )}
        </div>
        ${saving === issue.id ? html`<span class="mut" role="status">Обновляем тему…</span>` : ""}
      </div>`;
    return html`<div class="fix" data-key="${issue.id}">
      <span>${issue.text}</span>
      <form data-a="fill" data-id="${issue.id}">
        <input
          name="answer"
          maxlength="500"
          value="${issue.answer ?? ""}"
          aria-label="${issue.text}"
          placeholder="Ваш ответ"
          ${off}
        /><button class="btn pri" ${off}>
          ${saving === issue.id ? "Обновляем тему…" : issue.answer ? "Исправить" : "Сохранить"}
        </button>
      </form>
    </div>`;
  }
  function badge(issues, duration) {
    const open = issues.filter((issue) => issue.answer == null);
    if (issues.some((issue) => issue.id === saving))
      return html`<span class="pill w" style="margin:0">Обновляем</span>`;
    if (open.some((issue) => issue.kind === "conflict"))
      return html`<span class="pill w" style="margin:0">Уточнить</span>`;
    if (open.length) return html`<span class="pill b" style="margin:0">Дополнить</span>`;
    return duration;
  }
  function planView() {
    const topic = current();
    const { topics, items } = course.plan;
    const scene = items.find((item) => item.topic_id === topic.id && item.type === "scene");
    const left = openConflicts(course).length;
    // замечания к разделам, которых нет среди тем урока, тоже надо показать
    const other = (course.issues ?? []).filter(
      (issue) => issue.id && !topics.some((t) => t.id === issue.topic_id),
    );
    const blocking = other.some((issue) => issue.kind === "conflict" && issue.answer == null);
    const whole = other.length
      ? html`<div class="row" data-key="other">
          <div class="rowh">
            <div class="rowb">
              <span><b>Весь документ</b></span
              ><span class="tm num mut">${badge(other, "")}</span>
            </div>
          </div>
          ${other.map(issueView)}
        </div>`
      : "";
    const files = [...new Set(topics.flatMap((t) => t.files ?? []))];
    const published = course.status === "published";
    const voiced = items.some((item) => (item.lines ?? item.intro).some((line) => line.audio_url));
    const same = (p) =>
      p.hosts.every((host) => course.hosts.some((h) => h.id === host.id && h.look === host.look));
    return html`<div class="page wide" data-key="plan">
      ${back()}
      <div class="planhead">
        <h1>${course.title}</h1>
        <div class="sp"></div>
        <span class="mut num"
          >${plural(Math.max(1, Math.round(minutes(course) / 60)), "минута", "минуты", "минут")}</span
        >${
          published
            ? html`${documentLink(id)}<a class="btn pri askbtn" href="#/learn/${id}">Открыть урок</a>`
            : html`<button class="btn pri askbtn" data-a="build" ${left || saving ? "disabled" : ""}>
                ${left ? `Осталось уточнить: ${left}` : voiced ? "Опубликовать изменения" : "Создать урок"}
              </button>`
        }
      </div>
      ${course.error ? html`<div class="note" style="margin-top:14px">${course.error}</div>` : ""}
      ${files.length ? html`<div class="files">${files.map((name) => html`<span class="file">${icon("doc")}${name}</span>`)}</div>` : ""}
      <div class="mk">
        <div class="card" style="overflow:hidden">
          ${blocking ? whole : ""}${topics.map((t) => {
            const issues = issuesOf(t.id);
            const on = t.enabled !== false;
            const duration = items.reduce(
              (sum, item) => sum + (item.topic_id === t.id ? itemDuration(item) : 0),
              0,
            );
            return html`<div class="row ${t === topic ? "sel" : ""} ${on ? "" : "off"}" data-key="${t.id}">
              <div class="rowh">
                <button class="rowb" data-a="select" data-id="${t.id}" aria-expanded="${String(t === topic)}">
                  <span
                    ><b>${t.title}</b
                    >${t.files?.length ? html`<br /><small>${t.files.join(", ")}</small>` : ""}</span
                  ><span class="tm num mut"
                    >${badge(
                      issues.filter((issue) => on || issue.kind === "conflict"), // противоречие мешает публикации и в выключенной теме
                      mmss(duration),
                    )}</span
                  >
                </button>
                <button
                  class="tog"
                  role="switch"
                  aria-checked="${String(on)}"
                  aria-label="Тема «${t.title}» в уроке"
                  data-a="toggle"
                  data-id="${t.id}"
                  ${saving ? "disabled" : ""}
                ></button>
              </div>
              ${t === topic ? issues.filter((issue) => on || issue.kind === "conflict").map(issueView) : ""}
            </div>`;
          })}${blocking ? "" : whole}
        </div>
        <div>
          ${scene ? preview(scene, course.hosts) : ""}
          <div class="card sets">
            <div class="set">
              <span>Кто смотрит</span>
              <div class="seg">
                ${presets.pairs.map(
                  (p) =>
                    html`<button
                      data-a="pair"
                      data-id="${p.id}"
                      aria-pressed="${String(same(p))}"
                      ${saving ? "disabled" : ""}
                    >
                      ${p.title}
                    </button>`,
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>`;
  }

  async function answer(issueId, text) {
    if (saving) return;
    saving = issueId;
    render();
    try {
      course = await api(`courses/${id}/issues/${issueId}`, { method: "PUT", json: { answer: text } });
      if (!closed) toast("Тема обновлена, ответ записан в документ");
    } finally {
      saving = null;
    }
  }

  return {
    title: course.title,
    get published() {
      return course.status === "published";
    },
    view: () =>
      course.status === "processing"
        ? reading()
        : course.status === "failed" || !course.plan
          ? broken()
          : planView(),
    after: () => fit(document),
    actions: {
      select: ({ id: topicId }) => {
        selected = topicId;
      },
      async toggle({ id: topicId }) {
        selected = topicId;
        const enabled = !topicOn(course.plan, topicId);
        course = await api(`courses/${id}/topics/${topicId}`, { method: "PUT", json: { enabled } });
      },
      option({ id: issueId, i }) {
        const issue = course.issues.find((item) => item.id === issueId);
        selected = issue.topic_id ?? selected;
        return issue.answer === issue.options[i].text ? undefined : answer(issueId, issue.options[i].text);
      },
      fill({ id: issueId }, form) {
        const text = form.elements.answer.value.trim();
        selected = course.issues.find((item) => item.id === issueId).topic_id ?? selected;
        return text ? answer(issueId, text) : form.elements.answer.focus();
      },
      async pair({ id: pairId }) {
        const { hosts } = presets.pairs.find((p) => p.id === pairId);
        course = await api(`courses/${id}/hosts`, { method: "PUT", json: { hosts } });
      },
      async build() {
        await api(`courses/${id}/publish`, { method: "POST" });
        // у прежней сессии в этом браузере старый план: новый урок начнётся с начала
        saved.drop(sessionKey(id));
        location.hash = `#/owner/course/${id}/build`;
      },
    },
    close() {
      closed = true;
      stopFollowing();
    },
  };
}

/* --- озвучка --- */

export async function openBuild(id, render) {
  let course = await api(`courses/${id}`);
  let closed = false;
  const stopFollowing = follow(
    id,
    () => course.status === "voicing",
    (next) => {
      course = next;
      if (closed) return;
      if (course.status === "draft") location.hash = `#/owner/course/${id}`;
      else render();
    },
  );
  return {
    title: course.title,
    get published() {
      return course.status === "published";
    },
    view() {
      const done = course.status === "published";
      const topics = course.plan.topics.filter((topic) => topicOn(course.plan, topic.id));
      const ready = new Set(done ? topics.map((t) => t.id) : course.ready_topics);
      const next = topics.find((topic) => !ready.has(topic.id));
      return html`<div class="page" data-key="build">
        ${back(`#/owner/course/${id}`, "План курса")}
        <h1 style="margin-top:12px" role="status">${done ? "Урок открыт сотрудникам" : "Собираем урок"}</h1>
        <div class="gen">
          ${topics.map((topic) =>
            ready.has(topic.id)
              ? html`<a class="card" data-key="r-${topic.id}" href="#/owner/course/${id}/watch/${topic.id}"
                  ><b>${topic.title}</b><span class="watch">${icon("play")}Смотреть</span></a
                >`
              : html`<div class="card w" data-key="w-${topic.id}">
                  <b>${topic.title}</b
                  ><span class="mut">${topic === next ? "Записываем голоса…" : "В очереди"}</span>
                </div>`,
          )}
        </div>
        ${done ? html`<div class="acts" style="margin-top:24px"><a class="btn pri askbtn" href="#/learn/${id}">Открыть урок</a>${documentLink(id)}</div>` : ""}
      </div>`;
    },
    close() {
      closed = true;
      stopFollowing();
    },
  };
}

/* --- ответ на вопрос --- */

export async function openQuestion(courseId, questionId, render) {
  const [questions, course] = await Promise.all([
    api(`courses/${courseId}/questions`),
    api(`courses/${courseId}`),
  ]);
  const question = questions.find((q) => q.id === questionId);
  if (!question) throw new Error("Такого вопроса нет");
  let step = question.status === "answered" ? "done" : "notes";
  let draft = null;
  let round = 0;
  let busy = null;
  const others = question.variants.filter((text) => text !== question.text);
  const topic = question.topic_title || topicTitle(course.plan, question.topic_id);

  async function prepare(notes) {
    busy = "draft";
    render();
    try {
      draft = await api(`questions/${questionId}/draft`, { method: "POST", json: { notes } });
      draft.title = $("#title")?.value.trim() || question.text.slice(0, 120);
      round++;
      step = "draft";
    } finally {
      busy = null;
    }
  }
  function micButton(owner, field) {
    if (!features.voice) return "";
    const on = mic.owner === owner;
    return html`<button
      type="button"
      class="btn ${on ? "rec" : ""}"
      data-a="mic"
      data-owner="${owner}"
      data-field="${field}"
      ${busy ? "disabled" : ""}
    >
      ${icon("mic")}${on ? ({ rec: "Готово", stt: "Распознаём…" }[mic.state] ?? "Секунду…") : "Надиктовать"}
    </button>`;
  }
  const done = () =>
    html`<div class="page" data-key="done">
      ${back()}
      <div class="card" style="padding:40px;margin-top:20px">
        <h1>Ответ добавлен в курс</h1>
        <p style="margin:12px 0 24px;font-size:18px">
          Он появился в теме «${topic}» и в документе. Все, кто спрашивал, увидят уведомление в уроке.
        </p>
        <div class="acts">
          <a class="btn pri" href="#/learn/${courseId}/play">Открыть урок</a>${documentLink(courseId)}
        </div>
      </div>
    </div>`;
  const form = () =>
    html`<div class="page" data-key="question">
      ${back()}
      <h1 style="margin-top:12px">${question.text}</h1>
      <p class="mut" style="margin-top:8px">
        ${`Спросили ${plural(question.count, "раз", "раза", "раз")} в теме «${topic}»`}${others.length ? `. Ещё формулировки: ${others.join(" · ")}` : ""}
      </p>
      <div class="edit">
        <form class="card" data-a="draft">
          <h2>Своими словами</h2>
          <textarea
            id="notes"
            maxlength="3000"
            aria-label="Своими словами"
            placeholder="Напишите как есть, оформим сами"
          ></textarea>
          <div class="acts">
            <button class="btn ${draft ? "" : "pri"}" ${busy ? "disabled" : ""}>
              ${busy === "draft" ? "Оформляем…" : draft ? "Оформить заново" : "Оформить ответ"}</button
            >${micButton("notes", "#notes")}
          </div>
        </form>
        <div class="card" data-key="result">
          <h2>Текст для курса</h2>
          ${
            draft
              ? html`<input
                    id="title"
                    data-key="title-${round}"
                    class="field"
                    maxlength="120"
                    aria-label="Заголовок"
                    value="${draft.title}"
                  />
                  <textarea
                    id="txt"
                    data-key="txt-${round}"
                    maxlength="3000"
                    aria-label="Текст для курса"
                    ${busy ? "disabled" : ""}
                  >
${draft.text}</textarea
                  >${
                    draft.follow_up
                      ? html`<form class="note" data-key="more-${round}" data-a="more">
                          <label for="more">${draft.follow_up}</label>
                          <div class="fixrow">
                            <input id="more" class="field" maxlength="500" placeholder="Ваш ответ" /><button
                              class="btn"
                              ${busy ? "disabled" : ""}
                            >
                              Дополнить
                            </button>
                          </div>
                        </form>`
                      : ""
                  }<button class="btn pri" data-a="approve" ${busy ? "disabled" : ""}>
                    ${busy === "approve" ? "Добавляем в курс…" : "Добавить в курс"}
                  </button>`
              : html`<p class="mut">Здесь появится оформленный ответ</p>`
          }
        </div>
      </div>
    </div>`;

  return {
    title: question.text,
    published: true,
    view: () => (step === "done" ? done() : form()),
    actions: {
      draft(_, node) {
        const notes = $("#notes", node).value.trim();
        return notes ? prepare(notes) : focusField("#notes");
      },
      more(_, node) {
        const text = $("#more", node).value.trim();
        if (!text) return focusField("#more");
        // сервер прежних слов не помнит: уточнение дописываем к заметкам, владелец видит их целиком
        const notes = $("#notes");
        const full = `${notes.value.trim()}\nУточнение: ${draft.follow_up}\nОтвет: ${text}`;
        return prepare(full).then(() => {
          notes.value = full;
        });
      },
      async approve() {
        const title = $("#title").value.trim();
        const text = $("#txt").value.trim();
        if (!title || !text) return focusField(title ? "#txt" : "#title");
        busy = "approve";
        render();
        try {
          await api(`questions/${questionId}/approve`, { method: "POST", json: { title, text } });
          step = "done";
        } finally {
          busy = null;
        }
        return undefined;
      },
      mic({ owner, field }) {
        if (mic.owner === owner) return stopMic();
        return startMic(owner, {
          onChange: render,
          onText(text) {
            render();
            const input = $(field);
            if (!input) return;
            input.value = `${input.value} ${text}`.trim();
            focusField(field);
          },
          onError(message) {
            toast(message);
            render();
          },
        });
      },
    },
    close: cancelMic,
  };
}
