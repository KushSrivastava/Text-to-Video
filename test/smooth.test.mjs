// Turns, errors, direct joining, reuse and the free writer. Nothing here needs a model or the internet.
import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { after, test } from "node:test";
import { compile } from "../src/compile.mjs";
import { alive, explain, readJson, saveJson, turn, until } from "../src/jobs.mjs";
import { joinable, keepFilm, stills } from "../src/join.mjs";
import { wavSeconds } from "../src/media.mjs";
import { openProject, projectDir, ROOT } from "../src/paths.mjs";
import { cancelRender, outputFile, renderStatus, startRender } from "../src/render.mjs";
import { videoSchema } from "../src/schema.mjs";
import { clean, isFree, toEnglish, write, writers } from "../src/writer.mjs";

const name = "test-smooth", dir = projectDir(name), lock = join(dir, "turn.json");
after(() => { rmSync(dir, { recursive: true, force: true }); rmSync(outputFile(dir, "draft"), { force: true }); });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const ff = (...args) => execFileSync("ffmpeg", ["-y", "-v", "error", ...args]);

test("heavy steps take turns, in one program and between programs", async () => {
  const order = [], step = (n, ms) => turn(n, async () => { order.push(`+${n}`); await pause(ms); order.push(`-${n}`); }, { lock, look: 20 });
  await Promise.all([step("a", 60), step("b", 10), step("c", 10)]);
  for (let i = 0; i < 6; i += 2) assert.equal(order[i].slice(1), order[i + 1].slice(1)); // nobody starts before the other ends
  // Another program holds the turn. We wait for it, and we say so.
  const other = spawn(process.execPath, ["--input-type=module", "-e", `const { turn } = await import(${JSON.stringify(new URL("../src/jobs.mjs", import.meta.url).href)}); await turn("the other film", async () => { console.log("on"); await new Promise((r) => setTimeout(r, 700)); console.log("off " + Date.now()); }, { lock: ${JSON.stringify(lock)} });`]);
  let said = "", seen = "", back = false;
  other.stdout.on("data", (d) => { said += d; });
  while (!said.includes("on")) await pause(20);
  await turn("mine", async () => { assert.ok(Date.now() >= Number(/off (\d+)/.exec(said)?.[1] ?? Infinity)); }, { lock, look: 40, waiting: (label) => { seen = label; }, resumed: () => { back = true; } });
  assert.deepEqual([seen, back], ["the other film", true]);
});

test("a turn left behind by a closed program does not block anybody", async () => {
  const gone = spawn(process.execPath, ["-e", ""]);
  await new Promise((r) => gone.on("exit", r));
  assert.ok(!alive(gone.pid));
  writeFileSync(lock, JSON.stringify({ pid: gone.pid, label: "old", token: "x" }));
  assert.equal(await turn("new", async () => "done", { lock, look: 20 }), "done");
  assert.ok(!existsSync(lock));
  // The process number was given to another program, which never touches the file.
  writeFileSync(lock, JSON.stringify({ pid: process.pid, label: "old", token: "y" }));
  assert.equal(await turn("new", async () => "done", { lock, look: 2 }), "done");
  // An error gives the turn back, and a stop ends the waiting.
  await assert.rejects(turn("bad", async () => { throw new Error("no"); }, { lock }), /no/);
  assert.ok(!existsSync(lock));
  await assert.rejects(turn("late", async () => 1, { lock, stopped: () => true }), /Stopped/);
  assert.deepEqual(readdirSync(dir).filter((f) => f.startsWith("turn.json")), []);
});

test("files change in one step and status calls wait for news", async () => {
  const file = join(dir, "a.json");
  saveJson(file, { n: 1 });
  assert.deepEqual(readJson(file), { n: 1 });
  assert.equal(readJson(join(dir, "none.json")), undefined);
  assert.ok(!readdirSync(dir).some((f) => f.endsWith(".part")));
  let busy = true;
  setTimeout(() => { busy = false; }, 300);
  assert.equal(await until(() => busy, (b) => b, 20), false);
  assert.equal(await until(() => true, (b) => b, 0), true);
});

test("errors are short and say what to do", () => {
  const python = Object.assign(new Error("Command failed: C:\\very\\long python.exe x"), { stderr: "Traceback (most recent call last):\n  File x\nModuleNotFoundError: No module named 'cv2'\n" });
  assert.match(explain(python).error, /^No module named 'cv2'$/);
  assert.match(explain(python).next, /setup\.bat/);
  let missing;
  try { readFileSync(join(dir, "nope", "video.json")); } catch (e) { missing = explain(e); }
  assert.match(missing.error, /^There is no such file: .*video\.json$/);
  assert.match(missing.next, /save_video_plan/);
  assert.throws(() => openProject("test-smoth"), /no project called test-smoth/);
  assert.throws(() => openProject("smooth-film"), /Did you mean .*test-smooth/);
  assert.ok(!existsSync(join(ROOT, "projects", "test-smoth")));
  assert.throws(() => openProject("../x"), /lowercase/);
});

