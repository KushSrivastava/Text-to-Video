// Writes compositions/<id>.html for every shot: the 3D world, that shot and its timeline.
// Run: node projects/highway-race/source/make-scenes.mjs
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const here = (p) => new URL(p, import.meta.url), read = (p) => readFileSync(here(p), "utf8").replace(/\r/g, "");
const engine = read("race3d.js"), scenes = read("scenes.js");
const SECONDS = { cruise: 3.333, arrival: 4, duel: 3.333, circle: 3.333, drift: 6, exit: 3.333, flick: 3.333, sunset: 3.333 };

mkdirSync(here("../compositions/"), { recursive: true });
for (const [id, seconds] of Object.entries(SECONDS)) {
  const from = scenes.indexOf(`\n  ${id}(R) {`), to = scenes.indexOf("\n  },\n", from);
  if (from < 0 || to < 0) throw new Error(`Shot ${id} not found`);
  const shot = `const SHOT = {${scenes.slice(from, to)}\n  },\n};`;
  writeFileSync(here(`../compositions/${id}.html`), `<template>
  <style>
    #root { position: absolute; inset: 0; background: #2a2a63; overflow: hidden; }
    #${id}-art { position: absolute; inset: 0; width: 100%; height: 100%; }
  </style>
  <div id="root" data-composition-id="${id}" data-width="1920" data-height="1080">
    <svg id="${id}-art" viewBox="0 0 1920 1080"></svg>
  </div>
  <script>
${engine}
${shot}
    const draw = SHOT.${id}(makeRace("${id}", document.querySelector("#${id}-art")));
    let shown = -1;
    const now = { get t() { return Math.max(0, shown); }, set t(v) { if (v !== shown) { shown = v; draw(v); } } };
    now.t = 0;
    const tl = gsap.timeline({ paused: true });
    tl.fromTo(now, { t: 0 }, { t: ${seconds}, duration: ${seconds}, ease: "none" }, 0);
    window.__timelines["${id}"] = tl;
  </script>
</template>
`);
}
console.log("Wrote", Object.keys(SECONDS).length, "scenes");
