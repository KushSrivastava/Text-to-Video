import assert from "node:assert/strict";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, test } from "node:test";
import { spawn } from "node:child_process";
import { compile } from "../src/compile.mjs";
import { direct, pictureScenes } from "../src/director.mjs";
import { imagine, isIdea } from "../src/idea.mjs";
import { castNames, PLACES, PROPS } from "../src/library.mjs";
import { asset, projectDir, ROOT } from "../src/paths.mjs";
import { videoSchema } from "../src/schema.mjs";

const dir = projectDir("test-tmp");
after(() => rmSync(dir, { recursive: true, force: true }));
const plan = (scenes, more = {}) => videoSchema.parse({ title: "T", scenes, ...more });

test("scenes run back to back and narration sets their length", () => {
  const video = plan([
    { id: "a", type: "title", heading: "A", narration: "One two three." },
    { id: "b", type: "stat", value: 5, label: "B", seconds: 3 },
  ]);
  const r = compile(dir, video, { a: { file: "v.wav", seconds: 2 } });
  assert.deepEqual(r.timeline.map((s) => [s.start, s.seconds]), [[0, 2.6], [2.6, 3]]);
  assert.equal(r.seconds, 5.6);
});

test("text from the plan cannot inject markup", () => {
  compile(dir, plan([{ id: "a", type: "title", heading: "<script>x</script>" }]), {});
  assert.ok(!readFileSync(join(dir, "index.html"), "utf8").includes("<script>x"));
});

test("a drawn scene is used when its file exists", () => {
  mkdirSync(join(dir, "compositions"), { recursive: true });
  writeFileSync(join(dir, "compositions", "own.html"), "<template></template>");
  compile(dir, plan([{ id: "own", type: "drawn" }]), {});
  assert.ok(readFileSync(join(dir, "index.html"), "utf8").includes("compositions/own.html"));
});

