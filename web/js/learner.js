/* Экраны ученика до урока: список курсов и страница курса. */
import { api, features, loadSession, newSession, saved } from "./api.js";
import { html, mmss, plural } from "./dom.js";
import { duo } from "./hosts.js";
import { buildEntries, indexOfItem, topicOn, topicTitle, totalOf } from "./timeline.js";

export async function openHome() {
  const courses = (await api("courses")).filter((course) => course.status === "published");
  if (courses.length === 1) return openCourse(courses[0].id, true);
  return {
    title: "Курсы",
    view: () =>
      html`<div class="page" data-key="home">
        <h1>Курсы</h1>
        ${
          courses.length
            ? html`<div class="topics">
                ${courses.map(
                  (course) =>
                    html`<a class="card topic" href="#/learn/${course.id}"
                      ><span class="dot">▸</span><span>${course.title}</span></a
                    >`,
                )}
              </div>`
            : html`<p class="mut" style="margin:16px 0 24px">Готовых уроков пока нет</p>
                ${features.uploads ? html`<a class="btn pri" href="#/owner/new">Создать курс</a>` : ""}`
        }
      </div>`,
  };
}

export async function openCourse(courseId, only = false) {
  const [course, session] = await Promise.all([api(`courses/${courseId}`), loadSession(courseId)]);
  if (!only) only = (await api("courses")).filter((c) => c.status === "published").length === 1;
  const plan = session?.plan ?? course.plan;
  if (!plan || (!session && course.status !== "published")) throw new Error("Урок ещё не опубликован");
  const entries = buildEntries(plan, session ? (saved.get(`cuts:${session.id}`) ?? {}) : {});
  const total = totalOf(entries);
  const { item_id: itemId, offset } = session?.cursor ?? { item_id: entries[0].item.id, offset: 0 };
  const index = Math.max(0, indexOfItem(entries, itemId, offset));
  const now = entries[index];
  const time = Math.min(total, now.start + Math.max(0, offset - now.from));
  const finished = index === entries.length - 1 && offset >= now.to;
  const started = time > 0 || index > 0;
  const { hosts } = session ?? course;
  const lessons = (id) => entries.filter((e) => e.item.topic_id === id && e.item.kind === "lesson");
  const topics = plan.topics.filter((topic) => topicOn(plan, topic.id) && lessons(topic.id).length);
  const play = `#/learn/${courseId}/play`;

  const dot = (topic, i) => {
    const parts = lessons(topic.id);
    if (finished || parts.at(-1).start + parts.at(-1).to - parts.at(-1).from <= time)
      return html`<span class="dot ok" aria-label="Пройдена">✓</span>`;
    const current = started && topic.id === now.item.topic_id;
    return html`<span class="dot num ${current ? "now" : ""}">${i + 1}</span>`;
  };

  return {
    title: course.title,
    courseId,
    view: () =>
      html`<div class="page" data-key="course">
        ${only ? "" : html`<a class="back" href="#/">‹ Курсы</a>`}
        <div class="hero">
          <div class="card">
            <div class="mut">${plural(topics.length, "тема", "темы", "тем")}</div>
            <h1 style="margin-top:8px">${course.title}</h1>
            <div class="sp"></div>
            <div class="prog"><i style="width:${(time / total) * 100}%"></i></div>
            <div class="mut num">Пройдено ${mmss(time)} из ${mmss(total)}</div>
            <div class="acts" style="margin-top:22px">
              ${
                finished
                  ? html`<button class="btn pri askbtn" data-a="restart">Пройти заново</button>`
                  : html`<a class="btn pri askbtn" href="${play}"
                        >${started ? `Продолжить: ${topicTitle(plan, now.item.topic_id)}` : "Начать урок"}</a
                      >${
                        started
                          ? html`<button class="btn askbtn" data-a="restart">Начать сначала</button>`
                          : ""
                      }`
              }
            </div>
          </div>
          <div class="card" style="padding:24px 16px 18px">
            ${duo(hosts)}
            <div class="names">
              ${hosts.map(
                (host) => html`<div><b>${host.name}</b><span class="mut">${host.role}</span></div>`,
              )}
            </div>
          </div>
        </div>
        <div class="topics">
          ${topics.map(
            (topic, i) =>
              html`<button class="card topic" data-a="topic" data-id="${topic.id}">
                ${dot(topic, i)}<span>${topic.title}</span
                ><span class="mut num"
                  >${mmss(lessons(topic.id).reduce((sum, e) => sum + e.to - e.from, 0))}</span
                >
              </button>`,
          )}
        </div>
      </div>`,
    actions: {
      async restart() {
        await newSession(courseId);
        location.hash = play;
      },
      async topic({ id }) {
        const { id: sessionId } = session ?? (await newSession(courseId));
        const cursor = { item_id: lessons(id)[0].item.id, offset: 0 };
        await api(`sessions/${sessionId}/cursor`, { method: "PUT", json: cursor });
        location.hash = play;
      },
    },
  };
}
