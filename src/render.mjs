import { execFile, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { appendFileSync, closeSync, existsSync, mkdirSync, openSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { freemem } from "node:os";
import { basename, dirname, join } from "node:path";
import { promisify } from "node:util";
import { alive, move, readJson, saveJson, turn } from "./jobs.mjs";
import { filmOf, joinArgs, shotList } from "./join.mjs";
import { projectDir, ROOT } from "./paths.mjs";

const bin = join(dirname(createRequire(import.meta.url).resolve("hyperframes/package.json")), "bin", "hyperframes.mjs");

export function hyperframes(args, cwd) {
  return new Promise((done) => execFile(process.execPath, [bin, ...args], { cwd, maxBuffer: 5e7 },
    (err, stdout, stderr) => done({ ok: !err, out: `${stdout}${err ? stderr : ""}` })));
}

// The finished films of all projects lie together in one folder, which git ignores.
export const outputFile = (dir, quality) => join(ROOT, "00Videos", `${basename(dir)}-${quality}.mp4`);
// A film is made inside its project and moved when it is finished, because the renderer works in a folder beside its output.
const workFile = (dir, quality) => join(dir, "renders", `${quality}.mp4`);
function deliver(dir, quality) {
  const out = outputFile(dir, quality);
  mkdirSync(dirname(out), { recursive: true });
  try { move(workFile(dir, quality), out); } catch (e) { throw new Error(`The finished film could not be moved to ${out}. If it is open in a player, close it and render again. (${e.code})`); }
}
const stateFile = (dir) => join(dir, "renders", "state.json"), stopFile = (dir) => join(dir, "renders", "stop");

// Everything the film is made of. The same mark twice means the finished file can be used again.
function fingerprint(dir, quality) {
  const h = createHash("sha256").update(`1 ${quality}`), walk = (at) => {
    for (const e of readdirSync(join(dir, at), { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
      const file = `${at}/${e.name}`;
      if (e.isDirectory()) walk(file);
      else if (e.name !== "gsap.min.js" && !e.name.includes(".part")) { const s = statSync(join(dir, file)); h.update(`${file} ${s.size} ${s.mtimeMs}\n`); }
    }
  };
  for (const f of ["index.html", "film.json", "subtitles.json"]) if (existsSync(join(dir, f))) h.update(readFileSync(join(dir, f)));
  for (const f of ["assets", "compositions"]) if (existsSync(join(dir, f))) walk(f);
  return h.digest("hex").slice(0, 16);
}

// Starts a render and returns at once, so the agent never sits on a long tool call.
export function startRender(name, quality, wait = {}) {
  const dir = projectDir(name), out = workFile(dir, quality), log = join(dir, "renders", "render.log"), stop = stopFile(dir);
  mkdirSync(join(dir, "renders"), { recursive: true });
  const made = readJson(stateFile(dir))?.made ?? {}, print = fingerprint(dir, quality), startedAt = Date.now();
  const save = (s) => saveJson(stateFile(dir), { quality, startedAt, owner: process.pid, made, ...s });
  if (made[quality]?.print === print && existsSync(outputFile(dir, quality))) {
    save({ status: "done", seconds: 0, reused: true, notes: made[quality].notes });
    return Promise.resolve(0);
  }
  rmSync(stop, { force: true });
  writeFileSync(log, "");
  save({ status: "waiting" });
  const film = filmOf(dir), stopped = () => existsSync(stop) || !!wait.stopped?.();
  return turn("rendering", async () => {
    const code = await new Promise((finish) => {
      const fd = openSync(log, "a");
      // Two workers are about a fifth faster, when there is memory to spare for the second.
      const workers = Number(process.env.RENDER_WORKERS) || (freemem() > 2.5e9 ? 2 : 1);
      const child = film ? spawn("ffmpeg", joinArgs(dir, film, shotList(dir, film), out), { cwd: dir, stdio: ["ignore", fd, fd] })
        : spawn(process.execPath, [bin, "render", ".", "-o", out, "-q", quality,
          "-w", String(workers), ...(quality === "delivery" ? ["--crf", "20", "--max-bitrate", "16M"] : []), // sharp on YouTube, and small enough to send
          ...(workers > 1 ? ["--no-low-memory-mode"] : [])], { cwd: dir, stdio: ["ignore", fd, fd] });
      closeSync(fd);
      save({ status: "running" });
      // Any program may ask for a stop. Only the one that started the renderer ends it, with the browser and encoder it opened.
      const watch = setInterval(() => {
        if (!stopped()) return;
        clearInterval(watch);
        if (process.platform === "win32") spawn("taskkill", ["/T", "/F", "/PID", String(child.pid)], { stdio: "ignore" }); else child.kill();
      }, 500);
      child.on("error", (e) => { clearInterval(watch); appendFileSync(log, `\n${e.message}\n`); finish(1); });
      child.on("exit", (c) => { clearInterval(watch); finish(c ?? 1); });
    });
    if (stopped()) throw new Error("Stopped.");
    if (code !== 0) { save({ status: "failed" }); return code; }
    const notes = await extras(dir, quality).catch((e) => { appendFileSync(log, `\nSound level, subtitles or thumbnail failed: ${e.message}\n`); return ["The sound level, subtitles or thumbnail could not be finished."]; });
    deliver(dir, quality);
    save({ status: "done", seconds: Math.round((Date.now() - startedAt) / 1000), notes, made: { ...made, [quality]: { print, notes } } });
    return 0;
  }, { ...wait, stopped }).catch((e) => {
    const wanted = e.message === "Stopped.";
    if (!wanted) appendFileSync(log, `\n${e.message}\n`);
    save({ status: wanted ? "stopped" : "failed" });
    return 1;
  }).finally(() => rmSync(stop, { force: true }));
}

// Works from any program: it leaves a note that the one doing the work looks for.
export function cancelRender(name) {
  if (!["running", "waiting"].includes(renderStatus(name).status)) return false;
  writeFileSync(stopFile(projectDir(name)), "");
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
  move(part, file);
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
  const film = workFile(dir, quality), file = join(dir, "subtitles.json");
  await loudness(film);
  if (!existsSync(file)) return;
  const { subtitles, cover, seconds } = JSON.parse(readFileSync(file, "utf8"));
  const clock = (s) => new Date(Math.round(s * 1000)).toISOString().slice(11, 23).replace(".", ",");
  writeFileSync(join(dir, "renders", "subtitles.srt"), subtitles.map((c, i) => `${i + 1}\n${clock(c.start)} --> ${clock(c.end)}\n${c.text}\n`).join("\n"));
  await promisify(execFile)("ffmpeg", ["-y", "-v", "error", "-ss", String(cover), "-i", film, "-frames:v", "1", "-q:v", "2", "-update", "1", join(dir, "renders", "thumbnail.jpg")]);
  return inspect(film, seconds);
}

// The renderer writes one progress record per step. The last one is the current state.
function progress(dir) {
  const last = readFileSync(join(dir, "renders", "render.log"), "utf8").match(/@hf-progress \{.*"pct":\s*(\d+)[^\n]*(?![\s\S]*@hf-progress)/);
  return last ? Number(last[1]) : 0;
}

export function renderStatus(name) {
  const dir = projectDir(name), s = readJson(stateFile(dir));
  if (!s) return { status: "none" };
  const { status, quality, startedAt, seconds, notes, reused } = s, file = outputFile(dir, quality);
  if (status === "done") return existsSync(file) ? { status, quality, seconds, file, megabytes: +(statSync(file).size / 1e6).toFixed(1), ...(reused ? { reused: "Nothing had changed, so the finished film was kept." } : {}), ...(notes?.length ? { notes } : {}) } : { status: "none" };
  if (status === "stopped") return { status, quality };
  const log = existsSync(join(dir, "renders", "render.log")) ? readFileSync(join(dir, "renders", "render.log"), "utf8") : "";
  if (status === "failed") return { status, quality, log: log.trim().slice(-900) };
  if (!alive(s.owner ?? s.pid)) return { status: "failed", quality, log: "The program that made this film was closed before it finished. Start it again." };
  const runningFor = Math.round((Date.now() - startedAt) / 1000);
  return status === "waiting" ? { status, quality, runningFor, reason: "Another film is being worked on. This one starts by itself after it." } : { status, quality, percent: progress(dir), runningFor };
}