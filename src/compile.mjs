import { copyFileSync, existsSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { backdrop, story } from "./library.mjs";
import { asset } from "./paths.mjs";

export const SIZE = { "16:9": [1920, 1080], "9:16": [1080, 1920], "1:1": [1080, 1080] };
const DEFAULT_SECONDS = 4;
const TAIL = 0.6; // breathing room after each line of narration

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const n = (x) => Number(x.toFixed(3));

// A scene lasts as long as its narration, unless the plan asks to hold it longer.
export const sceneSeconds = (s, voice) => n(Math.max(voice ? voice.seconds + TAIL : 0, s.seconds ?? (voice ? 0 : DEFAULT_SECONDS)));

// Splits narration into short caption lines and times them by length.
export function captionLines(text, seconds) {
  const lines = [];
  // Each sentence is cut into lines of even length, so no word is left alone on screen.
  for (const sentence of text.trim().replace(/\s+/g, " ").split(/(?<=[.!?।]["\u2019\u201d]?)(?<!\b(?:Mr|Mrs|Ms|Dr|St|vs)\.) /)) {
    const count = Math.ceil(sentence.length / 38), goal = sentence.length / count, first = lines.length;
    for (const w of sentence.split(" ")) {
      const last = lines.length > first ? lines.at(-1) : undefined;
      const full = last && last.length + w.length + 1 > 42, enough = last && lines.length - first < count && last.length + w.length / 2 > goal;
      if (!last || full || enough) lines.push(w); else lines[lines.length - 1] = `${last} ${w}`;
    }
  }
  const total = lines.reduce((sum, l) => sum + l.length, 0);
  let at = 0;
  return lines.map((text) => {
    const len = (text.length / total) * seconds;
    const line = { text, at, len };
    at += len;
    return line;
  });
}

// Each builder returns markup plus GSAP calls. `t` is the scene's start time.
const builders = {
  title: (s, t) => ({
    html: `<div class="center"><h1 id="${s.id}-h">${esc(s.heading)}</h1><div class="rule" id="${s.id}-r"></div>${s.sub ? `<p class="sub" id="${s.id}-p">${esc(s.sub)}</p>` : ""}</div>`,
    js: `${t === 0 ? "" : `rise("#${s.id}-h",${t});`}tl.fromTo("#${s.id}-r",{scaleX:0},{scaleX:1,duration:.7,ease:"expo.out"},${n(t + 0.5)});${s.sub ? `rise("#${s.id}-p",${t + 0.7});` : ""}`,
  }),
  image: (s, t, d) => {
    const [from, to] = { in: ["scale:1.02", "scale:1.14"], out: ["scale:1.14", "scale:1.02"],
      left: ["scale:1.14,xPercent:4", "scale:1.14,xPercent:-4"], right: ["scale:1.14,xPercent:-4", "scale:1.14,xPercent:4"] }[s.move];
    return {
      html: `<img class="full" id="${s.id}-i" src="assets/${esc(s.image.replace(/^assets\//, ""))}" alt="">${s.heading ? `<h2 class="lower" id="${s.id}-h">${esc(s.heading)}</h2>` : ""}`,
      js: `tl.fromTo("#${s.id}-i",{${from}},{${to},duration:${d},ease:"none"},${t});${s.heading ? `rise("#${s.id}-h",${t + 0.4});` : ""}`,
    };
  },
  bullets: (s, t, d) => ({
    html: `<div class="page"><h2 id="${s.id}-h">${esc(s.heading)}</h2><ul>${s.items.map((x, i) => `<li id="${s.id}-${i}">${esc(x)}</li>`).join("")}</ul></div>`,
    js: `rise("#${s.id}-h",${t});` + s.items.map((_, i) => `rise("#${s.id}-${i}",${n(t + 0.8 + (i * (d - 1.8)) / s.items.length)});`).join(""),
  }),
  steps: (s, t, d) => ({
    html: `<div class="page"><h2 id="${s.id}-h">${esc(s.heading)}</h2><div class="steps">${s.items.map((x, i) => `${i ? `<div class="link" id="${s.id}-l${i}"></div>` : ""}<div class="step" id="${s.id}-${i}">${esc(x)}</div>`).join("")}</div></div>`,
    js: `rise("#${s.id}-h",${t});` + s.items.map((_, i) => {
      const at = n(t + 0.8 + (i * (d - 1.8)) / s.items.length);
      return `${i ? `tl.fromTo("#${s.id}-l${i}",{scale:0},{scale:1,duration:.35,ease:"power2.out"},${n(at - 0.3)});` : ""}pop("#${s.id}-${i}",${at});`;
    }).join(""),
  }),
  stat: (s, t) => ({
    html: `<div class="center"><div class="stat" id="${s.id}-v">${esc(s.prefix + s.value.toLocaleString("en-US") + s.suffix)}</div><p class="sub" id="${s.id}-p">${esc(s.label)}</p></div>`,
    js: `count("#${s.id}-v",${JSON.stringify([s.value, s.prefix, s.suffix]).replace(/</g, "\\u003c")},${n(t + 0.2)});rise("#${s.id}-p",${t + 0.6});`,
  }),
};

// Recording marks for a shot seen through an action camera: corners, a blinking light, a clock and a battery.
function cameraMarks(s, t, d) {
  const id = `${s.id}-cam`, blink = Array.from({ length: Math.ceil(d / 0.5) }, (_, i) => `tl.set("#${id}-r",{opacity:${i % 2 ? 0.15 : 1}},${n(t + i * 0.5)});`).join("");
  return { html: `<div id="${id}" class="clip scene marks" data-start="${t}" data-duration="${d}" data-track-index="7"><i></i><i></i><i></i><i></i><p><b id="${id}-r"></b>REC</p><p class="clock" id="${id}-t">00:00:00</p><div class="cell"><em></em></div></div>`,
    js: `${blink}clock("#${id}-t",${t},${d});` };
}

// The thumbnail comes from the first scene with a picture or characters in it.
function coverAt(timeline) {
  const s = timeline.find((s) => ["image", "story", "drawn", "clip"].includes(s.type)) ?? timeline[0];
  return n(s.start + s.seconds * 0.6);
}

export function compile(dir, video, voices, extra = {}) {
  const [w, h] = SIZE[video.format];
  const portrait = h > w; // portrait insets keep text clear of the Shorts, Reels and TikTok buttons
  const { bg, ink, accent } = video.palette;
  const { depth = {}, music = video.music, sound } = extra;
  for (const c of [bg, ink, accent]) if (!/^#[0-9a-f]{6}$/i.test(c)) throw new Error(`Palette colours must look like #14213d, got ${c}`);

  let t = 0;
  const html = [], js = [], audio = [], timeline = [], subtitles = [];
  const swing = { none: 0, soft: 3, swift: 11 }[video.cuts];
  for (const [i, s] of video.scenes.entries()) {
    if (s.type === "image") asset(dir, s.image);
    if (s.type === "clip") asset(dir, s.video);
    const voice = voices[s.id];
    const d = sceneSeconds(s, voice);
    // Every scene leaves to the left and the next arrives from the right, both cut in mid-movement, so the film never stops.
    const handOver = (id) => (swing ? `${i ? `arrive("${id}",${t});` : ""}${i < video.scenes.length - 1 ? `depart("${id}",${n(t + d - 0.3)});` : ""}` : "");
    const film = s.type === "clip" ? s.video.replace(/^assets\//, "") : depth[s.id];
    if (s.type === "drawn") {
      const file = `compositions/${s.id}.html`;
      if (!existsSync(join(dir, file))) throw new Error(`Scene ${s.id} is drawn, so write projects/<project>/${file} first`);
      html.push(`<div id="${s.id}" data-composition-id="${s.id}" data-composition-src="${file}" data-start="${t}" data-duration="${d}" data-track-index="1" data-width="${w}" data-height="${h}"></div>`);
      js.push(handOver(`#${s.id}`));
    } else if (film) {
      // A timed <video> must sit directly on the stage, or the wrong frames are shown.
      html.push(`<video id="${s.id}" class="clip full" src="assets/${esc(film)}" muted playsinline data-start="${t}" data-duration="${d}" data-track-index="1"></video>`);
      if (s.heading) {
        html.push(`<div id="${s.id}-top" class="clip scene" data-start="${t}" data-duration="${d}" data-track-index="2"><h2 class="lower" id="${s.id}-h">${esc(s.heading)}</h2></div>`);
        js.push(`rise("#${s.id}-h",${n(t + 0.4)});`);
      }
      if (s.overlay === "camera") { const marks = cameraMarks(s, t, d); html.push(marks.html); js.push(marks.js); }
    } else {
      const part = s.type === "story" ? story(s, t, d, w, h, video.palette) : builders[s.type](s, t, d);
      if (["title", "bullets", "steps", "stat"].includes(s.type)) {
        const back = backdrop(s, t, d, w, h, video.palette);
        part.html = back.html + part.html;
        part.js += back.js;
      }
      if (s.type === "story" && s.heading) {
        part.html += `<h2 class="lower" id="${s.id}-h">${esc(s.heading)}</h2>`;
        part.js += `rise("#${s.id}-h",${n(t + 0.4)});`;
      }
      html.push(`<section id="${s.id}" class="clip scene" data-start="${t}" data-duration="${d}" data-track-index="1"><div class="fill" id="${s.id}-in">${part.html}</div></section>`);
      // The opening scene is on screen from frame 0, because players use that frame as the thumbnail.
      js.push(part.js + handOver(`#${s.id}-in`));
    }
    if (voice) {
      for (const c of captionLines(s.narration, voice.seconds)) subtitles.push({ text: c.text, start: n(t + 0.2 + c.at), end: n(t + 0.2 + c.at + c.len) });
      audio.push(`<audio id="voice-${s.id}" src="assets/${voice.file}" data-start="${n(t + 0.2)}" data-duration="${n(voice.seconds)}" data-track-index="4"></audio>`);
      if (video.captions) captionLines(s.narration, voice.seconds).forEach((c, i) => {
        const begin = t + 0.2 + c.at, id = `cap-${s.id}-${i}`;
        let words = esc(c.text);
        if (video.captionStyle === "highlight") {
          let done = 0;
          words = c.text.split(" ").map((word, k) => {
            const from = begin + (done / c.text.length) * c.len;
            done += word.length + 1;
            const until = begin + Math.min(1, done / c.text.length) * c.len;
            js.push(`tl.set("#${id}-${k}",{color:"${accent}"},${n(from)});tl.set("#${id}-${k}",{color:"${ink}"},${n(until)});`);
            return `<b id="${id}-${k}">${esc(word)}</b>`;
          }).join(" ");
        }
        html.push(`<div class="clip caption" id="${id}" data-start="${n(begin)}" data-duration="${n(c.len)}" data-track-index="3" data-track-kind="captions"><span>${words}</span></div>`);
      });
    }
    timeline.push({ id: s.id, type: s.type, start: t, seconds: d });
    t = n(t + d);
  }
  if (music) {
    asset(dir, music);
    audio.push(`<audio id="music" src="assets/${esc(music)}" data-start="0" data-duration="${t}" data-volume="${Object.keys(voices).length ? (extra.ducked ? 0.22 : 0.12) : 0.35}" data-track-index="5"></audio>`);
  }

  if (sound) audio.push(`<audio id="sound" src="assets/${sound}" data-start="0" data-duration="${t}" data-volume="${Object.keys(voices).length ? 0.22 : 0.45}" data-track-index="6"></audio>`);

  copyFileSync(createRequire(import.meta.url).resolve("gsap/dist/gsap.min.js"), join(dir, "assets", "gsap.min.js"));
  const u = Math.min(w, h) / 1080;
  writeFileSync(join(dir, "index.html"), `<!doctype html>
<html lang="${esc(video.lang)}"><head><meta charset="UTF-8"><title>${esc(video.title)}</title>
<meta name="viewport" content="width=${w}, height=${h}">
<script src="assets/gsap.min.js"></script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:${w}px;height:${h}px;overflow:hidden;background:${bg}}
#root{position:relative;width:${w}px;height:${h}px;overflow:hidden;background:${bg};color:${ink};font-family:Outfit,sans-serif}
.scene,.fill,.full{position:absolute;inset:0;width:100%;height:100%}
.full{object-fit:cover}
.center,.page{position:absolute;inset:${portrait ? "15% 18% 44% 11.2%" : "9% 9% 19%"};display:flex;flex-direction:column;justify-content:center;gap:${36 * u}px}
.center{align-items:center;text-align:center}
h1{font-size:${(portrait ? 104 : 132) * u}px;line-height:1.05;font-weight:700;letter-spacing:-.02em}
h2{font-size:${72 * u}px;line-height:1.1;font-weight:700}
.sub{font-size:${44 * u}px;line-height:1.35}
.rule{width:${220 * u}px;height:${10 * u}px;background:${accent}}
ul{list-style:none;display:flex;flex-direction:column;gap:${28 * u}px}
li{font-size:${48 * u}px;line-height:1.3;padding-left:${44 * u}px;border-left:${8 * u}px solid ${accent}}
.steps{display:flex;flex-direction:${portrait ? "column" : "row"};align-items:center;justify-content:space-between}
.step{flex:1;width:${portrait ? "100%" : "auto"};min-height:${(portrait ? 110 : 200) * u}px;display:flex;align-items:center;justify-content:center;text-align:center;padding:${28 * u}px;font-size:${38 * u}px;line-height:1.25;border:${5 * u}px solid ${accent};border-radius:${18 * u}px}
.link{flex:none;width:${(portrait ? 8 : 56) * u}px;height:${(portrait ? 56 : 8) * u}px;background:${accent}}
.stat{font-size:${240 * u}px;line-height:1;font-weight:700;color:${accent};font-variant-numeric:tabular-nums}
.lower{position:absolute;left:${portrait ? 11.2 : 7}%;top:${portrait ? 15.2 : 8}%;width:fit-content;max-width:${portrait ? 70 : 86}%;background:${bg};padding:${18 * u}px ${30 * u}px}
.caption{position:absolute;${portrait ? "left:11.2%;right:28%;bottom:35.5%" : "left:8%;right:8%;bottom:6%"};text-align:center;text-wrap:balance;font-size:${44 * u}px;line-height:1.3;font-weight:600}
.marks i{position:absolute;width:${64 * u}px;height:${64 * u}px;border:0 solid #fffc}
.marks i:nth-of-type(1){left:6%;top:${portrait ? 9 : 7}%;border-width:${5 * u}px 0 0 ${5 * u}px}
.marks i:nth-of-type(2){right:6%;top:${portrait ? 9 : 7}%;border-width:${5 * u}px ${5 * u}px 0 0}
.marks i:nth-of-type(3){left:6%;bottom:${portrait ? 14 : 7}%;border-width:0 0 ${5 * u}px ${5 * u}px}
.marks i:nth-of-type(4){right:6%;bottom:${portrait ? 14 : 7}%;border-width:0 ${5 * u}px ${5 * u}px 0}
.marks p{position:absolute;left:10%;top:${portrait ? 10.6 : 10.5}%;font-size:${36 * u}px;font-weight:600;color:#fff;letter-spacing:.06em;text-shadow:0 0 ${8 * u}px #0009}
.marks p b{display:inline-block;width:${24 * u}px;height:${24 * u}px;margin-right:${14 * u}px;border-radius:50%;background:#ff2d2d}
.marks .clock{left:auto;right:${portrait ? 19 : 15}%;font-variant-numeric:tabular-nums}
.marks .cell{position:absolute;right:10%;top:${portrait ? 10.8 : 10.9}%;width:${62 * u}px;height:${30 * u}px;padding:${4 * u}px;border:${4 * u}px solid #fff;border-radius:${7 * u}px}
.marks .cell em{display:block;width:72%;height:100%;background:#fff}
.caption b{font-weight:inherit}
.caption span{background:${bg};padding:${10 * u}px ${24 * u}px;border-radius:${10 * u}px}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="${t}" data-width="${w}" data-height="${h}" data-fps="${video.fps}">
${html.join("\n")}
${audio.join("\n")}
</div>
<script>
const tl=gsap.timeline({paused:true});
const rise=(el,at)=>tl.fromTo(el,{opacity:0,y:${48 * u}},{opacity:1,y:0,duration:.6,ease:"power3.out"},at);
const pop=(el,at)=>tl.fromTo(el,{opacity:0,scale:.85},{opacity:1,scale:1,duration:.5,ease:"back.out(1.6)"},at);
const arrive=(el,at)=>tl.fromTo(el,{xPercent:${swing},scale:${1 + swing * 0.021}},{xPercent:0,scale:1,duration:.45,ease:"power4.out"},at);
const depart=(el,at)=>tl.fromTo(el,{xPercent:0,scale:1},{xPercent:${-swing},scale:${1 + swing * 0.021},duration:.3,ease:"power4.in",immediateRender:false},at);
const clock=(el,at,d)=>{const o={v:0},node=document.querySelector(el),two=(x)=>String(Math.floor(x)).padStart(2,"0");
tl.fromTo(o,{v:0},{v:d,duration:d,ease:"none",onUpdate(){const v=at+o.v;node.textContent=two(v/60)+":"+two(v%60)+":"+two(v%1*24)}},at)};
const count=(el,[to,pre,suf],at)=>{const o={v:0},node=document.querySelector(el),dp=(String(to).split(".")[1]||"").length;
tl.fromTo(o,{v:0},{v:to,duration:1.6,ease:"power2.out",onUpdate(){node.textContent=pre+o.v.toLocaleString("en-US",{minimumFractionDigits:dp,maximumFractionDigits:dp})+suf}},at)};
${js.join("\n")}
window.__timelines=window.__timelines||{};window.__timelines["main"]=tl;
</script></body></html>
`);
  writeFileSync(join(dir, "subtitles.json"), JSON.stringify({ subtitles, cover: coverAt(timeline), seconds: t }));
  return { seconds: t, width: w, height: h, timeline };
}
