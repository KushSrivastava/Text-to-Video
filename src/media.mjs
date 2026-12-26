import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { freemem } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { sceneSeconds, SIZE } from "./compile.mjs";
import { move, turn } from "./jobs.mjs";
import { isMoving, joinable } from "./join.mjs";
import { asset, PYTHON, ROOT } from "./paths.mjs";
import { MOODS } from "./schema.mjs";

const run = promisify(execFile);
const hash = (...parts) => createHash("sha256").update(JSON.stringify(parts)).digest("hex").slice(0, 12);

async function post(url, key, body) {
  for (let attempt = 0; ; attempt++) {
    const res = await fetch(url, {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(120_000),
    });
    if (res.ok) return res.json();
    if ((res.status === 429 || res.status >= 500) && attempt < 3) {
      await new Promise((r) => setTimeout(r, 2000 * 2 ** attempt));
      continue;
    }
    throw new Error(`${new URL(url).host} answered ${res.status}: ${(await res.text()).slice(0, 300)}`);
  }
}

// Runs on this computer: no key, no account, no daily limit. Slower than the online services.
const SHAPES = { "16:9": [768, 432], "9:16": [432, 768], "1:1": [512, 512] };
async function localImage(prompt, seed, format, out) {
  const exe = join(ROOT, "tools", "sd", process.platform === "win32" ? "sd-cli.exe" : "sd-cli");
  const model = join(ROOT, "models", "dreamshaper8-lcm-q8.gguf");
  if (!existsSync(exe) || !existsSync(model)) throw new Error("The free image model is not installed. Run setup again, or use your own pictures.");
  const [w, h] = SHAPES[format];
  const args = ["-m", model, "-p", prompt.slice(0, 600), "--sampling-method", "lcm", "--steps", process.env.IMAGE_STEPS || "6", "--cfg-scale", "1",
    "-W", String(w), "-H", String(h), "-s", String(seed), "--vae-tiling", "--attn-type", "flash",
    "--mmap", "--params-backend", "disk", "-o", out]; // weights stream from disk, so 8 GB of RAM is enough
  const paint = (more) => run(exe, [...args, ...more], { maxBuffer: 5e7, timeout: 1_200_000 });
  try { await paint([]); } catch {
    try { await paint(["--backend", "cpu"]); } // slower, but works when the graphics chip runs out of memory
    catch (e) { throw new Error(`The picture could not be painted. Close other programs and try again. ${String(e.stderr).slice(-300)}`); }
  }
}

const providers = {
  // Free daily allowance, fine for published videos.
  cloudflare: async (prompt, seed) => {
    const { CLOUDFLARE_ACCOUNT_ID: id, CLOUDFLARE_API_TOKEN: key } = process.env;
    if (!id || !key) throw new Error("Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN");
    const r = await post(`https://api.cloudflare.com/client/v4/accounts/${id}/ai/run/@cf/black-forest-labs/flux-1-schnell`,
      key, { prompt: prompt.slice(0, 2048), steps: 4, seed });
    return r.result?.image ?? r.image;
  },
  // Trial terms: drafts and tests only.
  nvidia: async (prompt, seed) => {
    const key = process.env.NVIDIA_API_KEY;
    if (!key) throw new Error("Set NVIDIA_API_KEY");
    const r = await post("https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-schnell",
      key, { prompt, width: 1024, height: 1024, steps: 4, cfg_scale: 0, seed });
    return r.artifacts?.[0]?.base64 ?? r.image;
  },
};

export async function createImage(dir, { name, prompt, seed = 7, format = "16:9", provider = process.env.IMAGE_PROVIDER || "local" }, wait = {}) {
  if (provider === "local") {
    const file = `${name}-${hash("local", prompt, seed, format)}.png`, out = asset(dir, file, false), part = `${out}.part.png`;
    if (existsSync(out)) return { file, cached: true };
    return turn("painting a picture", async () => {
      if (existsSync(out)) return { file, cached: true }; // painted by somebody else while this one waited
      await localImage(prompt, seed, format, part);
      move(part, out); // a stopped run never leaves half a picture behind
      return { file, cached: false };
    }, wait);
  }
  if (!providers[provider]) throw new Error(`Unknown image provider: ${provider}`);
  const file = `${name}-${hash(provider, prompt, seed)}.jpg`;
  const out = asset(dir, file, false);
  if (existsSync(out)) return { file, cached: true };
  const b64 = await providers[provider](prompt, seed);
  if (!b64) throw new Error(`${provider} returned no image`);
  writeFileSync(out, Buffer.from(b64, "base64"));
  return { file, cached: false };
}

// When each scene starts and how long it lasts.
function schedule(video, voices) {
  let at = 0;
  return video.scenes.map((s) => { const seconds = sceneSeconds(s, voices[s.id]), start = at; at += seconds; return { ...s, start, seconds }; });
}

// Falling rocks arrive as a blow. The other cuts are joined by movement.
const hits = (s) => s.effects?.includes("rocks");
const CAMERAS = ["push", "left", "pull", "right"];

