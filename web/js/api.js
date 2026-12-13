const wait = (ms) => new Promise((done) => setTimeout(done, ms));

async function request(path, { method = "GET", json, body, keepalive } = {}) {
  // чтение повторяем: сервер на этом же компьютере может коротко перезапускаться
  for (let left = method === "GET" ? 2 : 0; ; left--) {
    let response = null;
    try {
      response = await fetch(path, {
        method,
        keepalive,
        headers: json ? { "Content-Type": "application/json" } : {},
        body: json ? JSON.stringify(json) : body,
      });
    } catch {
      /* ниже */
    }
    if (response?.ok) return response;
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
