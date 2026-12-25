// The reusable cast, places and props. Everything is drawn as SVG by this file, so it costs
// nothing, needs no licence and looks the same in every film. A "story" scene combines them.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { ROOT } from "./paths.mjs";

const n = (x) => Number(x.toFixed(3));
const safe = (c) => (/^#[0-9a-f]{3,8}$/i.test(c ?? "") ? c : "#888888");

function random(seed) {
  let a = [...seed].reduce((h, c) => (Math.imul(h, 31) + c.charCodeAt(0)) | 0, 7);
  return () => { a = (a + 0x6d2b79f5) | 0; let r = Math.imul(a ^ (a >>> 15), 1 | a); r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r; return ((r ^ (r >>> 14)) >>> 0) / 4294967296; };
}

// ---------- movement helpers: every repeat is finite and ends with the scene ----------
const obj = (o) => JSON.stringify(o);
const to = (el, from, end, at) => `tl.fromTo("#${el}",${obj(from)},${obj(end)},${n(at)});`;
const loop = (el, from, end, period, at, seconds, extra = {}) => {
  const times = Math.max(1, Math.floor(seconds / period));
  return to(el, from, { ...end, duration: n(Math.min(period, seconds)), repeat: times - 1, yoyo: true, ease: "sine.inOut", ...extra }, at);
};
const PIVOT = { svgOrigin: "0 0" };

// ---------- people ----------
export const PEOPLE = {
  girl: { size: 0.82, skin: "#c98a5e", hair: "#2b1a14", style: "ponytail", top: "#ff7a59", bottom: "#3d5a98" },
  boy: { size: 0.82, skin: "#b97a50", hair: "#22160f", style: "short", top: "#2fa58d", bottom: "#4a4e69" },
  woman: { skin: "#d19a6c", hair: "#2a1712", style: "long", top: "#c8553d", bottom: "#2d3e63" },
  man: { skin: "#a86b43", hair: "#1d130e", style: "short", top: "#3a6ea5", bottom: "#33364a" },
  grandma: { size: 0.94, skin: "#cf9a72", hair: "#d9d9de", style: "bun", glasses: true, top: "#8e5ea2", bottom: "#5b4b73" },
  grandpa: { size: 0.96, skin: "#b9835a", hair: "#e4e4e8", style: "bald", beard: true, glasses: true, top: "#7a8450", bottom: "#4d4a40" },
  teacher: { skin: "#c08457", hair: "#24150f", style: "bun", glasses: true, top: "#2a9d8f", bottom: "#264653" },
  scientist: { skin: "#d6a37a", hair: "#5a3a22", style: "short", glasses: true, coat: true, top: "#5fa8d3", bottom: "#3b4252" },
  doctor: { skin: "#b5774b", hair: "#1f1410", style: "long", coat: true, stethoscope: true, top: "#48b0a2", bottom: "#33506b" },
  farmer: { skin: "#a5683f", hair: "#1d130e", style: "short", hat: "#e0b252", top: "#d9632f", bottom: "#4f6d8f" },
  worker: { skin: "#ba7c50", hair: "#1d130e", style: "short", hat: "#ffc533", top: "#f0803c", bottom: "#3d4a5c" },
  astronaut: { skin: "#c98a5e", hair: "#2b1a14", style: "short", helmet: true, top: "#f1f4f9", bottom: "#dfe5ee" },
  king: { skin: "#b97a50", hair: "#3a2417", style: "short", beard: true, crown: true, top: "#8c2f39", bottom: "#5a1f2b" },
  robot: { robot: true, top: "#8fa3bf", bottom: "#5c6f8c", skin: "#dbe5f1", hair: "#ffb703" },
};
export const ANIMALS = {
  dog: { fur: "#c58b52", dark: "#7c4f2a", ears: "flop" }, cat: { fur: "#f0a04b", dark: "#b5651d", ears: "point" },
  rabbit: { fur: "#e9e4df", dark: "#c3b4aa", ears: "long" }, cow: { fur: "#f4efe8", dark: "#4a3a33", ears: "side", spots: true },
  lion: { fur: "#e3a849", dark: "#9c5a1f", ears: "round", mane: true },
  bird: { flies: true, fur: "#3d8bd0", dark: "#235d94" },
};
export const ACTIONS = ["idle", "walk", "run", "talk", "wave", "point", "think", "jump", "cheer"];

// Characters the user saved. They keep their look from film to film.
export function savedCast() {
  const file = join(ROOT, "library", "characters.json");
  return existsSync(file) ? JSON.parse(readFileSync(file, "utf8")) : {};
}

// Each character keeps one speaking voice per language.
const SPEAKS = {
  girl: ["af_sky", "hf_beta"], boy: ["am_puck", "hm_psi"], woman: ["af_bella", "hf_alpha"], man: ["am_michael", "hm_omega"], grandma: ["bf_emma", "hf_alpha"],
  grandpa: ["bm_george", "hm_omega"], teacher: ["af_sarah", "hf_alpha"], scientist: ["am_eric", "hm_psi"], doctor: ["af_nova", "hf_beta"], farmer: ["am_adam", "hm_omega"],
  worker: ["am_liam", "hm_psi"], astronaut: ["am_echo", "hm_psi"], king: ["am_onyx", "hm_omega"], robot: ["am_echo", "hm_psi"], dog: ["am_puck", "hm_psi"], cat: ["af_nicole", "hf_beta"],
  rabbit: ["af_sky", "hf_beta"], cow: ["af_kore", "hf_alpha"], lion: ["am_fenrir", "hm_omega"], bird: ["af_jessica", "hf_beta"],
};
export function voiceOf(who, lang) {
  const mine = savedCast()[who], pair = SPEAKS[who] ?? SPEAKS[mine?.base] ?? SPEAKS.woman;
  return mine?.voice ?? pair[lang === "hi" ? 1 : 0];
}

function look(who) {
  const mine = savedCast()[who];
  if (mine) return { ...(PEOPLE[mine.base] ?? PEOPLE.woman), ...mine };
  return PEOPLE[who] ?? ANIMALS[who];
}
export const castNames = () => [...Object.keys(PEOPLE), ...Object.keys(ANIMALS), ...Object.keys(savedCast())];

function person(p, k) {
  const [skin, hair, top, bottom] = [p.skin, p.hair, p.coat ? "#f7f9fc" : p.top, p.bottom].map(safe);
  const part = (name, x, y, inner) => `<g transform="translate(${x} ${y})"><g id="${k}-${name}">${inner}</g></g>`;
  const leg = `<rect x="-17" y="-8" width="34" height="140" rx="15" fill="${bottom}"/><path d="M-17 128h32q22 2 24 22h-56z" fill="${p.robot ? "#40506a" : "#2a2530"}"/>`;
  const arm = `<rect x="-14" y="-10" width="28" height="118" rx="14" fill="${top}"/><circle cy="114" r="17" fill="${skin}"/>`;
  const backHair = { long: `<path d="M-70-78Q-74-150 0-150T70-78L76 26Q40 40 0 38T-76 26Z" fill="${hair}"/>`,
    ponytail: `<path d="M40-120q74 6 62 92-6 32-26 30 8-70-46-84z" fill="${hair}"/>`, bun: `<circle cy="-152" r="28" fill="${hair}"/>` }[p.style] ?? "";
  const frontHair = p.style === "bald" ? `<path d="M-64-70q-10-22 0-38 6 14 10 38zM64-70q10-22 0-38-6 14-10 38z" fill="${hair}"/>`
    : `<path d="M-66-76Q-74-146 0-148T66-76Q56-108 24-114-22-104-46-112-60-98-66-76Z" fill="${hair}"/>`;
  const eyes = `<g transform="translate(0 -70)"><g id="${k}-eyes"><ellipse cx="-23" rx="7" ry="9.5" fill="#23202b"/><ellipse cx="23" rx="7" ry="9.5" fill="#23202b"/><circle cx="-20.500" cy="-3" r="2.600" fill="#fff"/><circle cx="25.500" cy="-3" r="2.600" fill="#fff"/></g></g>`;
  const mouth = `<g transform="translate(0 -36)"><path id="${k}-mouth" d="M-17-2Q0 3 17-2 12 15 0 15T-17-2Z" fill="#8a2f3b"/></g>`;
  const head = p.robot
    ? `<path d="M0-140v-34" stroke="${bottom}" stroke-width="8"/><circle cy="-180" r="13" fill="${hair}"/><rect x="-70" y="-140" width="140" height="126" rx="30" fill="${top}"/><rect x="-54" y="-112" width="108" height="76" rx="22" fill="#1e2a3d"/><g transform="translate(0 -80)"><g id="${k}-eyes"><circle cx="-24" r="12" fill="#7df0ff"/><circle cx="24" r="12" fill="#7df0ff"/></g></g><g transform="translate(0 -52)"><rect id="${k}-mouth" x="-18" y="-3" width="36" height="9" rx="4" fill="#7df0ff"/></g>`
    : `${backHair}<rect x="-15" y="-22" width="30" height="34" fill="${skin}"/><circle cx="-62" cy="-68" r="12" fill="${skin}"/><circle cx="62" cy="-68" r="12" fill="${skin}"/><path d="M-61-82Q-61-136 0-136T61-82Q61-8 0-8T-61-82Z" fill="${skin}"/>`
      + `${p.beard ? `<path d="M-60-66Q-58 14 0 16T60-66Q44-46 0-48T-60-66Z" fill="${hair}"/>` : ""}${frontHair}${eyes}${mouth}`
      + `<path d="M-33-91q10-7 20 0M13-91q10-7 20 0" fill="none" stroke="${p.style === "bald" ? "#aaaab2" : hair}" stroke-width="5" stroke-linecap="round"/><circle cx="-40" cy="-48" r="9" fill="#e5644e" opacity=".28"/><circle cx="40" cy="-48" r="9" fill="#e5644e" opacity=".28"/>`
      + `${p.glasses ? `<g fill="none" stroke="#33303d" stroke-width="5"><circle cx="-24" cy="-70" r="19"/><circle cx="24" cy="-70" r="19"/><path d="M-5-70h10"/></g>` : ""}`
      + `${p.hat ? `<ellipse cy="-116" rx="100" ry="18" fill="${safe(p.hat)}"/><path d="M-60-116q0-62 60-62t60 62z" fill="${safe(p.hat)}"/><path d="M-60-122h120" stroke="#00000033" stroke-width="10"/>` : ""}`
      + `${p.crown ? `<path d="M-56-126l-6-62 34 30 28-42 28 42 34-30-6 62z" fill="#ffc533"/>` : ""}`
      + `${p.helmet ? `<circle cy="-74" r="96" fill="#bfe3ff" opacity=".3"/><circle cy="-74" r="96" fill="none" stroke="#fff" stroke-width="13"/><path d="M-60-116q18-34 52-40" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity=".8"/>` : ""}`;
  return `<ellipse rx="86" ry="13" cy="2" fill="#000" opacity=".16"/><g id="${k}-body">`
    + part("legL", -25, -150, leg) + part("legR", 25, -150, leg) + part("armL", -56, -278, arm)
    + `<path d="M-34-300H34Q66-298 66-262L58${p.coat ? "-84" : "-140"}H-58L-66-262Q-66-298-34-300Z" fill="${top}"/>`
    + (p.coat ? `<path d="M-17-300L0-236 17-300Z" fill="${safe(p.top)}"/><path d="M0-236V-86" stroke="#c9d3df" stroke-width="4"/><path d="M22-180h26" stroke="#c9d3df" stroke-width="5"/>` : "")
    + (p.stethoscope ? `<path d="M-26-298Q-22-222 0-220T26-298M0-220v34" fill="none" stroke="#33405a" stroke-width="6"/><circle cy="-180" r="10" fill="#33405a"/>` : "")
    + (p.robot ? `<rect x="-32" y="-262" width="64" height="48" rx="10" fill="#1e2a3d"/><circle cx="-14" cy="-238" r="7" fill="#ff6b5e"/><circle cx="12" cy="-238" r="7" fill="#7dffa8"/>` : "")
    + part("armR", 56, -278, arm) + part("head", 0, -296, head) + "</g>";
}

function animal(a, k) {
  const f = safe(a.fur), d = safe(a.dark);
  if (a.flies) return `<g id="${k}-body"><path d="M-70-300l-52-22 8 40z" fill="${d}"/><ellipse cy="-300" rx="76" ry="48" fill="${f}"/><circle cx="62" cy="-338" r="36" fill="${f}"/><path d="M94-344l38 12-38 12z" fill="#ffb703"/><g transform="translate(70 -344)"><g id="${k}-eyes"><circle r="6" fill="#1d1b26"/></g></g><g transform="translate(-8 -310)"><path id="${k}-wing" d="M-40 0Q-34-92 30-98 42-34 26 6Z" fill="${d}"/></g></g>`;
  const ear = { flop: `<path d="M-36-46q-34 4-28 62 26 4 38-40z" fill="${d}"/><path d="M36-46q34 4 28 62-26 4-38-40z" fill="${d}"/>`, point: `<path d="M-46-26l-4-54 40 26zM46-26l4-54-40 26z" fill="${f}"/>`,
    long: `<ellipse cx="-22" cy="-86" rx="14" ry="50" fill="${f}"/><ellipse cx="22" cy="-86" rx="14" ry="50" fill="${f}"/><ellipse cx="-22" cy="-82" rx="6" ry="34" fill="#f3b6b0"/><ellipse cx="22" cy="-82" rx="6" ry="34" fill="#f3b6b0"/>`,
    side: `<ellipse cx="-62" cy="-20" rx="26" ry="13" fill="${d}"/><ellipse cx="62" cy="-20" rx="26" ry="13" fill="${d}"/><path d="M-28-46q-8-26-20-30M28-46q8-26 20-30" stroke="#cdbf9f" stroke-width="11" fill="none" stroke-linecap="round"/>`,
    round: `<circle cx="-40" cy="-40" r="17" fill="${f}"/><circle cx="40" cy="-40" r="17" fill="${f}"/>` }[a.ears];
  const leg = (name, x) => `<g transform="translate(${x} -92)"><g id="${k}-${name}"><rect x="-13" y="-10" width="26" height="102" rx="12" fill="${f}"/><rect x="-13" y="74" width="30" height="18" rx="8" fill="${d}"/></g></g>`;
  return `<ellipse rx="130" ry="13" cy="2" fill="#000" opacity=".16"/><g id="${k}-body"><g transform="translate(-104 -160)"><path id="${k}-tail" d="M0 0Q-56-8-52-74" fill="none" stroke="${d}" stroke-width="17" stroke-linecap="round"/></g>`
    + leg("legL", -72) + leg("armL", 62) + `<rect x="-118" y="-196" width="216" height="118" rx="56" fill="${f}"/>${a.spots ? `<ellipse cx="-50" cy="-160" rx="34" ry="24" fill="${d}"/><ellipse cx="26" cy="-118" rx="26" ry="18" fill="${d}"/>` : ""}`
    + leg("legR", -40) + leg("armR", 88)
    + `<g transform="translate(108 -216)"><g id="${k}-head">${a.mane ? `<circle r="88" fill="${d}"/>` : ""}${ear}<circle r="58" fill="${f}"/><ellipse cy="22" rx="34" ry="25" fill="#fff" opacity=".6"/><g transform="translate(0 -8)"><g id="${k}-eyes"><circle cx="-22" r="7.500" fill="#1d1b26"/><circle cx="22" r="7.500" fill="#1d1b26"/></g></g><path d="M-10 10h20l-10 12z" fill="#3b2a2a"/><g transform="translate(0 28)"><path id="${k}-mouth" d="M-14 0Q0 6 14 0 8 14 0 14T-14 0Z" fill="#8a2f3b"/></g></g></g></g>`;
}

function actor(a, k, c) {
  const p = look(a.who);
  if (!p) throw new Error(`Unknown character "${a.who}". Choose from: ${castNames().join(", ")}`);
  const beast = !!p.fur, size = c.unit * (p.size ?? 1) * (a.size ?? 1), left = a.face === "left" ? -1 : 1;
  const x = (c.W * a.at) / 100, { t, d } = c;
  const from = a.from === undefined ? (a.at < 50 ? -260 : c.W + 260) : (c.W * a.from) / 100;
  const moving = a.do === "walk" || a.do === "run";
  // Walkers look where they are going.
  const facing = moving ? (from < x ? 1 : -1) : left;
  const bubble = a.do === "think" ? `<g id="${k}-thought" transform="translate(${95 * size} ${-430 * size})"><circle cx="0" cy="${70 * size}" r="${9 * size}" fill="#fff"/><circle cx="${20 * size}" cy="${42 * size}" r="${14 * size}" fill="#fff"/><path transform="scale(${n(size)})" d="M30 20a42 42 0 0 1 8-80 58 58 0 0 1 106-8 46 46 0 0 1 18 88z" fill="#fff"/><g transform="scale(${n(size)})"><circle id="${k}-d0" cx="66" cy="-22" r="9" fill="#5b6785"/><circle id="${k}-d1" cx="96" cy="-22" r="9" fill="#5b6785"/><circle id="${k}-d2" cx="126" cy="-22" r="9" fill="#5b6785"/></g></g>` : "";
  const html = `<g id="${k}"><g transform="translate(${n(x)} ${n(c.G + (a.lift ?? 0) * -c.unit * 4)})"><g transform="scale(${n(size * facing)} ${n(size)})">${beast ? animal(p, k) : person(p, k)}</g>${bubble}</g></g>`;

  let js = "";
  const rock = (name, lo, hi, period, at, len) => { js += loop(`${k}-${name}`, { rotation: lo, ...PIVOT }, { rotation: hi }, period, at, len); };
  for (let at = t + 0.9; at < t + d - 0.4; at += 2.3) js += to(`${k}-eyes`, { scaleY: 1, ...PIVOT }, { scaleY: 0.1, duration: 0.08, yoyo: true, repeat: 1, immediateRender: false }, at);
  if (p.flies) { js += loop(`${k}-wing`, { scaleY: 1, ...PIVOT }, { scaleY: -0.5 }, 0.17, t, d); js += loop(`${k}-body`, { y: 0 }, { y: -34 }, 1, t, d); }
  if (beast && !p.flies) rock("tail", -9, 16, 0.32, t, d);
  if (moving) {
    const step = a.do === "run" ? 0.2 : 0.34, len = Math.min(d * 0.75, a.do === "run" ? 2.2 : 3.6), swing = a.do === "run" ? 38 : 26;
    js += to(k, { x: n(from - x) }, { x: 0, duration: n(len), ease: "none" }, t);
    if (!p.flies) {
      const steps = Math.max(2, Math.round(len / step / 2) * 2) - 1, period = len / (steps + 1);
      const stride = (name, s) => { js += to(`${k}-${name}`, { rotation: s, ...PIVOT }, { rotation: -s, duration: n(period), repeat: steps, yoyo: true, ease: "sine.inOut" }, t)
        + to(`${k}-${name}`, { rotation: s, ...PIVOT }, { rotation: 0, duration: 0.2, immediateRender: false }, t + len); };
      stride("legL", swing); stride("legR", -swing); stride("armL", -swing); stride("armR", swing);
      js += to(`${k}-body`, { y: 0 }, { y: -9, duration: n(period / 2), repeat: steps * 2 + 1, yoyo: true, ease: "sine.out" }, t);
      if (d - len > 1.2) js += loop(`${k}-head`, { rotation: 0, ...PIVOT }, { rotation: 4, immediateRender: false }, 0.7, t + len + 0.2, d - len - 0.2);
    }
    return { html, js };
  }
  if (p.flies) return { html, js };
  const hop = (h, period) => { js += loop(`${k}-body`, { y: 0 }, { y: -h }, period, t + 0.2, d - 0.2, { ease: "power2.out" }); };
  if (a.do === "jump") hop(80, 0.34);
  else if (a.do === "cheer") hop(38, 0.26);
  else js += loop(`${k}-body`, { scaleY: 1, ...PIVOT }, { scaleY: 1.014 }, 0.85, t, d);
  if (a.do === "talk") {
    js += loop(`${k}-mouth`, { scaleY: 0.35, ...PIVOT }, { scaleY: 1.25 }, 0.13, t + 0.2, Math.max(0.3, d - 0.8));
    rock("head", -2.5, 3.5, 0.55, t, d); rock("armR", beast ? 0 : -8, beast ? 0 : -52, 0.62, t, d);
  } else if (a.do === "think") {
    rock("head", 3, 8, 1.1, t, d);
    js += to(`${k}-thought`, { opacity: 0 }, { opacity: 1, duration: 0.4 }, t + 0.3);
    [0, 1, 2].forEach((i) => { js += loop(`${k}-d${i}`, { y: 0 }, { y: -11 }, 0.36, t + 0.6 + i * 0.12, d - 1.1); });
  } else rock("head", -1.5, 2.5, 0.95, t, d);
  if (beast) return { html, js };
  if (a.do === "wave") rock("armR", -142, -172, 0.26, t, d);
  if (a.do === "cheer") { rock("armR", -148, -168, 0.26, t, d); rock("armL", 148, 168, 0.26, t, d); }
  if (a.do === "point") rock("armR", -84, -92, 0.6, t, d);
  if (["idle", "wave", "point", "talk", "think", "jump"].includes(a.do)) rock("armL", 3, 8, 0.85, t, d);
  if (["idle", "jump", "think"].includes(a.do)) rock("armR", -3, -8, 0.85, t, d);
  return { html, js };
}

// ---------- props: drawn around 0,0, about 200 units wide, standing on y=0 ----------
const cog = (fill) => `<g fill="${fill}">${[0, 45, 90, 135].map((r) => `<rect x="-16" y="-92" width="32" height="184" rx="6" transform="rotate(${r})"/>`).join("")}<circle r="66"/></g><circle r="26" fill="#fff" opacity=".85"/>`;
export const PROPS = {
  tree: `<rect x="-15" y="-150" width="30" height="150" fill="#7a5230"/><circle cx="-46" cy="-190" r="62" fill="#3f8f4f"/><circle cx="48" cy="-186" r="58" fill="#3f8f4f"/><circle cy="-246" r="74" fill="#4fa65f"/>`,
  plant: `<path d="M0 0v-120" stroke="#3f8f4f" stroke-width="12"/><path d="M0-60q-64-6-74-60 62-2 74 60zM0-84q58-10 66-66-58 4-66 66z" fill="#57b368"/><circle cy="-140" r="20" fill="#ffc533"/><g fill="#ff7a59"><circle cy="-176" r="17"/><circle cx="34" cy="-150" r="17"/><circle cx="22" cy="-112" r="17"/><circle cx="-22" cy="-112" r="17"/><circle cx="-34" cy="-150" r="17"/></g>`,
  house: `<rect x="-110" y="-150" width="220" height="150" fill="#f6dfb8"/><path d="M-136-146L0-256 136-146z" fill="#c8553d"/><rect x="-26" y="-88" width="52" height="88" rx="6" fill="#7a5230"/><rect x="-88" y="-118" width="44" height="44" fill="#9bd6f5"/><rect x="44" y="-118" width="44" height="44" fill="#9bd6f5"/>`,
  building: `<rect x="-80" y="-330" width="160" height="330" fill="#5f7ca6"/>${[0, 1, 2, 3, 4].map((r) => [-50, -12, 26].map((x) => `<rect x="${x}" y="${-300 + r * 54}" width="24" height="32" fill="#ffe59a"/>`).join("")).join("")}`,
  factory: `<path d="M-140 0v-130l70 44v-44l70 44v-44l70 44V0z" fill="#8b93a7"/><rect x="82" y="-240" width="40" height="240" fill="#6b7388"/><rect x="82" y="-216" width="40" height="16" fill="#c8553d"/><g fill="#c9ced8"><circle cx="104" cy="-272" r="26"/><circle cx="136" cy="-306" r="34"/></g>`,
  car: `<path d="M-130-34q0-44 44-48l34-46h84l40 46q56 4 56 48z" fill="#e4572e"/><path d="M-38-84l24-32h24v32zM22-84v-32h22l26 32z" fill="#cbeafd"/><circle cx="-70" cy="-30" r="30" fill="#2b2d3a"/><circle cx="72" cy="-30" r="30" fill="#2b2d3a"/><circle cx="-70" cy="-30" r="12" fill="#c9ced8"/><circle cx="72" cy="-30" r="12" fill="#c9ced8"/>`,
  train: `<rect x="-150" y="-140" width="300" height="106" rx="22" fill="#3a6ea5"/><g fill="#d7efff"><rect x="-126" y="-118" width="54" height="40" rx="6"/><rect x="-56" y="-118" width="54" height="40" rx="6"/><rect x="14" y="-118" width="54" height="40" rx="6"/><path d="M86-118h36q14 14 16 40H86z"/></g><path d="M-150-58h300" stroke="#ffc533" stroke-width="9"/><g fill="#2b2d3a"><circle cx="-104" cy="-22" r="20"/><circle cx="-54" cy="-22" r="20"/><circle cx="54" cy="-22" r="20"/><circle cx="104" cy="-22" r="20"/></g>`,
  plane: `<path d="M-140-104q0-26 40-26H70q66 4 76 34-20 20-76 20h-160q-50 0-50-28z" fill="#f4f7fb"/><path d="M-30-92h64l-60 74h-34zM-128-128l-22-56h36l40 56z" fill="#3a6ea5"/><g fill="#7cc4ee"><circle cx="-40" cy="-108" r="8"/><circle cx="-10" cy="-108" r="8"/><circle cx="20" cy="-108" r="8"/><circle cx="50" cy="-108" r="8"/></g>`,
  boat: `<path d="M-130-60h260q-24 60-70 60h-120q-46 0-70-60z" fill="#a4582f"/><path d="M0-66v-170" stroke="#6d4428" stroke-width="10"/><path d="M10-228q94 60 96 148H10z" fill="#fff6e4"/><path d="M-10-200q-68 48-74 120h74z" fill="#ff9f5a"/>`,
  rocket: `<path d="M-34-40q-2 30 34 74 36-44 34-74z" fill="#ff9f1c"/><path d="M-52-88l-44 62 50 4zM52-88l44 62-50 4z" fill="#c8553d"/><path d="M0-280q62 66 62 160 0 50-22 84h-80q-22-34-22-84 0-94 62-160z" fill="#f4f7fb"/><path d="M0-280q32 34 48 76h-96q16-42 48-76z" fill="#c8553d"/><circle cy="-154" r="25" fill="#7cc4ee" stroke="#5c6f8c" stroke-width="8"/>`,
  planet: `<circle cy="-100" r="80" fill="#e79a5b"/><path d="M-74-126q74 26 148 0M-78-88q78 28 156 0" stroke="#c8743a" stroke-width="13" fill="none"/><ellipse cy="-100" rx="132" ry="25" fill="none" stroke="#ffe0a8" stroke-width="13" transform="rotate(-14 0 -100)"/>`,
  earth: `<circle cy="-100" r="96" fill="#3d8bd0"/><path d="M-62-152q34-26 70-10-2 28-34 30-8 34-34 26-14-24-2-46zM12-94q42-20 68 6-8 48-40 66-22-18-28-72zM-54-66q26-6 32 14-6 22-18 26-16-18-14-40z" fill="#5bb46b"/><path d="M-52-172q24-20 52-22" stroke="#fff" stroke-width="9" stroke-linecap="round" fill="none" opacity=".6"/>`,
  moon: `<circle cy="-100" r="84" fill="#ece6d2"/><g fill="#cfc7ae"><circle cx="-28" cy="-126" r="19"/><circle cx="30" cy="-86" r="25"/><circle cx="-22" cy="-62" r="13"/></g>`,
  sun: `<g fill="#ffc533">${[0, 30, 60, 90, 120, 150].map((r) => `<rect x="-8" y="-230" width="16" height="260" rx="8" transform="rotate(${r} 0 -100)"/>`).join("")}</g><circle cy="-100" r="80" fill="#ffd95a"/>`,
  cloud: `<path d="M-96-40a48 48 0 0 1 8-94 76 76 0 0 1 142-20 58 58 0 0 1 44 114z" fill="#fff"/>`,
  rain: `<path d="M-96-120a48 48 0 0 1 8-94 76 76 0 0 1 142-20 58 58 0 0 1 44 114z" fill="#8fa3bf"/><path d="M-66-96l-16 44M-20-96l-16 44M26-96l-16 44M72-96l-16 44M-44-44l-14 38M4-44l-14 38M50-44l-14 38" stroke="#3d8bd0" stroke-width="11" stroke-linecap="round"/>`,
  lightning: `<path d="M22-240l-88 130h54l-30 110 104-146H4z" fill="#ffc533"/>`,
  fire: `<path d="M0 0q-80-8-80-86 0-58 50-96 2 34 24 42-8-66 34-110 0 58 34 96 24 30 18 74-8 74-80 80z" fill="#ff7a2f"/><path d="M0 0q-42-6-42-50 2-36 36-62 8 34 26 48 18 58-20 64z" fill="#ffd24a"/>`,
  water: `<path d="M0-220q84 104 84 146A84 76 0 0 1-84-74Q-84-116 0-220z" fill="#3d9be0"/><path d="M-48-72q4 34 36 42" stroke="#fff" stroke-width="11" stroke-linecap="round" fill="none" opacity=".7"/>`,
  book: `<path d="M0-24q-54-34-124-18v-122q70-16 124 18 54-34 124-18v122q-70-16-124 18z" fill="#fffaf0" stroke="#3a6ea5" stroke-width="13" stroke-linejoin="round"/><path d="M0-142v112M-96-126q36-6 70 6M-96-96q36-6 70 6M96-126q-36-6-70 6M96-96q-36-6-70 6" stroke="#9fb0c6" stroke-width="7" fill="none"/>`,
  computer: `<rect x="-126" y="-190" width="252" height="154" rx="14" fill="#2f3a4f"/><rect x="-110" y="-174" width="220" height="122" fill="#7fd1f5"/><path d="M-84-140h96M-84-114h136M-84-88h70" stroke="#fff" stroke-width="11" stroke-linecap="round"/><path d="M-160-24h320l-20 24h-280z" fill="#8d9ab0"/>`,
  phone: `<rect x="-58" y="-226" width="116" height="226" rx="22" fill="#2b2d3a"/><rect x="-46" y="-206" width="92" height="172" fill="#7fd1f5"/><circle cx="-10" cy="-140" r="22" fill="#fff"/><path d="M-32-84h64M-32-62h42" stroke="#fff" stroke-width="10" stroke-linecap="round"/>`,
  idea: `<path d="M-38-62q-2-26-26-52a76 76 0 1 1 128 0q-24 26-26 52z" fill="#ffd95a"/><path d="M-34-50h68M-30-30h60M-16-10h32" stroke="#7a8296" stroke-width="13" stroke-linecap="round"/><path d="M-18-66l-10-50 28 16 28-16-10 50" fill="none" stroke="#e08e1b" stroke-width="7"/>`,
  brain: `<path d="M-8-30q-34 18-58-8-38-4-32-44-24-28 4-54 0-42 42-42 24-26 50 0zM8-30q34 18 58-8 38-4 32-44 24-28-4-54 0-42-42-42-24-26-50 0z" fill="#f29cae"/><path d="M-70-122q28-6 34 18M-74-78q26 14 42-8M70-122q-28-6-34 18M74-78q-26 14-42-8" stroke="#c96a81" stroke-width="8" stroke-linecap="round" fill="none"/>`,
  heart: `<path d="M0-10q-108-76-108-140 4-58 58-58 34 2 50 36 16-34 50-36 54 0 58 58 0 64-108 140z" fill="#e63950"/><path d="M-76-150q2-24 24-28" stroke="#fff" stroke-width="11" stroke-linecap="round" fill="none" opacity=".7"/>`,
  germ: `<g stroke="#5c9e45" stroke-width="13" stroke-linecap="round">${[0, 45, 90, 135].map((r) => `<path d="M0-196V-4" transform="rotate(${r} 0 -100)"/>`).join("")}</g><circle cy="-100" r="66" fill="#7cc35f"/><circle cx="-22" cy="-110" r="9" fill="#23301d"/><circle cx="22" cy="-110" r="9" fill="#23301d"/><path d="M-22-74q22-16 44 0" stroke="#23301d" stroke-width="7" fill="none" stroke-linecap="round"/>`,
  shield: `<path d="M0-220q50 34 100 34 0 132-100 186Q-100-54-100-186q50 0 100-34z" fill="#3a6ea5"/><path d="M-44-108l32 34 60-68" stroke="#fff" stroke-width="19" stroke-linecap="round" stroke-linejoin="round" fill="none"/>`,
  medicine: `<g transform="rotate(38 0 -100)"><rect x="-104" y="-138" width="208" height="76" rx="38" fill="#fff"/><path d="M0-138h66a38 38 0 0 1 0 76H0z" fill="#e4572e"/></g>`,
  flask: `<path d="M-26-220h52M-18-216v74L-88-26q-10 26 18 26H70q28 0 18-26L18-142v-74" fill="#e8f7ff" stroke="#5c6f8c" stroke-width="10" stroke-linejoin="round"/><path d="M-52-74H52L78-26q4 14-10 14H-68q-14 0-10-14z" fill="#8e5ea2"/><circle cx="-16" cy="-46" r="9" fill="#fff" opacity=".7"/><circle cx="24" cy="-34" r="6" fill="#fff" opacity=".7"/>`,
  atom: `<g transform="translate(0 -110)" fill="none" stroke="#3a6ea5" stroke-width="9"><ellipse rx="108" ry="40"/><ellipse rx="108" ry="40" transform="rotate(60)"/><ellipse rx="108" ry="40" transform="rotate(120)"/><circle r="19" fill="#e4572e" stroke="none"/></g>`,
  gear: `<g transform="translate(0 -96)">${cog("#7a8aa5")}</g>`,
  clock: `<circle cy="-100" r="94" fill="#fffaf0" stroke="#3b4a68" stroke-width="15"/><path d="M0-100v-56M0-100l40 24" stroke="#e4572e" stroke-width="12" stroke-linecap="round"/><g fill="#3b4a68"><circle cy="-174" r="6"/><circle cy="-26" r="6"/><circle cx="-74" cy="-100" r="6"/><circle cx="74" cy="-100" r="6"/></g>`,
  money: `<g fill="#e0a526"><ellipse cy="-22" rx="80" ry="24"/><ellipse cy="-50" rx="80" ry="24"/><ellipse cy="-78" rx="80" ry="24"/></g><ellipse cy="-92" rx="80" ry="24" fill="#ffd24a"/><circle cx="54" cy="-156" r="44" fill="#ffd24a" stroke="#e0a526" stroke-width="9"/><path d="M38-172h32M38-158h32M46-172q26 14-4 24l22 18" stroke="#a8730f" stroke-width="6" fill="none"/>`,
  chart: `<path d="M-110-200V0h230" stroke="#3b4a68" stroke-width="10" fill="none"/><rect x="-82" y="-70" width="40" height="66" fill="#7cc4ee"/><rect x="-26" y="-112" width="40" height="108" fill="#3d8bd0"/><rect x="30" y="-168" width="40" height="164" fill="#ff9f1c"/>`,
  battery: `<rect x="-62" y="-196" width="124" height="196" rx="18" fill="#3b4a68"/><rect x="-24" y="-218" width="48" height="24" fill="#3b4a68"/><rect x="-46" y="-120" width="92" height="104" rx="8" fill="#7cc35f"/><path d="M14-162l-42 74h28l-12 56 44-78H4z" fill="#ffd24a"/>`,
  food: `<path d="M0-140q60-34 88 18 14 74-42 116-24 12-46 0-22 12-46 0-56-42-42-116 28-52 88-18z" fill="#e4433a"/><path d="M0-138q-4-34 16-54" stroke="#7a5230" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M14-164q36-34 62-10-28 30-62 10z" fill="#57b368"/>`,
  ball: `<circle cy="-60" r="60" fill="#ff7a59"/><path d="M-58-72q58 30 116 0M0-120q-34 60 0 120" stroke="#fff" stroke-width="9" fill="none"/>`,
  star: `<path d="M0-216l32 74 80 8-60 54 18 80L0-42-70 0l18-80-60-54 80-8z" fill="#ffc533"/>`,
  trophy: `<path d="M-62-210H62q0 118-62 126-62-8-62-126zM-62-190h-44q2 66 58 72M62-190h44q-2 66-58 72" fill="#ffc533" stroke="#e0a526" stroke-width="10"/><path d="M-14-88h28v44h34V0h-96v-44h34z" fill="#e0a526"/>`,
  question: `<path d="M-52-158q4-56 56-56t54 50q0 34-34 50-22 10-22 40" fill="none" stroke="#ff7a59" stroke-width="30" stroke-linecap="round"/><circle cx="2" cy="-18" r="19" fill="#ff7a59"/>`,
  recycle: `<g fill="none" stroke="#43a35c" stroke-width="22"><path d="M-70-60A78 78 0 0 1 0-178"/><path d="M36-168A78 78 0 0 1 66-52"/><path d="M40-28A78 78 0 0 1-56-34"/></g><g fill="#43a35c"><path d="M-6-208l48 28-46 32z"/><path d="M92-74l-34 44-22-50z"/><path d="M-82-20l20-52 34 42z"/></g>`,
};
export const PROP_MOVES = ["still", "float", "spin", "pulse", "grow", "drive", "drop", "launch"];

function prop(p, k, c) {
  const art = PROPS[p.what];
  if (!art) throw new Error(`Unknown prop "${p.what}". Choose from: ${Object.keys(PROPS).join(", ")}`);
  const { t, d } = c, x = n((c.W * p.at) / 100), y = n(c.G - ((p.up ?? 0) / 100) * c.H), size = n(c.unit * (p.size ?? 1));
  const html = `<g transform="translate(${x} ${y}) scale(${size})"><g transform="translate(0 -100)"><g id="${k}"><g transform="translate(0 100)">${art}</g></g></g></g>`;
  const pop = to(k, { scale: 0, ...PIVOT }, { scale: 1, duration: 0.55, ease: "back.out(1.6)" }, t + (p.after ?? 0.2));
  const wait = (p.after ?? 0.2) + 0.6, rest = Math.max(0.4, d - wait);
  return { html, js: {
    still: () => pop,
    float: () => pop + loop(k, { y: 0 }, { y: -24 }, 0.95, t + wait, rest),
    spin: () => pop + to(k, { rotation: 0, ...PIVOT }, { rotation: 45 * rest, duration: n(rest), ease: "none" }, t + wait),
    pulse: () => pop + loop(k, { scale: 1, ...PIVOT }, { scale: 1.12, immediateRender: false }, 0.42, t + wait, rest),
    grow: () => to(k, { scale: 0.05, svgOrigin: "0 100" }, { scale: 1, duration: n(d * 0.7), ease: "power1.out" }, t),
    drive: () => to(k, { x: n((-x - 300) / size) }, { x: n((c.W - x + 300) / size), duration: n(d), ease: "none" }, t),
    drop: () => to(k, { y: n(-(y + 300) / size) }, { y: 0, duration: 0.9, ease: "bounce.out" }, t + (p.after ?? 0.2)),
    launch: () => loop(k, { x: -3 }, { x: 3 }, 0.05, t, Math.min(1, d * 0.3)) + to(k, { y: 0 }, { y: n(-(y + 500) / size), duration: n(d * 0.65), ease: "power2.in" }, t + Math.min(1, d * 0.3)),
  }[p.do ?? "still"]() };
}

// ---------- places ----------
const SKY = { day: ["#7cc8f5", "#e6f6ff"], sunset: ["#f2855e", "#ffdca3"], night: ["#0d1b3e", "#42548a"] };
const INDOOR = { classroom: ["#f7e6c4", "#c99a62"], lab: ["#dcebf3", "#9fb6c6"], home: ["#f6d9c4", "#b9835a"], hospital: ["#dff3ee", "#a9cfc6"], office: ["#e3e6f0", "#9aa3b8"], kitchen: ["#fdebb8", "#cf9a5b"], palace: ["#7c3d52", "#4c2234"] };
export const PLACES = ["meadow", "forest", "mountains", "farm", "city", "beach", "desert", "snow", "underwater", "space", "moon", ...Object.keys(INDOOR), "plain"];
export const TIMES = Object.keys(SKY);

function place(name, time, c) {
  const { W, H, G, id, t, d, unit, bg } = c, rnd = random(id + name);
  let html = "", js = "";
  const at = (what, x, y, s, extra = "") => `<g transform="translate(${n(x)} ${n(y)}) scale(${n(s)})" ${extra}>${PROPS[what]}</g>`;
  const fillSky = ([a, b]) => { html += `<defs><linearGradient id="${id}-sky" x2="0" y2="1"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs><rect width="${W}" height="${H}" fill="url(#${id}-sky)"/>`; };
  const ground = (color, edge) => { html += `<rect y="${G - 34}" width="${W}" height="${H - G + 34}" fill="${color}"/><rect y="${G - 34}" width="${W}" height="14" fill="${edge}"/>`; };
  const hills = (color, height, y = G) => {
    let path = `M-20 ${H}V${y}`; const k = 4, w = (W + 40) / k;
    for (let i = 0; i < k; i++) path += `q${n(w / 2)} ${n(-height * (0.6 + rnd()) * 1.6)} ${n(w)} 0`;
    html += `<path d="${path}V${H}z" fill="${color}"/>`;
  };
  const stars = (count, bottom) => {
    for (let b = 0; b < 3; b++) {
      html += `<g id="${id}-stars${b}" fill="#fff">` + Array.from({ length: count / 3 }, () => `<circle cx="${n(rnd() * W)}" cy="${n(rnd() * bottom)}" r="${n(1.5 + rnd() * 3)}"/>`).join("") + "</g>";
      js += loop(`${id}-stars${b}`, { opacity: 0.35 }, { opacity: 1 }, 0.7 + b * 0.35, t, d);
    }
  };
  const outdoors = () => {
    fillSky(SKY[time]);
    // A scene with its own sun or moon does not get a second one in the sky.
    if (time === "night") { stars(60, G * 0.7); if (!c.has("moon")) html += at("moon", W * 0.84, H * 0.26, 0.7 * unit); }
    else if (!c.has("sun")) { html += `<g transform="translate(${W * 0.86} ${H * 0.17})"><g id="${id}-sunny"><g transform="scale(${n(0.62 * unit)}) translate(0 100)">${PROPS.sun}</g></g></g>`; js += to(`${id}-sunny`, { rotation: 0, ...PIVOT }, { rotation: d * 7, duration: d, ease: "none" }, t); }
    [0, 1, 2].forEach((i) => {
      html += `<g id="${id}-cloud${i}" opacity="${time === "night" ? 0.25 : 0.9}">${at("cloud", W * (0.12 + i * 0.3 + rnd() * 0.06), H * (0.16 + rnd() * 0.12), unit * (0.65 + rnd() * 0.6))}</g>`;
      js += to(`${id}-cloud${i}`, { x: -30 }, { x: n(-30 + d * (13 + i * 7)), duration: d, ease: "none" }, t);
    });
  };
  if (INDOOR[name]) {
    const [wall, floor] = INDOOR[name];
    html += `<rect width="${W}" height="${H}" fill="${wall}"/>`;
    ground(floor, "#00000022");
    const cx = W / 2, top = G - (H > W ? 900 : 560) * unit, frame = (x, y, w, h, fill, line) => `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" rx="10" fill="${fill}" stroke="${line}" stroke-width="16"/>`;
    const windowAt = (x) => {
      html += frame(x, top, 250 * unit, 280 * unit, SKY[time][0], "#fff");
      html += `<path d="M${n(x + 125 * unit)} ${n(top)}v${n(280 * unit)}M${n(x)} ${n(top + 140 * unit)}h${n(250 * unit)}" stroke="#fff" stroke-width="10"/>`;
    };
    if (name === "classroom") {
      html += frame(cx - 330 * unit, top, 660 * unit, 310 * unit, "#2f5d50", "#9c6b3f") + `<g stroke="#e9f2ec" stroke-width="7" stroke-linecap="round" fill="none"><path id="${id}-chalk" pathLength="100" stroke-dasharray="100 120" d="M${n(cx - 260 * unit)} ${n(top + 80 * unit)}h${n(300 * unit)}M${n(cx - 260 * unit)} ${n(top + 150 * unit)}h${n(420 * unit)}M${n(cx - 260 * unit)} ${n(top + 220 * unit)}h${n(200 * unit)}"/></g>`;
      js += to(`${id}-chalk`, { strokeDashoffset: 110 }, { strokeDashoffset: 0, duration: n(Math.min(4, d * 0.8)), ease: "none" }, t);
    } else if (name === "lab") {
      html += `<rect y="${n(G - 260 * unit)}" width="${W}" height="${n(26 * unit)}" fill="#7f97a8"/>` + [0.14, 0.34, 0.62, 0.86].map((x, i) => at(["flask", "atom", "flask", "gear"][i], W * x, G - 262 * unit, unit * 0.62)).join("");
      windowAt(cx - 125 * unit);
    } else if (name === "palace") {
      html += [0.1, 0.3, 0.7, 0.9].map((x) => `<rect x="${n(W * x - 34 * unit)}" y="0" width="${n(68 * unit)}" height="${G - 34}" fill="#c99a4b"/>`).join("") + `<path d="M${cx - 160 * unit} ${H}L${cx - 70 * unit} ${G - 34}h${140 * unit}L${cx + 160 * unit} ${H}z" fill="#b3263b"/>`;
    } else {
      windowAt(W * 0.1); windowAt(W * 0.9 - 250 * unit);
      const middle = { home: ["book", "clock"], hospital: ["heart", "medicine"], office: ["chart", "clock"], kitchen: ["food", "clock"] }[name];
      html += `<rect x="${n(cx - 200 * unit)}" y="${n(top + 210 * unit)}" width="${n(400 * unit)}" height="${n(20 * unit)}" fill="#00000033"/>` + middle.map((m, i) => at(m, cx + (i ? 100 : -100) * unit, top + 210 * unit, unit * 0.6)).join("");
    }
  } else if (name === "space" || name === "moon") {
    fillSky(["#070b1f", "#232a5c"]); stars(120, H);
    html += `<g transform="translate(${n(W * 0.83)} ${n(H * 0.27)})"><g id="${id}-far">${at(name === "moon" ? "earth" : "planet", 0, 100 * unit, unit)}</g></g>`;
    js += loop(`${id}-far`, { y: 0 }, { y: -18 }, 2, t, d);
    if (name === "moon") { hills("#8d90a3", 40, G - 20); ground("#a8abba", "#c3c6d2"); html += Array.from({ length: 9 }, () => `<ellipse cx="${n(rnd() * W)}" cy="${n(G + 30 + rnd() * (H - G - 40))}" rx="${n(30 + rnd() * 60)}" ry="${n(9 + rnd() * 12)}" fill="#8d90a3"/>`).join(""); }
  } else if (name === "underwater") {
    fillSky(["#2a9fd0", "#0b3d68"]); ground("#d8bd84", "#c5a768");
    [0.1, 0.27, 0.74, 0.92].forEach((x, i) => { html += `<g transform="translate(${n(W * x)} ${G - 20})"><path id="${id}-weed${i}" d="M0 0q-34-60 0-120t0-${n(110 + rnd() * 90)}" fill="none" stroke="#2f9468" stroke-width="${n(22 * unit)}" stroke-linecap="round"/></g>`; js += loop(`${id}-weed${i}`, { rotation: -6, ...PIVOT }, { rotation: 7 }, 1.1 + i * 0.2, t, d); });
    for (let i = 0; i < 9; i++) { html += `<circle id="${id}-bub${i}" cx="${n(rnd() * W)}" cy="${n(G - 20 - rnd() * 200)}" r="${n(7 + rnd() * 14)}" fill="#fff" opacity=".35"/>`; js += to(`${id}-bub${i}`, { y: 0 }, { y: n(-H * (0.4 + rnd() * 0.5)), duration: d, ease: "none" }, t); }
    [0, 1, 2].forEach((i) => { const y = H * (0.2 + i * 0.13); html += `<g id="${id}-fish${i}"><g transform="translate(${n(W * (0.2 + i * 0.25))} ${n(y)}) scale(${n(unit * (0.6 + i * 0.15))})" fill="${["#ff9f1c", "#ffd95a", "#ff6b6b"][i]}"><ellipse rx="54" ry="30"/><path d="M-44 0l-44-32v64z"/><circle cx="30" cy="-6" r="6" fill="#1d1b26"/></g></g>`; js += to(`${id}-fish${i}`, { x: -W * 0.2 }, { x: W * 0.3, duration: d, ease: "none" }, t); });
  } else if (name === "plain") {
    html += `<rect width="${W}" height="${H}" fill="${bg}"/>`;
    [0, 1, 2, 3].forEach((i) => { html += `<circle id="${id}-dot${i}" cx="${n(W * (0.1 + i * 0.27))}" cy="${n(H * (0.15 + rnd() * 0.45))}" r="${n(80 + rnd() * 150)}" fill="#fff" opacity=".06"/>`; js += loop(`${id}-dot${i}`, { y: 0 }, { y: -46 }, 1.6 + i * 0.3, t, d); });
  } else {
    outdoors();
    if (name === "meadow") { hills("#8fce82", 130); hills("#74bd6c", 70); ground("#5aa856", "#6fbd68"); html += Array.from({ length: 16 }, () => `<circle cx="${n(rnd() * W)}" cy="${n(G + 24 + rnd() * (H - G - 40))}" r="${n(5 + rnd() * 5)}" fill="${["#fff", "#ffd95a", "#ff9fb0"][Math.floor(rnd() * 3)]}"/>`).join(""); }
    if (name === "forest") { hills("#6dab73", 110); for (const x of [0.04, 0.17, 0.3, 0.43, 0.57, 0.7, 0.83, 0.96]) html += at("tree", W * x, G - 26, unit * (1.1 + rnd() * 0.7)); ground("#4b8a4c", "#5f9f5c"); }
    if (name === "mountains") { const peaks = [[0.2, 1], [0.48, 1.3], [0.78, 1.05]]; html += peaks.map(([x, s]) => { const h = G * 0.52 * s, w = W * 0.27 * s, px = W * x, y = G - h; return `<path d="M${n(px - w)} ${G}L${n(px)} ${n(y)} ${n(px + w)} ${G}z" fill="#7d8db0"/><path d="M${n(px - w * 0.24)} ${n(y + h * 0.24)}L${n(px)} ${n(y)} ${n(px + w * 0.24)} ${n(y + h * 0.24)}l${n(-w * 0.12)} ${n(-h * 0.05)}-${n(w * 0.12)} ${n(h * 0.09)}-${n(w * 0.12)} ${n(-h * 0.09)}z" fill="#fff"/>`; }).join(""); hills("#74a878", 60); ground("#5d9660", "#74ab74"); }
    if (name === "farm") { hills("#a9cf78", 90); html += at("house", W * 0.14, G - 26, unit * 1.2); ground("#a8783f", "#83b557"); for (let y = G + 20; y < H; y += 50) html += `<path d="M0 ${y}H${W}" stroke="#8a5f30" stroke-width="12"/>`; }
    if (name === "city") { for (let x = -40; x < W + 60; x += 170 * unit) { const h = (240 + rnd() * 360) * unit, w = 150 * unit; html += `<rect x="${n(x)}" y="${n(G - h - 30)}" width="${n(w)}" height="${n(h)}" fill="${["#7f93b8", "#93a5c4", "#6d81a8"][Math.floor(rnd() * 3)]}"/>`; for (let y = G - h; y < G - 90; y += 62 * unit) for (const dx of [0.18, 0.44, 0.7]) html += `<rect x="${n(x + w * dx)}" y="${n(y)}" width="${n(w * 0.14)}" height="${n(28 * unit)}" fill="${rnd() > 0.45 ? "#ffe59a" : "#51648a"}"/>`; } ground("#59606f", "#c5cad4"); html += `<path d="M0 ${n(G + (H - G) * 0.55)}H${W}" stroke="#f4d35e" stroke-width="9" stroke-dasharray="70 50"/>`; }
    if (name === "beach") { html += `<rect y="${n(G - 190 * unit)}" width="${W}" height="${n(200 * unit)}" fill="#2f9bd0"/>`; [0, 1].forEach((i) => { html += `<path id="${id}-wave${i}" d="M-120 ${n(G - (120 - i * 60) * unit)}${"q40-24 80 0t80 0".repeat(Math.ceil((W + 240) / 160))}" fill="none" stroke="#fff" stroke-width="8" opacity=".6"/>`; js += loop(`${id}-wave${i}`, { x: -36 }, { x: 36 }, 1.3 + i * 0.4, t, d); }); ground("#f2d799", "#fff3cf"); }
    if (name === "desert") { hills("#e2b066", 100); ground("#eec27a", "#f6d596"); }
    if (name === "snow") { hills("#d7e8f5", 120); ground("#f4faff", "#fff"); for (let i = 0; i < 26; i++) { const y = -40 - rnd() * 300; html += `<circle id="${id}-snow${i}" cx="${n(rnd() * W)}" cy="${n(y)}" r="${n(4 + rnd() * 6)}" fill="#fff"/>`; js += to(`${id}-snow${i}`, { y: 0 }, { y: n(H * (0.6 + rnd() * 0.8)), duration: d, ease: "none" }, t); } }
  }
  // Tall films have a deep foreground, so give it something to look at.
  if (H > W && name !== "plain") {
    const low = G + (H - G) * 0.62;
    if (INDOOR[name]) {
      if (name !== "palace") html += `<ellipse cx="${W / 2}" cy="${n(low)}" rx="${n(W * 0.44)}" ry="150" fill="#fff" opacity=".28"/><ellipse cx="${W / 2}" cy="${n(low)}" rx="${n(W * 0.36)}" ry="112" fill="none" stroke="#fff" stroke-width="10" opacity=".45"/>`;
    } else if (["meadow", "forest", "mountains", "farm"].includes(name)) html += [0.1, 0.36, 0.64, 0.9].map((x, i) => at(i % 2 ? "plant" : "tree", W * x, H - 40 + (i % 2) * 20, i % 2 ? 1.5 : 1.25)).join("");
    else if (name !== "space") html += Array.from({ length: 10 }, () => `<ellipse cx="${n(rnd() * W)}" cy="${n(G + 160 + rnd() * (H - G - 200))}" rx="${n(40 + rnd() * 90)}" ry="${n(10 + rnd() * 16)}" fill="#fff" opacity=".18"/>`).join("");
    html += `<defs><linearGradient id="${id}-deep" x2="0" y2="1"><stop stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".32"/></linearGradient></defs><rect y="${G}" width="${W}" height="${H - G}" fill="url(#${id}-deep)"/>`;
  }
  return { html, js };
}

// Cards get drifting circles, plus up to two drawings beside the words.
export function backdrop(s, t, d, W, H, palette) {
  const tall = H > W, unit = (Math.min(W, H) / 1080) * (tall ? 0.95 : 1.25), c = { W, H, G: H, id: `${s.id}-bg`, t, d, unit, bg: palette.bg };
  const spots = tall ? [[24, 14], [60, 14]] : s.type === "bullets" ? [[82, 26], [82, 63]] : [[12, 84], [88, 84]];
  const all = [place("plain", "day", c), ...(s.type === "steps" ? [] : s.art ?? []).map((what, i) => prop({ what, at: spots[i][0], up: 100 - spots[i][1] - (tall ? 0 : 9), do: "float", after: 0.5 + i * 0.4 }, `${s.id}-art${i}`, c))];
  return { html: `<svg class="full" viewBox="0 0 ${W} ${H}" aria-hidden="true" data-layout-ignore>${all.map((x) => x.html).join("")}</svg>`, js: all.map((x) => x.js).join("") };
}

export function story(s, t, d, W, H, palette) {
  const tall = H > W, unit = (Math.min(W, H) / 1080) * (tall ? 1.5 : 1.15);
  const c = { W, H, G: Math.round(H * (tall ? 0.585 : W === H ? 0.74 : 0.78)), id: s.id, t, d, unit, bg: palette.bg, has: (what) => s.props.some((p) => p.what === what) };
  const back = place(s.place, s.time, tall ? { ...c, unit: 1.05 } : c);
  const things = s.props.map((p, i) => prop(p, `${s.id}-p${i}`, c));
  const people = s.actors.map((a, i) => actor(a, `${s.id}-a${i}`, c));
  const all = [back, ...things, ...people];
  // A slow camera push keeps even quiet scenes alive.
  return {
    html: `<svg class="full" viewBox="0 0 ${W} ${H}" aria-hidden="true" data-layout-ignore><g id="${s.id}-cam">${all.map((x) => x.html).join("")}</g></svg>`,
    js: to(`${s.id}-cam`, { scale: 1, svgOrigin: `${W / 2} ${c.G}` }, { scale: 1.05, duration: d, ease: "none" }, t) + all.map((x) => x.js).join(""),
  };
}
