/* Адреса экранов, перерисовка и общая обработка нажатий. */
import { $, hideToast, html, paint, toast } from "./dom.js";
import { openCourse, openHome } from "./learner.js";
import { openLesson, openTopic } from "./lesson.js";
import { openBuild, openOwner, openPlan, openQuestion, openUpload } from "./owner.js";
import { unlock } from "./speech.js";

const ROUTES = [
  [/^\/?$/, () => openHome()],
  [/^\/learn\/([\w-]+)$/, (id) => openCourse(id)],
  [/^\/learn\/([\w-]+)\/play$/, (id) => openLesson(id, render)],
  [/^\/owner$/, () => openOwner()],
  [/^\/owner\/new$/, () => openUpload(render)],
  [/^\/owner\/course\/([\w-]+)$/, (id) => openPlan(id, render)],
  [/^\/owner\/course\/([\w-]+)\/build$/, (id) => openBuild(id, render)],
  [/^\/owner\/course\/([\w-]+)\/watch\/([\w-]+)$/, (id, topic) => openTopic(id, topic, render)],
  [/^\/owner\/question\/([\w-]+)\/([\w-]+)$/, (id, question) => openQuestion(id, question, render)],
];
const root = $("#app");
const path = () => location.hash.slice(1);
let screen = null;
let visit = 0;

function render() {
  if (!screen) return;
  screen.before?.();
  paint(root, screen.view());
  screen.after?.();
}

const problem = (error) => ({
  title: "Ошибка",
  view: () =>
    html`<div class="page" data-key="problem">
      <h1>${error.message}</h1>
      <div class="acts" style="margin-top:24px">
        <button class="btn pri" data-a="retry">Повторить</button
        ><a class="btn" href="${path().startsWith("/owner") ? "#/owner" : "#/"}"
          >${path().startsWith("/owner") ? "К курсам владельца" : "К курсам"}</a
        >
      </div>
    </div>`,
  actions: { retry: go },
});

async function go() {
  const my = ++visit;
  screen?.close?.();
  screen = null;
  hideToast();
  const owner = path().startsWith("/owner");
  document.querySelectorAll("#role button").forEach((node) => {
    node.setAttribute("aria-pressed", String((node.dataset.role === "owner") === owner));
  });
  const found = ROUTES.map(([pattern, open]) => [path().match(pattern), open]).find(([match]) => match);
  let next;
  try {
    if (!found) throw new Error("Такой страницы нет");
    next = await found[1](...found[0].slice(1));
  } catch (error) {
    next = problem(error);
  }
  if (my !== visit) {
    next.close?.(); // пока открывали, человек ушёл на другой экран
    return;
  }
  screen = next;
  document.title = `${screen.title} · Патрик Капусточка`;
  root.replaceChildren();
  render();
  root.scrollTop = 0;
}

/* Действие экрана: ошибку показываем, повторное нажатие во время работы пропускаем. */
async function act(node, event) {
  const on = screen;
  const name = node.dataset.a;
  const action = on?.actions?.[name];
  if (!action) return;
  const running = (on.running ??= new Set());
  if (running.has(name)) return;
  running.add(name);
  try {
    const result = action(node.dataset, node, event);
    if (on === screen) render();
    await result;
  } catch (error) {
    toast(error.message);
  } finally {
    running.delete(name);
  }
  if (on === screen && screen) render();
}

document.addEventListener("click", (event) => {
  unlock();
  const button = event.target.closest("button, a");
  // после мыши фокус не держим: иначе пробел нажал бы ту же кнопку вместо «Спросить»
  if (event.detail > 0) button?.blur();
  const role = event.target.closest("[data-role]");
  if (role) {
    const id = path().match(/^\/(?:learn|owner\/course|owner\/question)\/([\w-]+)/)?.[1];
    location.hash =
      role.dataset.role === "owner" ? "#/owner" : id && screen?.published ? `#/learn/${id}` : "#/";
    return;
  }
  const node = event.target.closest("[data-a]");
  if (node && node.tagName !== "FORM") act(node, event);
});
document.addEventListener("submit", (event) => {
  event.preventDefault();
  act(event.target, event);
});
for (const type of ["pointerdown", "keydown", "keyup"])
  document.addEventListener(type, (event) => screen?.[type]?.(event));
for (const type of ["dragover", "dragleave", "drop"])
  document.addEventListener(type, (event) => {
    event.preventDefault(); // иначе браузер откроет брошенный файл вместо страницы
    screen?.[type]?.(event);
  });
window.addEventListener("hashchange", go);
(function frame() {
  screen?.tick?.();
  requestAnimationFrame(frame);
})();
go();