test("scenes hand over in one direction, except at the two ends", () => {
  const three = ["a", "b", "c"].map((id) => ({ id, type: "title", heading: id }));
  compile(dir, plan(three), {});
  const html = readFileSync(join(dir, "index.html"), "utf8");
  assert.deepEqual([...html.matchAll(/(arrive|depart)\("#(\w)-in"/g)].map((m) => m[1] + m[2]), ["departa", "arriveb", "departb", "arrivec"]);
  compile(dir, plan(three, { cuts: "none" }), {});
  assert.ok(!/(arrive|depart)\("#/.test(readFileSync(join(dir, "index.html"), "utf8")));
});

test("bad plans and paths are refused", () => {
  assert.throws(() => plan([{ id: "a", type: "title", heading: "A" }, { id: "a", type: "title", heading: "B" }]), /duplicate/);
  assert.throws(() => asset(dir, "../../.env", false), /outside/);
  assert.throws(() => projectDir("../x"));
  assert.throws(() => compile(dir, plan([{ id: "a", type: "drawn" }]), {}), /compositions\/a\.html/);
});

test("every character, place and prop compiles in every shape", () => {
  const cast = castNames(), props = Object.keys(PROPS);
  for (const format of ["16:9", "9:16", "1:1"]) {
    const scenes = Array.from({ length: Math.max(cast.length, PLACES.length, props.length) }, (_, i) => ({ id: `s${i}`, type: "story",
      place: PLACES[i % PLACES.length], actors: [{ who: cast[i % cast.length], do: "walk" }], props: [{ what: props[i % props.length], do: "float" }] }));
    compile(dir, plan(scenes, { format }), {});
    const html = readFileSync(join(dir, "index.html"), "utf8");
    assert.ok(!/NaN|undefined|Infinity/.test(html), format);
    // Each animated id must exist, or that movement silently does nothing.
    const ids = new Set([...html.matchAll(/ id="([^"]+)"/g)].map((m) => m[1]));
    for (const [, id] of html.matchAll(/tl\.(?:fromTo|set)\("#([^" ]+)"/g)) assert.ok(ids.has(id), `${format}: ${id}`);
  }
  assert.throws(() => compile(dir, plan([{ id: "a", type: "story", actors: [{ who: "nobody" }] }]), {}), /Unknown character/);
});

test("plain text becomes a plan that keeps every word", () => {
  const text = "Why the sky is blue\nSunlight looks white. Dr. Rao says light bends 5.5 times more in 3 places.\n\nRemember:\n- Blue scatters most\n- Red scatters least";
  const v = direct({ text });
  assert.equal(v.title, "Why the sky is blue");
  const spoken = v.scenes.map((s) => s.narration).join(" ");
  for (const part of ["Dr. Rao", "5.5 times", "Remember", "Blue scatters most", "Red scatters least"]) assert.ok(spoken.includes(part), part);
  assert.ok(v.scenes.some((s) => s.type === "bullets"));
  assert.throws(() => direct({ text: "  " }), /Write some text/);
});

test("every picture is used, and named ones go to the matching scene", () => {
  const v = direct({ text: "The forest was quiet and dark that night. Then a small rabbit came out to look for food. The moon was bright above the tall hills.", images: ["a.png", "rabbit-1.png", "b.png", "c.png", "d.png"] });
  assert.equal(v.scenes.filter((s) => s.type === "image").length, 5);
  assert.match(v.scenes.find((s) => s.image === "rabbit-1.png").narration, /rabbit/);
});

test("Hindi text gets a Hindi voice, and picture scenes never exceed what exists", () => {
  const v = direct({ text: "एक राजा था। वह जंगल गया।" });
  assert.equal(v.lang, "hi");
  assert.equal(v.voice, "hf_alpha");
  assert.ok(pictureScenes(v, 5).length <= 5);
});

test("the agent's tool server starts and lists its tools", async () => {
  const p = spawn(process.execPath, ["src/server.mjs"], { cwd: ROOT, stdio: ["pipe", "pipe", "inherit"] });
  const send = (m) => p.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...m })}\n`);
  let out = "";
  const names = await new Promise((ok, no) => {
    const timer = setTimeout(() => no(new Error("no answer")), 20_000);
    p.stdout.on("data", (d) => {
      out += d;
      for (const line of out.split("\n").slice(0, -1)) { const m = JSON.parse(line); if (m.id === 2) { clearTimeout(timer); ok(m.result.tools.map((t) => t.name)); } }
    });
    send({ id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "test", version: "1" } } });
    send({ method: "notifications/initialized" });
    send({ id: 2, method: "tools/list" });
  }).finally(() => p.kill());
  for (const t of ["plan_from_text", "list_library", "save_video_plan", "create_images", "images_status", "build_video", "start_render", "render_status", "cancel_render"]) assert.ok(names.includes(t), t);
});

test("a request is filmed as shots and never read aloud", () => {
  const text = "Make a cinematic video of a boy riding a bike in the middle of forest but in the mountains and recording a vlog with his go pro camera and the weather condition is rainy and he also faces a landslide.";
  assert.ok(isIdea(text));
  const v = imagine({ text, style: "storybook" }), all = v.shots.map((s) => s.show).join("\n");
  assert.equal(v.style, "cinematic"); // the words of the request win over the page's setting
  for (const part of ["young man riding a motorcycle", "first person view", "boulders and mud", "forest", "mountains", "heavy rain"]) assert.ok(all.includes(part), part);
  assert.ok(!/make a|video/i.test(all));
  assert.ok(v.shots.every((s) => s.effects.includes("rain")));
  const slide = v.shots.find((s) => s.show.includes("boulders and mud"));
  assert.deepEqual(slide.effects, ["rain", "dust", "rocks", "slide"]);
  assert.match(v.shots.at(-1).show, /standing in front of the rocks/); // the story ends after the event, not on it
  assert.deepEqual(v.shots.filter((s) => s.overlay === "camera").map((s) => /first person/.test(s.show)), [true]);
  assert.ok(v.shots.some((s) => s.effects.includes("lead")) && v.shots.some((s) => s.effects.includes("ride")));
  assert.equal(v.mood, "epic");
  assert.equal(imagine({ text: "Make a video of two puppies playing in a park" }).mood, "happy");
  const short = imagine({ text: "bike ride in rainy weather with a river on the right side.\nmake it a 5 sec video" });
  assert.equal(short.shots.length * short.seconds, 5);
  assert.ok(short.shots[0].show.includes("river"));
  assert.equal(imagine({ text: "Make a 5 second video of a cat", images: ["a.png"] }).seconds, 2.5);
  assert.throws(() => imagine({ text: "Make a video about how vaccines work" }), /cannot write scripts/);
  assert.throws(() => imagine({ text: "एक लड़के का वीडियो बनाओ" }), /English/);
  for (const e of JSON.parse(readFileSync(join(ROOT, "examples", "scripts.json"), "utf8"))) assert.ok(!isIdea(e.text), e.name);
  assert.ok(!isIdea("Make hay while the sun shines."));
});

test("dialogue gives each character a voice, and Shorts open on the action", () => {
  const v = direct({ format: "9:16", text: "Late home\nNarrator: It was a dark night outside.\nGirl: Grandpa, look at the moon!\nGrandpa: I see it, my dear.\nRemember: this is not a speaker." });
  assert.notEqual(v.scenes[0].type, "title");
  assert.equal(v.scenes[0].heading, "Late home");
  const [girl, grandpa] = v.scenes.filter((s) => s.voice);
  assert.notEqual(girl.voice, grandpa.voice);
  assert.ok(!girl.narration.includes("Girl:"));
  assert.deepEqual(grandpa.actors.map((a) => [a.who, a.do]), [["girl", "idle"], ["grandpa", "talk"]]);
  assert.equal(v.scenes.at(-1).narration, "Remember: this is not a speaker.");
});
