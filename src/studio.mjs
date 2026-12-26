import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { compile } from "./compile.mjs";
import { turn } from "./jobs.mjs";
import { filmOf, keepFilm, stills } from "./join.mjs";
import { composeMusic, composeSound, depthShots, narrate } from "./media.mjs";
import { projectDir } from "./paths.mjs";
import { hyperframes } from "./render.mjs";
import { videoSchema } from "./schema.mjs";

export async function build(name, wait = {}) {
  const dir = projectDir(name);
  if (!existsSync(join(dir, "video.json"))) throw new Error(`${name} has no plan yet.`);
  const parsed = videoSchema.safeParse(JSON.parse(readFileSync(join(dir, "video.json"), "utf8")));
  if (!parsed.success) throw new Error("video.json is not valid:\n" + parsed.error.issues.map((i) => `${i.path.join(".")}: ${i.message}`).join("\n"));
  const { voices, generated, reused } = await narrate(dir, parsed.data, wait);
  const video = parsed.data;
  const depth = await depthShots(dir, video, voices, wait);
  const music = await composeMusic(dir, video, voices);
  const { film, ...made } = compile(dir, video, voices, { depth, ...music, sound: await composeSound(dir, video, voices) });
  keepFilm(dir, film);
  return { ...made, narration: { generated, reused } };
}

export async function check(name) {
  if (filmOf(projectDir(name))) return { ok: true }; // no page to check: the film is joined from its shots
  const { ok, out } = await turn("checking a film", () => hyperframes(["check"], projectDir(name)));
  return ok ? { ok } : { ok, report: out.slice(-3000) };
}

// One still from the middle of each scene, for the agent to look at.
export async function snapshot(name, timeline) {
  const dir = projectDir(name), film = filmOf(dir);
  mkdirSync(join(dir, "renders"), { recursive: true });
  if (film) return { ok: true, contactSheets: await stills(dir, film, timeline) };
  const at = timeline.map((s) => (s.start + s.seconds * 0.8).toFixed(2)).join(",");
  const { ok, out } = await turn("taking stills", () => hyperframes(["snapshot", "--at", at], dir));
  // Long films come back as several sheets.
  const sheets = [...out.matchAll(/^\s*(\S.*contact-sheet(?:-\d+)?\.jpg)/gm)].map((m) => m[1]);
  return { ok, contactSheets: sheets, ...(sheets.length ? {} : { report: out.slice(-1500) }) };
}
