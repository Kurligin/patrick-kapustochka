import { html, paint } from "./dom.js";

const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const PASSWORD = "author-password";

/* Пароль автора спрашиваем, только когда сервер его потребовал. */
function askPassword(again) {
  return new Promise((done) => {
    const dialog = document.createElement("dialog");
    dialog.className = "card pass";
    paint(
      dialog,
      html`<form>
        <h2>Пароль автора</h2>
        <p class="mut">
          ${again ? "Пароль не подошёл, попробуйте ещё раз" : "Менять курс может только автор"}
        </p>
        <input type="password" required autocomplete="current-password" aria-label="Пароль автора" />
        <div class="acts">
          <button class="btn pri">Продолжить</button><button type="button" class="btn">Отмена</button>
        </div>
      </form>`,
    );
    const finish = (value) => {
      dialog.remove();
      done(value);
    };
    const form = dialog.querySelector("form");
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      event.stopPropagation(); // общий обработчик форм в app.js здесь не нужен
      finish(form.querySelector("input").value);
    });
    dialog.querySelector("button[type=button]").onclick = () => finish(null);
    dialog.addEventListener("cancel", () => finish(null));
    document.body.append(dialog);
    dialog.showModal();
  });
}

async function request(path, { method = "GET", json, body, keepalive } = {}) {
  // чтение повторяем: сервер на этом же компьютере может коротко перезапускаться
  for (let left = method === "GET" ? 2 : 0; ; left--) {
    let response = null;
    try {
      response = await fetch(path, {
        method,
        keepalive,
        headers: {
          ...(json ? { "Content-Type": "application/json" } : {}),
          ...(sessionStorage.getItem(PASSWORD)
            ? { "X-Author-Password": sessionStorage.getItem(PASSWORD) }
            : {}),
        },
        body: json ? JSON.stringify(json) : body,
      });
    } catch {
      /* ниже */
    }
    if (response?.ok) return response;
    if (response?.status === 401) {
      const password = await askPassword(Boolean(sessionStorage.getItem(PASSWORD)));
      if (password) {
        sessionStorage.setItem(PASSWORD, password);
        continue;
      }
    }
    if (!response && left > 0) {
      await wait(700);
      continue;
    }
    const detail = response && (await response.json().catch(() => null))?.detail;
    const error = new Error(
      typeof detail === "string" ? detail : response ? "Сервер вернул ошибку" : "Сервер не отвечает",
    );
    error.status = response?.status ?? 0;
    throw error;
  }
}

/* Что открыто на этом сервере: загрузка документов и голосовой ввод. */
export const features = await fetch("/api/features")
  .then((response) => response.json())
  .catch(() => ({ uploads: true, voice: true }));

export const api = async (path, options) => (await request(`/api/${path}`, options)).json();
export const bytes = async (path) => (await request(path)).arrayBuffer();

/* Какую сессию этот браузер проходит в курсе. */
export const saved = {
  get: (key) => JSON.parse(localStorage.getItem(key) ?? "null"),
  set: (key, value) => localStorage.setItem(key, JSON.stringify(value)),
  drop: (key) => localStorage.removeItem(key),
};
export const sessionKey = (courseId) => `session:${courseId}`;

export async function loadSession(courseId) {
  const id = saved.get(sessionKey(courseId));
  if (!id) return null;
  try {
    return await api(`sessions/${id}`);
  } catch (error) {
    if (error.status !== 404) throw error;
    saved.drop(sessionKey(courseId));
    return null;
  }
}

export async function newSession(courseId) {
  const session = await api(`courses/${courseId}/sessions`, { method: "POST" });
  saved.set(sessionKey(courseId), session.id);
  return session;
}