// Depth shots: near and far parts of a still picture move at different speeds, and a ride really passes through it.
export async function depthShots(dir, video, voices, wait = {}) {
  const [w, h] = SIZE[video.format], all = schedule(video, voices), swing = { none: 0, soft: 0.03, swift: 0.12 }[video.cuts];
  const master = joinable(video), picture = (at) => Math.round(at * video.fps); // joined shots are counted in whole pictures
  const moving = all.filter(isMoving), first = moving.find((s) => !s.untouched);
  const jobs = moving.map((s, k) => {
    const i = all.indexOf(s), look = video.look && !s.untouched;
    const options = { effects: s.effects, move: s.camera ?? CAMERAS[k % 4], look, enter: hits(s) ? "hit" : i ? swing : 0, leave: i < all.length - 1 && !hits(all[i + 1]) ? swing : 0,
      ...(master ? { master, frames: picture(s.start + s.seconds) - picture(s.start) } : {}), ...(s.overlay === "camera" ? { marks: s.start } : {}) };
    const file = `depth-${s.id}-${hash("v6", s.image, w, h, s.seconds, video.fps, options, look && first !== s ? first.image : "")}.mp4`;
    return { id: s.id, file, out: asset(dir, file, false), args: [asset(dir, s.image), w, h, s.seconds, video.fps, JSON.stringify({ ...options, ...(look && first !== s ? { match: asset(dir, first.image) } : {}) })] };
  });
  const todo = jobs.filter((j) => !existsSync(j.out));
  if (todo.length) await turn("moving the pictures", () => Promise.all(Array.from({ length: freemem() > 2.5e9 ? 2 : 1 }, async () => {
    for (let j; (j = todo.shift());) {
      const [src, ...rest] = j.args;
      await run(PYTHON, [join(ROOT, "scripts", "depth.py"), src, `${j.out}.part.mp4`, ...rest].map(String), { maxBuffer: 1e7 });
      move(`${j.out}.part.mp4`, j.out);
    }
  })), wait);
  return Object.fromEntries(jobs.map((j) => [j.id, j.file]));
}

// "auto:<mood>" composes a soft track with code, so there is no licence to worry about. It steps back while somebody speaks.
export async function composeMusic(dir, video, voices) {
  const mood = video.music?.startsWith("auto:") && video.music.slice(5);
  if (!mood) return { music: video.music, ducked: false };
  if (!MOODS[mood]) throw new Error(`Unknown music mood: ${mood}. Choose from ${Object.keys(MOODS).join(", ")}.`);
  const all = schedule(video, voices), length = Math.ceil(all.at(-1).start + all.at(-1).seconds), peak = all.find(hits)?.start;
  const talk = all.filter((s) => voices[s.id]).map((s) => [s.start + 0.2, s.start + 0.2 + voices[s.id].seconds]);
  const marks = JSON.stringify({ bpm: MOODS[mood], talk, ...(mood === "epic" && peak ? { peak } : {}) });
  const file = `music-${mood}-${hash(mood, length, marks)}.wav`, out = asset(dir, file, false);
  if (!existsSync(out)) await run(PYTHON, [join(ROOT, "scripts", "music.py"), mood, String(length), out, marks]);
  return { music: file, ducked: true };
}

// Rain, wind, motor and rumble under the scenes that show them, and the sound of fast cuts.
export async function composeSound(dir, video, voices) {
  const all = schedule(video, voices), scenes = all.map((s, i) => [s.start, s.seconds, s.effects ?? [], hits(s) ? "hit" : i && video.cuts === "swift" ? "swish" : ""]);
  if (!scenes.some(([, , e, join]) => join || e.some((x) => x !== "shake"))) return undefined;
  const file = `sound-${hash(scenes)}.wav`, out = asset(dir, file, false);
  if (!existsSync(out)) await run(PYTHON, [join(ROOT, "scripts", "sound.py"), JSON.stringify(scenes), String(all.at(-1).start + all.at(-1).seconds), out]);
  return file;
}
// A British voice inside an American film still needs British pronunciation.
const langOf = (voice, lang) => (lang.startsWith("en") ? (voice.startsWith("b") ? "en-gb" : "en-us") : lang);

// F1 to F5 and M1 to M5 belong to the second voice engine, Supertonic. Every other name is a Kokoro voice.
function speaker(s, video) {
  const voice = s.voice ?? video.voice, lang = langOf(voice, video.lang);
  if (!/^[FM][1-5]$/.test(voice)) return { voice, lang };
  if (!existsSync(join(ROOT, "models", "supertonic3", "onnx", "vocoder.onnx"))) throw new Error(`Voice ${voice} needs the second voice engine, which is not installed.`);
  return { engine: "supertonic", voice, lang: lang.slice(0, 2) };
}

// A WAV file says how long it is in its first bytes.
export function wavSeconds(file) {
  const b = readFileSync(file);
  for (let at = 12, perSecond = 0; at + 8 <= b.length;) {
    const part = b.toString("latin1", at, at + 4), size = b.readUInt32LE(at + 4);
    if (part === "fmt ") perSecond = b.readUInt32LE(at + 16);
    if (part === "data" && perSecond) return Math.min(size, b.length - at - 8) / perSecond;
    at += 8 + size + (size % 2);
  }
  throw new Error(`${file} is not a sound file.`);
}

// One Python process narrates every scene that is new or changed, so the voice model loads once.
export async function narrate(dir, video, wait = {}) {
  const jobs = video.scenes.filter((s) => s.narration.trim()).map((s) => {
    const by = speaker(s, video);
    return { id: s.id, text: s.narration, ...by, file: `voice-${s.id}-${hash(s.narration, by.voice, by.lang)}.wav` };
  });
  const todo = jobs.filter((j) => !existsSync(asset(dir, j.file, false)));
  if (todo.length) {
    const list = join(dir, "narration-jobs.json");
    writeFileSync(list, JSON.stringify(todo.map((j) => ({ ...j, out: asset(dir, j.file, false) }))));
    try { await turn("recording the voice", () => run(PYTHON, [join(ROOT, "scripts", "tts.py"), list], { maxBuffer: 1e7 }), wait); } finally { rmSync(list, { force: true }); }
  }
  const voices = {};
  for (const j of jobs) voices[j.id] = { file: j.file, seconds: wavSeconds(asset(dir, j.file)) };
  return { voices, generated: todo.length, reused: jobs.length - todo.length };
}
