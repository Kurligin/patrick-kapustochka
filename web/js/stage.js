/* Слайд сцены: общий вид для урока, просмотра темы и предпросмотра в плане. */
import { $, html, icon } from "./dom.js";
import { person } from "./hosts.js";

const card = ({ title, text }) => html`<div class="step el"><strong>${title}</strong>${text}</div>`;

function visual(scene) {
  const { kind, items } = scene.visual ?? {};
  if (kind === "vs" && items?.length === 2)
    return html`<div class="vis vscol">
      ${items.map(
        (side, i) =>
          html`<div class="half ${i ? "good" : "bad"}">
            <strong>${side.title}</strong>${(side.lines ?? []).map(
              (line) => html`<span class="el">${icon(i ? "ok" : "x")}<span>${line}</span></span>`,
            )}
          </div>`,
      )}
    </div>`;
  if (kind === "line" && items?.length)
    return html`<div class="vis tl">
      ${items.map(({ title, text }) => html`<div class="el"><i></i><strong>${title}</strong>${text}</div>`)}
    </div>`;
  if ((kind === "facts" || kind === "flow") && items?.length)
    return html`<div class="vis steps ${kind}">${items.map(card)}</div>`;
  return html`<div class="vis steps plain">
    ${(scene.bullets ?? []).map((text) => html`<div class="step el">${text}</div>`)}
  </div>`;
}

export function slide(scene) {
  const quote = scene.source?.quote;
  const repeated = !scene.visual && scene.bullets?.includes(quote);
  return html`<div class="slide" data-key="slide-${scene.id}">
    <h2>${scene.title}</h2>
    ${visual(scene)}
    ${quote && !repeated ? html`<div class="src">${icon("doc")}<span>${quote}</span></div>` : ""}
  </div>`;
}

export const nameOf = (hosts, line) => hosts.find((host) => host.id === line?.speaker)?.name ?? "";
export const caption = (hosts, line) =>
  line ? html`<div class="cap"><b>${nameOf(hosts, line)}</b>${line.text}</div>` : "";
export const pair = (hosts, speaker) =>
  html`<div class="hosts">${hosts.map((host) => person(host, host.id === speaker ? "talk" : ""))}</div>`;

/* Длина текста с сервера заранее неизвестна: если не влезает, уменьшаем шрифт блока. */
export function fit(root) {
  for (const box of root.querySelectorAll(".vis, .answer")) {
    box.style.fontSize = "";
    const strong = box.matches(".answer") ? [] : [...box.querySelectorAll("strong")];
    strong.forEach((node) => (node.style.fontSize = ""));
    const tight = () =>
      box.scrollHeight > box.clientHeight + 1 ||
      strong.some((node) => node.scrollWidth > node.clientWidth + 1) || // длинное слово в заголовке карточки
      [...box.children].some((node) => node.scrollHeight > node.clientHeight + 1);
    const size = parseFloat(getComputedStyle(box).fontSize);
    const heads = strong.map((node) => parseFloat(getComputedStyle(node).fontSize));
    for (let scale = 0.93; scale > 0.55 && tight(); scale -= 0.07) {
      box.style.fontSize = `${size * scale}px`;
      strong.forEach((node, i) => (node.style.fontSize = `${heads[i] * scale}px`));
    }
  }
}

export function highlight(root, share) {
  const elements = [...root.querySelectorAll(".slide .el")];
  const active = Math.min(elements.length - 1, Math.floor(share * elements.length));
  elements.forEach((node, i) => node.classList.toggle("on", i === active));
}

export const preview = (scene, hosts) =>
  html`<div class="pv card" data-key="pv-${scene.id}">
    <div class="stage">
      ${slide(scene)}${caption(hosts, scene.lines[0])}${pair(hosts, scene.lines[0]?.speaker)}
    </div>
  </div>`;

export const focusField = (selector) => {
  const field = $(selector);
  field?.focus();
  field?.setSelectionRange(field.value.length, field.value.length);
};
