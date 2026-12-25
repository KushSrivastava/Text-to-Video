import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { promisify } from "node:util";
import { sceneSeconds, SIZE } from "./compile.mjs";
import { asset, PYTHON, ROOT } from "./paths.mjs";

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

export async function createImage(dir, { name, prompt, seed = 7, format = "16:9", provider = process.env.IMAGE_PROVIDER || "local" }) {
  if (provider === "local") {
    const file = `${name}-${hash("local", prompt, seed, format)}.png`, out = asset(dir, file, false), part = `${out}.part.png`;
    if (existsSync(out)) return { file, cached: true };
    await localImage(prompt, seed, format, part);
    renameSync(part, out); // a stopped run never leaves half a picture behind
    return { file, cached: false };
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

// Depth shots: near and far parts of a still picture move at different speeds.
export async function depthShots(dir, video, voices) {
  const depth = {};
  for (const s of video.scenes.filter((s) => s.type === "image" && s.move === "depth")) {
    const [w, h] = SIZE[video.format], seconds = sceneSeconds(s, voices[s.id]), src = asset(dir, s.image);
    const file = `depth-${s.id}-${hash(s.image, w, h, seconds, video.fps)}.mp4`, out = asset(dir, file, false);
    if (!existsSync(out)) {
      await run(PYTHON, [join(ROOT, "scripts", "depth.py"), src, `${out}.part.mp4`, w, h, seconds, video.fps].map(String), { maxBuffer: 1e7 });
      renameSync(`${out}.part.mp4`, out);
    }
    depth[s.id] = file;
  }
  return depth;
}

// "auto:<mood>" composes a soft track with code, so there is no licence to worry about.
export async function composeMusic(dir, video, seconds) {
  const mood = video.music?.match(/^auto:(calm|happy|curious)$/)?.[1];
  if (!mood) return video.music;
  const file = `music-${mood}-${hash(mood, Math.ceil(seconds))}.wav`, out = asset(dir, file, false);
  if (!existsSync(out)) await run(PYTHON, [join(ROOT, "scripts", "music.py"), mood, String(Math.ceil(seconds)), out]);
  return file;
}

// A British voice inside an American film still needs British pronunciation.
const langOf = (voice, lang) => (lang.startsWith("en") ? (voice.startsWith("b") ? "en-gb" : "en-us") : lang);

// One Python process narrates every scene that is new or changed, so the voice model loads once.
export async function narrate(dir, video) {
  const jobs = video.scenes.filter((s) => s.narration.trim()).map((s) => ({
    id: s.id, text: s.narration, voice: s.voice ?? video.voice, lang: langOf(s.voice ?? video.voice, video.lang),
    file: `voice-${s.id}-${hash(s.narration, s.voice ?? video.voice, langOf(s.voice ?? video.voice, video.lang))}.wav`,
  }));
  const todo = jobs.filter((j) => !existsSync(asset(dir, j.file, false)));
  if (todo.length) {
    const list = join(dir, "narration-jobs.json");
    writeFileSync(list, JSON.stringify(todo.map((j) => ({ ...j, out: asset(dir, j.file, false) }))));
    try { await run(PYTHON, [join(ROOT, "scripts", "tts.py"), list], { maxBuffer: 1e7 }); } finally { rmSync(list, { force: true }); }
  }
  const voices = {};
  for (const j of jobs) {
    const { stdout } = await run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", asset(dir, j.file)]);
    voices[j.id] = { file: j.file, seconds: Number(stdout) };
  }
  return { voices, generated: todo.length, reused: jobs.length - todo.length };
}
