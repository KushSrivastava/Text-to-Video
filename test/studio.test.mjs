import assert from "node:assert/strict";
import { readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { after, test } from "node:test";
import { spawn } from "node:child_process";
import { compile } from "../src/compile.mjs";
import { direct, pictureScenes } from "../src/director.mjs";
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
  for (const t of ["plan_from_text", "list_library", "save_video_plan", "build_video", "start_render", "render_status", "cancel_render"]) assert.ok(names.includes(t), t);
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
