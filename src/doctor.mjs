// What is ready, what is missing and what is running, in plain words.
import { execFile } from "node:child_process";
import { existsSync, statfsSync } from "node:fs";
import { freemem, totalmem } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { alive, readJson } from "./jobs.mjs";
import { PYTHON, ROOT } from "./paths.mjs";
import { writers } from "./writer.mjs";

const run = promisify(execFile), gb = (n) => +(n / 1e9).toFixed(1);

export async function examine() {
  const works = async (cmd, args) => { try { await run(cmd, args, { timeout: 30_000 }); return true; } catch { return false; } };
  const model = (...f) => existsSync(join(ROOT, "models", ...f)), sd = join(ROOT, "tools", "sd", process.platform === "win32" ? "sd-cli.exe" : "sd-cli");
  const [film, voice, words] = await Promise.all([works("ffmpeg", ["-version"]), works(PYTHON, ["-c", "import kokoro_onnx, soundfile, cv2, onnxruntime"]), writers(true)]);
  const parts = [
    { part: "Film tools (FFmpeg)", ready: film, needed: true },
    { part: "Voice and movement (Python)", ready: voice, needed: true },
    { part: "Narrator (Kokoro)", ready: model("kokoro-v1.0.int8.onnx") && model("voices-v1.0.bin"), needed: true },
    { part: "Depth model for moving pictures", ready: model("depth-small.onnx"), needed: true },
    { part: "Picture painter", ready: existsSync(sd) && model("dreamshaper8-lcm-q8.gguf") },
    { part: "Second voice engine (Supertonic)", ready: model("supertonic3", "onnx", "vocoder.onnx"), note: "Optional." },
    { part: "Free writing model", ready: words.list.length > 0, note: words.list.map((w) => `${w.name}: ${w.models[0]}`).join(", ") || words.problems.join(" ") || "Optional. README.md says how to add one." },
  ];
  const now = readJson(join(ROOT, "projects", ".turn.json")), disk = statfsSync(ROOT);
  const free = gb(freemem()), space = gb(disk.bavail * disk.bsize), advice = [];
  if (parts.some((p) => p.needed && !p.ready)) advice.push("Run setup.bat to install what is missing.");
  if (free < 1.5) advice.push(`Only ${free} GB of memory is free. Close other programs before you make a film.`);
  if (space < 5) advice.push(`Only ${space} GB of disk space is left.`);
  return { ok: parts.every((p) => p.ready || !p.needed), parts: parts.map(({ needed, ...p }) => p), memoryFreeGB: free, memoryGB: gb(totalmem()), diskFreeGB: space,
    working: now && alive(now.pid) ? now.label : "nothing", ...(advice.length ? { advice } : {}) };
}
