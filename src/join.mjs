// Films made only of moving pictures. The shots are finished film already, so FFmpeg joins them as they are:
// no browser, and the picture is compressed once instead of twice.
import { execFile } from "node:child_process";
import { existsSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { promisify } from "node:util";
import { readJson, saveJson } from "./jobs.mjs";
import { asset } from "./paths.mjs";

const run = promisify(execFile);
const plan = (dir) => join(dir, "film.json");

// Pictures that scripts/depth.py turns into film. The camera marks are drawn there too.
export const isMoving = (s) => s.type === "image" && (s.move === "depth" || s.effects.length > 0 || s.overlay === "camera");
// Words on the screen need the browser. Everything else can be joined.
export const joinable = (video) => video.scenes.every((s) => isMoving(s) && !s.heading && (!video.captions || !s.narration.trim()));

export function keepFilm(dir, film) { if (film) saveJson(plan(dir), film); else rmSync(plan(dir), { force: true }); }
export const filmOf = (dir) => (existsSync(plan(dir)) ? readJson(plan(dir)) : undefined);

// The arguments that join the shots and lay the sounds under them.
export function joinArgs(dir, film, list, out) {
  const sounds = film.tracks.map((t, i) => `[${i + 1}:a]volume=${t.volume},adelay=${Math.round(t.start * 1000)}:all=1[a${i}]`);
  const mix = `${sounds.join(";")};${film.tracks.map((_, i) => `[a${i}]`).join("")}amix=inputs=${film.tracks.length}:normalize=0:duration=longest,apad,atrim=0:${film.seconds}[a]`;
  return ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list, ...film.tracks.flatMap((t) => ["-i", asset(dir, t.file)]), "-map", "0:v", "-c:v", "copy",
    ...(film.tracks.length ? ["-filter_complex", mix, "-map", "[a]", "-c:a", "aac", "-b:a", "256k", "-ar", "48000"] : []), "-movflags", "+faststart", out];
}

export function shotList(dir, film) {
  const list = join(dir, "renders", "shots.txt");
  writeFileSync(list, film.shots.map((f) => `file '${asset(dir, f).replaceAll("\\", "/").replaceAll("'", "'\\''")}'`).join("\n"));
  return list;
}

// One still from late in each shot, side by side, for the agent to look at.
export async function stills(dir, film, timeline) {
  const out = join(dir, "renders", "contact-sheet.jpg"), n = film.shots.length, across = Math.min(n, n === 5 || n === 6 ? 3 : 4);
  const inputs = film.shots.flatMap((f, i) => ["-ss", (timeline[i].seconds * 0.8).toFixed(2), "-i", asset(dir, f)]);
  const small = film.shots.map((_, i) => `[${i}:v]trim=end_frame=1,setpts=PTS-STARTPTS,scale=480:-2[s${i}]`).join(";");
  const place = film.shots.map((_, i) => `${Array(i % across).fill("w0").join("+") || 0}_${Array(Math.floor(i / across)).fill("h0").join("+") || 0}`).join("|");
  const sheet = n > 1 ? `${small};${film.shots.map((_, i) => `[s${i}]`).join("")}xstack=inputs=${n}:layout=${place}:fill=black[o]` : `${small};[s0]null[o]`;
  await run("ffmpeg", ["-y", "-v", "error", ...inputs, "-filter_complex", sheet, "-map", "[o]", "-frames:v", "1", "-q:v", "3", "-update", "1", out]);
  return [out];
}
