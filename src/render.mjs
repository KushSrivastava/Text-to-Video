import { execFile, spawn } from "node:child_process";
import { appendFileSync, closeSync, existsSync, mkdirSync, openSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { freemem } from "node:os";
import { dirname, join } from "node:path";
import { promisify } from "node:util";
import { projectDir } from "./paths.mjs";

const running = new Map();

const bin = join(dirname(createRequire(import.meta.url).resolve("hyperframes/package.json")), "bin", "hyperframes.mjs");

export function hyperframes(args, cwd) {
  return new Promise((done) => execFile(process.execPath, [bin, ...args], { cwd, maxBuffer: 5e7 },
    (err, stdout, stderr) => done({ ok: !err, out: `${stdout}${err ? stderr : ""}` })));
}

export const outputFile = (dir, quality) => join(dir, "renders", `${quality}.mp4`);

// Starts a render and returns at once, so the agent never sits on a long tool call.
export function startRender(name, quality) {
  const dir = projectDir(name);
  mkdirSync(join(dir, "renders"), { recursive: true });
  const log = join(dir, "renders", "render.log");
  const state = join(dir, "renders", "state.json");
  const save = (s) => writeFileSync(state, JSON.stringify(s));
  const startedAt = Date.now();
  writeFileSync(log, "");
  const fd = openSync(log, "a");
  // Two workers are about a fifth faster, when there is memory to spare for the second.
  const workers = Number(process.env.RENDER_WORKERS) || (freemem() > 2.5e9 ? 2 : 1);
  const child = spawn(process.execPath, [bin, "render", ".", "-o", outputFile(dir, quality), "-q", quality,
    "-w", String(workers), ...(quality === "delivery" ? ["--crf", "20", "--max-bitrate", "16M"] : []), // sharp on YouTube, and small enough to send
    ...(workers > 1 ? ["--no-low-memory-mode"] : [])], { cwd: dir, stdio: ["ignore", fd, fd] });
  closeSync(fd);
  save({ status: "running", quality, startedAt, pid: child.pid });
  running.set(name, child);
  return new Promise((finish) => {
    child.on("error", (e) => { running.delete(name); save({ status: "failed", quality, startedAt, error: e.message }); finish(1); });
    child.on("exit", async (code) => {
      running.delete(name);
      const notes = code === 0 ? await extras(dir, quality).catch((e) => { appendFileSync(log, `\nSound level, subtitles or thumbnail failed: ${e.message}\n`); return ["The sound level, subtitles or thumbnail could not be finished."]; }) : undefined;
      save({ status: code === 0 ? "done" : "failed", quality, startedAt, seconds: Math.round((Date.now() - startedAt) / 1000), ...(notes?.length ? { notes } : {}) });
      finish(code);
    });
  });
}

// Stops the renderer together with the browser and encoder it started.
export function cancelRender(name) {
  const child = running.get(name);
  if (!child) return false;
  if (process.platform === "win32") spawn("taskkill", ["/T", "/F", "/PID", String(child.pid)], { stdio: "ignore" });
  else child.kill();
  return true;
}

// Sets the sound to -14 LUFS, the level YouTube plays at. The picture is copied, not encoded again.
async function loudness(file) {
  const ff = (args) => promisify(execFile)("ffmpeg", ["-hide_banner", "-y", "-i", file, ...args], { maxBuffer: 5e7 });
  const goal = "loudnorm=I=-14:TP=-1.5:LRA=11", { stderr } = await ff(["-vn", "-af", `${goal}:print_format=json`, "-f", "null", "-"]);
  const m = JSON.parse(stderr.slice(stderr.lastIndexOf("{"), stderr.lastIndexOf("}") + 1));
  if (!Number.isFinite(Number(m.input_i))) return; // silent film
  const part = `${file}.loud.mp4`;
  await ff(["-map", "0", "-c:v", "copy", "-af", `${goal}:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}`,
    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", part]);
  renameSync(part, file);
}

// Looks over the finished file, so a broken film is noticed before anybody watches it.
async function inspect(file, seconds) {
  const { stderr } = await promisify(execFile)("ffmpeg", ["-hide_banner", "-i", file, "-vf", "scale=160:-2,blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.0005:d=3", "-af", "silencedetect=n=-55dB:d=3", "-f", "null", "-"], { maxBuffer: 5e7 });
  const at = (s) => `${Number(s).toFixed(1)} s`, notes = [];
  for (const [, from, to] of stderr.matchAll(/black_start:([\d.]+) black_end:([\d.]+)/g)) notes.push(`The picture is black from ${at(from)} to ${at(to)}.`);
  for (const [, from] of stderr.matchAll(/freeze_start: ([\d.]+)/g)) notes.push(`Nothing moves for 3 seconds or more from ${at(from)}.`);
  for (const [, from] of stderr.matchAll(/silence_start: ([\d.]+)/g)) notes.push(`There is no sound for 3 seconds or more from ${at(from)}.`);
  const [, hh, mm, ss] = /Duration: (\d+):(\d+):([\d.]+)/.exec(stderr) ?? [], length = hh * 3600 + mm * 60 + Number(ss);
  if (seconds && Math.abs(length - seconds) > 0.5) notes.push(`The film is ${at(length)} long and should be ${at(seconds)}.`);
  return notes;
}

// A subtitle file and a thumbnail, ready to upload with the video.
async function extras(dir, quality) {
  await loudness(outputFile(dir, quality));
  const file = join(dir, "subtitles.json");
  if (!existsSync(file)) return;
  const { subtitles, cover, seconds } = JSON.parse(readFileSync(file, "utf8"));
  const clock = (s) => new Date(Math.round(s * 1000)).toISOString().slice(11, 23).replace(".", ",");
  writeFileSync(join(dir, "renders", "subtitles.srt"), subtitles.map((c, i) => `${i + 1}\n${clock(c.start)} --> ${clock(c.end)}\n${c.text}\n`).join("\n"));
  await promisify(execFile)("ffmpeg", ["-y", "-v", "error", "-ss", String(cover), "-i", outputFile(dir, quality), "-frames:v", "1", "-q:v", "2", "-update", "1", join(dir, "renders", "thumbnail.jpg")]);
  return inspect(outputFile(dir, quality), seconds);
}

// The renderer writes one progress record per step. The last one is the current state.
function progress(dir) {
  const last = readFileSync(join(dir, "renders", "render.log"), "utf8").match(/@hf-progress \{.*"pct":\s*(\d+)[^\n]*(?![\s\S]*@hf-progress)/);
  return last ? Number(last[1]) : 0;
}

export function renderStatus(name) {
  const dir = projectDir(name);
  const state = join(dir, "renders", "state.json");
  if (!existsSync(state)) return { status: "none" };
  const s = JSON.parse(readFileSync(state, "utf8"));
  if (s.status === "done") return { ...s, file: outputFile(dir, s.quality), megabytes: +(statSync(outputFile(dir, s.quality)).size / 1e6).toFixed(1) };
  if (s.status === "failed") return { ...s, log: readFileSync(join(dir, "renders", "render.log"), "utf8").slice(-1500) };
  try { process.kill(s.pid, 0); } catch { return { ...s, status: "failed", log: "The render stopped before it finished. Start it again." }; }
  return { ...s, percent: progress(dir), runningFor: Math.round((Date.now() - s.startedAt) / 1000) };
}