test("a film of moving pictures is joined, keeps its length and is not made twice", async () => {
  mkdirSync(join(dir, "assets"), { recursive: true });
  for (const [i, c] of ["red", "green", "blue"].entries()) ff("-f", "lavfi", "-i", `testsrc2=s=320x180:r=24:d=1,drawbox=c=${c}:t=20`, "-frames:v", "24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "24", join(dir, "assets", `m${i}.mp4`));
  ff("-f", "lavfi", "-i", "sine=440:d=3", join(dir, "assets", "music.wav"));
  assert.ok(Math.abs(wavSeconds(join(dir, "assets", "music.wav")) - 3) < 0.01);
  for (const f of ["p0.png", "p1.png", "p2.png"]) writeFileSync(join(dir, "assets", f), "x");
  const plan = (more) => videoSchema.parse({ title: "T", captions: false, music: "music.wav", scenes: [0, 1, 2].map((i) => ({ id: `s${i}`, type: "image", image: `p${i}.png`, move: "depth", seconds: 1, ...more })) });
  assert.ok(joinable(plan()));
  assert.ok(!joinable(plan({ heading: "Words need the browser" })));
  assert.ok(!joinable(plan({ move: "in" })));
  assert.ok(joinable(plan({ move: "in", overlay: "camera" }))); // the camera marks are drawn into the shot
  const { film, timeline } = compile(dir, plan(), {}, { depth: { s0: "m0.mp4", s1: "m1.mp4", s2: "m2.mp4" } });
  assert.deepEqual([film.shots.length, film.seconds, film.tracks.length], [3, 3, 1]);
  keepFilm(dir, film);
  mkdirSync(join(dir, "renders"), { recursive: true });
  assert.ok(statSync((await stills(dir, film, timeline))[0]).size > 3000);
  assert.equal(await startRender(name, "draft"), 0);
  const first = renderStatus(name);
  assert.equal(first.status, "done");
  assert.ok(!first.reused);
  assert.equal(first.file, join(ROOT, "00Videos", `${name}-draft.mp4`));
  assert.ok(!existsSync(join(dir, "renders", "draft.mp4"))); // moved, not copied
  const [frames, seconds] = execFileSync("ffprobe", ["-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets,duration", "-of", "csv=p=0:s=,", first.file]).toString().trim().split(",").reverse().map(Number);
  assert.deepEqual([frames, Math.round(seconds * 10) / 10], [72, 3]);
  const made = statSync(first.file).mtimeMs;
  await startRender(name, "draft");
  assert.ok(renderStatus(name).reused);
  assert.equal(statSync(first.file).mtimeMs, made);
  ff("-f", "lavfi", "-i", "sine=220:d=3", join(dir, "assets", "music.wav")); // one changed sound is enough to make it again
  await startRender(name, "draft");
  assert.ok(!renderStatus(name).reused);
  assert.equal(cancelRender(name), false);
});

test("a render whose program was closed is reported, not shown as running for ever", () => {
  saveJson(join(dir, "renders", "state.json"), { status: "running", quality: "draft", startedAt: Date.now(), owner: 999999 });
  assert.equal(renderStatus(name).status, "failed");
  assert.match(renderStatus(name).log, /closed/);
});

test("the agent server names the next step, and one program can stop another's render", async () => {
  const { Client } = await import("@modelcontextprotocol/sdk/client/index.js"), { StdioClientTransport } = await import("@modelcontextprotocol/sdk/client/stdio.js");
  const client = new Client({ name: "test", version: "1" });
  await client.connect(new StdioClientTransport({ command: process.execPath, args: ["src/server.mjs"], cwd: ROOT }));
  const ask = async (tool, args) => { const r = await client.callTool({ name: tool, arguments: args }); return { bad: !!r.isError, text: r.content[0].text }; };
  try {
    const wrong = await ask("start_render", { project: "test-smoth" });
    assert.ok(wrong.bad && /no project called[\s\S]*Next: /.test(wrong.text) && !/failed before/.test(wrong.text));
    assert.match((await ask("start_render", { project: "test-smoth" })).text, /failed before/);
    assert.ok(!existsSync(join(ROOT, "projects", "test-smoth")));
    // Painting that belonged to a closed program can be continued, and the finished pictures are named.
    saveJson(join(dir, "painting.json"), { status: "running", owner: 999999, total: 3, startedAt: Date.now(), painted: [{ name: "a", file: "a-1.png" }] });
    const paint = JSON.parse((await ask("images_status", { project: name })).text);
    assert.deepEqual([paint.status, paint.painted.length], ["interrupted", 1]);
    // This program renders, and the server is asked to stop it. The page is empty, so only the waiting matters.
    rmSync(join(dir, "film.json"), { force: true });
    writeFileSync(join(dir, "index.html"), "<!doctype html>");
    const started = Date.now(), work = startRender(name, "looks");
    assert.ok(["waiting", "running"].includes(renderStatus(name).status));
    assert.deepEqual(JSON.parse((await ask("cancel_render", { project: name })).text), { stopped: true });
    assert.equal(await work, 1);
    assert.equal(renderStatus(name).status, "stopped");
    assert.ok(Date.now() - started < 15_000);
    assert.ok(!existsSync(join(dir, "renders", "stop")));
  } finally { await client.close(); }
});

test("only a model with every price at zero counts as free", () => {
  const model = (id, pricing, more = {}) => ({ id, pricing, context_length: 32000, architecture: { output_modalities: ["text"] }, ...more });
  assert.ok(isFree(model("a/b:free", { prompt: "0", completion: "0" })));
  assert.ok(!isFree(model("a/b", { prompt: "0", completion: "0" })));
  assert.ok(!isFree(model("a/b:free", { prompt: "0", completion: "0", request: "0.04" })));
  assert.ok(!isFree(model("a/b:free", { prompt: "0", completion: "0.000001" })));
  assert.ok(!isFree({ id: "a/b:free" }));
});

test("the narrator never reads a model's notes aloud", () => {
  const text = "<think>Plan it</think>Sure! Here is your script:\n# **Why volcanoes erupt**\nNarrator: The ground is *not* solid.\n[Scene: lava]\n- Rock melts deep below.\n(soft music)\n5. It rises.";
  assert.equal(clean(text), "Why volcanoes erupt\nThe ground is not solid.\nRock melts deep below.\nIt rises.");
  assert.equal(clean("snake_case and 2 * 3 stay"), "snake_case and 2 * 3 stay");
});

test("a model on this computer writes the words, and a bad answer is sent back once", async () => {
  const asked = [], good = `Why the sea is salty\n${"Rivers carry a little salt to the sea every day. ".repeat(8)}`;
  let answers = ["Too short.", good], cost = 0;
  const server = createServer((req, res) => {
    const send = (data) => { res.writeHead(200, { "Content-Type": "application/json" }); res.end(JSON.stringify(data)); };
    if (req.url.endsWith("/models")) return send({ data: [{ id: "nomic-embed" }, { id: "small-model" }] });
    let body = "";
    req.on("data", (d) => { body += d; }).on("end", () => { asked.push(JSON.parse(body)); send({ choices: [{ message: { content: answers.shift() ?? good } }], usage: { cost } }); });
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const before = { ...process.env };
  for (const k of ["OPENROUTER_API_KEY", "GEMINI_API_KEY", "GROQ_API_KEY", "LLM_MODEL"]) delete process.env[k];
  process.env.LLM_URL = `http://127.0.0.1:${server.address().port}/v1`;
  try {
    assert.equal((await writers(true)).list[0].models[0], "small-model");
    const made = await write({ topic: "Why the sea is salty, 30 seconds" });
    assert.deepEqual([made.where, made.by, asked.length], ["local", "small-model", 2]);
    assert.match(asked[1].messages.at(-1).content, /That was 2 words\. It must be about 75\./);
    assert.ok(made.text.startsWith("Why the sea is salty\n"));
    answers = ["Make a video of a boy flying a kite on a beach."];
    assert.equal(await toEnglish("समुद्र तट पर पतंग उड़ाते लड़के का वीडियो बनाओ"), "Make a video of a boy flying a kite on a beach.");
    cost = 0.002;
    await assert.rejects(write({ topic: "Why the sea is salty" }), /reported a cost/);
    process.env.LLM_URL = "https://paid.example.com/v1"; // another computer is refused, whatever it promises
    assert.equal((await writers(true)).list.length, 0);
    await assert.rejects(write({ topic: "Why the sea is salty" }), /No free writing model.*address on this computer/);
  } finally { process.env = before; server.close(); await writers(true); }
});

test("every skill can be found by Claude Code and OpenCode", () => {
  const home = join(ROOT, ".claude", "skills"), rules = readFileSync(join(ROOT, "AGENTS.md"), "utf8");
  for (const skill of readdirSync(home)) {
    const text = readFileSync(join(home, skill, "SKILL.md"), "utf8").replaceAll("\r", "");
    const [, head] = /^---\n([\s\S]+?)\n---\n/.exec(text) ?? [];
    assert.match(head ?? "", new RegExp(`^name: ${skill}$`, "m"));
    assert.ok(/^description: .{40,}$/m.test(head), skill);
    assert.ok(rules.includes(`\`${skill}\``), `${skill} is not named in AGENTS.md`);
  }
});
