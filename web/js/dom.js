/* Разметка из строк. html`...` экранирует каждую подстановку, поэтому текст с сервера и от людей
   попадает на страницу только как текст. */
export const $ = (selector, root = document) => root.querySelector(selector);

class Html {
  constructor(text) {
    this.text = text;
  }
}
const ENTITIES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const out = (value) => {
  if (value instanceof Html) return value.text;
  if (Array.isArray(value)) return value.map(out).join("");
  if (value == null || value === false) return "";
  return String(value).replace(/[&<>"']/g, (c) => ENTITIES[c]);
};
export const html = (parts, ...values) =>
  new Html(parts.reduce((text, part, i) => text + part + (i < values.length ? out(values[i]) : ""), ""));

// только для своих рисунков: данные сюда не передавать
export const raw = (text) => new Html(text);

export const icon = (name) => html`<svg class="i" aria-hidden="true"><use href="#i-${name}" /></svg>`;
export const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
export const calm = () => matchMedia("(prefers-reduced-motion:reduce)").matches;

export function plural(n, one, few, many) {
  const tens = n % 100;
  const units = n % 10;
  if (tens > 10 && tens < 20) return `${n} ${many}`;
  return `${n} ${units === 1 ? one : units > 1 && units < 5 ? few : many}`;
}

/* Обновить страницу на месте: фокус, набранный текст и прокрутка остаются. */
const keyOf = (node) => node.dataset?.key || node.id || "";

function patch(from, to) {
  if (from.nodeType !== Node.ELEMENT_NODE) {
    if (from.data !== to.data) from.data = to.data;
    return;
  }
  for (const { name } of [...from.attributes]) if (!to.hasAttribute(name)) from.removeAttribute(name);
  for (const { name, value } of to.attributes)
    if (from.getAttribute(name) !== value) from.setAttribute(name, value);
  morph(from, to);
}

function morph(from, to) {
  const keyed = new Map([...from.children].filter(keyOf).map((node) => [keyOf(node), node]));
  let at = from.firstChild;
  for (const next of [...to.childNodes]) {
    const key = keyOf(next);
    const same = key ? keyed.get(key) : at && !keyOf(at) ? at : null;
    if (!same || same.nodeName !== next.nodeName) {
      from.insertBefore(next, at);
      continue;
    }
    if (same === at) at = at.nextSibling;
    else from.insertBefore(same, at);
    patch(same, next);
  }
  while (at) {
    const rest = at.nextSibling;
    at.remove();
    at = rest;
  }
}

export function paint(root, view) {
  const template = document.createElement("template");
  template.innerHTML = out(view);
  morph(root, template.content);
}

let toastTimer;
export function toast(text, label, action) {
  const box = $("#toast");
  const close = () => box.replaceChildren();
  clearTimeout(toastTimer);
  close();
  paint(box, html`<div class="toast">${text}${label ? html`<button>${label}</button>` : ""}</div>`);
  if (label)
    $("button", box).onclick = () => {
      close();
      action();
    };
  toastTimer = setTimeout(close, label ? 9000 : 4000);
}
export const hideToast = () => $("#toast").replaceChildren();
