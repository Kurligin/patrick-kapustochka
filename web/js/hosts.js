import { html, raw } from "./dom.js";

/* Персонажи: один рисунок, разные приметы. Ключи приходят с сервера в Host.look. */
const LOOK = {
  boris: {
    skin: "#eec1a0",
    hair: "#8d8f96",
    top: "#2f4a66",
    shirt: "#eef2f6",
    style: "short",
    glasses: 1,
    beard: 1,
  },
  elena: { skin: "#f2c9ab", hair: "#6d4632", top: "#7a3f52", shirt: "#f7ece6", style: "bob", lines: 1 },
  artem: { skin: "#eab892", hair: "#2d2420", top: "#e0913a", shirt: "#fff4e4", style: "curly" },
  dasha: { skin: "#f6cfb3", hair: "#b4552f", top: "#2f8f83", shirt: "#e9f7f4", style: "tail" },
  viktor: { skin: "#d9a27c", hair: "#4a4744", top: "#30343f", shirt: "#ffffff", style: "short", tie: 1 },
  irina: {
    skin: "#efc4a5",
    hair: "#c9c4be",
    top: "#46508a",
    shirt: "#eceefa",
    style: "bob",
    glasses: 1,
    lines: 1,
  },
};
export function person(host, cls = "") {
  const p = LOOK[host.look] ?? LOOK[host.id === "host" ? "elena" : "boris"],
    dk = "#2a2320";
  const back =
    {
      bob: `<path d="M50 78q-4-52 50-52t50 52q2 30-8 44H58q-10-14-8-44z" fill="${p.hair}"/>`,
      tail: `<path d="M140 66q34 6 26 60-14-4-22-26z" fill="${p.hair}"/>`,
    }[p.style] || "";
  const front = {
    short: `<path d="M60 74q-4-44 42-44t40 44q-6-18-18-22-26 8-50-2-10 6-14 24z" fill="${p.hair}"/>`,
    bob: `<path d="M58 84q-2-50 44-50t40 50q-8-24-24-32-18 20-46 16-10 4-14 16z" fill="${p.hair}"/>`,
    tail: `<path d="M58 78q-2-46 44-46t40 46q-8-20-26-26-22 14-44 10-10 4-14 16z" fill="${p.hair}"/>`,
    curly: `<g fill="${p.hair}"><circle cx="66" cy="60" r="15"/><circle cx="80" cy="44" r="17"/><circle cx="101" cy="38" r="18"/><circle cx="122" cy="46" r="16"/><circle cx="135" cy="61" r="14"/></g>`,
  }[p.style];
  return raw(`<svg class="${cls}" data-key="${host.id === "host" ? "host" : "expert"}" viewBox="0 0 200 240" aria-hidden="true">${back}
  <path d="M26 240q0-72 48-82h52q48 10 48 82z" fill="${p.top}"/>
  <path d="M80 156h40l-20 44z" fill="${p.shirt}"/>${p.tie ? '<path d="M95 164h10l4 34-9 12-9-12z" fill="#b3413c"/>' : ""}
  <path d="M74 158l-8 12 30 36zM126 158l8 12-30 36z" fill="#000" opacity=".14"/>
  <path d="M86 128h28v30q-14 12-28 0z" fill="${p.skin}"/><path d="M86 138q14 12 28 0v8q-14 10-28 0z" fill="#000" opacity=".09"/>
  <circle cx="58" cy="94" r="9" fill="${p.skin}"/><circle cx="142" cy="94" r="9" fill="${p.skin}"/>
  <path d="M60 80q0-38 40-38t40 38v16q0 46-40 46T60 96z" fill="${p.skin}"/>
  ${p.beard ? `<path d="M61 100q6 10 18 8 21-9 42 0 12 2 18-8-1 44-39 44T61 100z" fill="${p.hair}"/>` : ""}${front}
  <circle cx="72" cy="108" r="7" fill="#e0705a" opacity="${p.beard ? 0 : 0.22}"/><circle cx="128" cy="108" r="7" fill="#e0705a" opacity="${p.beard ? 0 : 0.22}"/>
  <g class="eyes"><ellipse cx="83" cy="92" rx="8.5" ry="9.5" fill="#fff"/><ellipse cx="117" cy="92" rx="8.5" ry="9.5" fill="#fff"/><circle cx="85" cy="93" r="5.4" fill="${dk}"/><circle cx="115" cy="93" r="5.4" fill="${dk}"/><circle cx="87" cy="90.5" r="1.8" fill="#fff"/><circle cx="117" cy="90.5" r="1.8" fill="#fff"/></g>
  <path d="M73 77q9-8 18-3M109 74q9-5 18 3" stroke="${p.hair === "#c9c4be" ? "#8b857e" : p.hair}" stroke-width="3.6" fill="none" stroke-linecap="round"/>
  ${p.lines ? '<path d="M68 99l-5 3M132 99l5 3" stroke="#000" opacity=".2" stroke-width="2" stroke-linecap="round"/>' : ""}
  ${p.glasses ? `<g fill="rgba(255,255,255,.25)" stroke="#3a3330" stroke-width="3"><rect x="69" y="79" width="28" height="26" rx="12"/><rect x="103" y="79" width="28" height="26" rx="12"/><path d="M97 89h6"/></g>` : ""}
  <path d="M100 98q-5 9 1 11" stroke="#000" opacity=".25" stroke-width="2.4" fill="none" stroke-linecap="round"/>
  <path class="mouth" d="M87 118Q100 130 113 118Q100 130 87 118z" fill="#8c3b34" stroke="#8c3b34" stroke-width="3" stroke-linejoin="round"/></svg>`);
}

/* Открыть рот говорящему на level от 0 до 1. */
export function moveMouths(root, level) {
  root.querySelectorAll(".hosts .mouth").forEach((mouth) => {
    const open = mouth.closest(".talk") ? level * 14 : 0;
    mouth.setAttribute("d", `M87 118Q100 ${130 + open} 113 118Q100 ${130 - open * 0.5} 87 118z`);
  });
}

export const duo = (hosts) => html`<div class="duo">${hosts.map((host) => person(host))}</div>`;
