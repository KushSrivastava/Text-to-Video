import { readFileSync } from "node:fs";
import { join } from "node:path";
import { compile, sceneSeconds } from "./compile.mjs";
import { composeMusic, depthShots, narrate } from "./media.mjs";
import { projectDir } from "./paths.mjs";
import { hyperframes } from "./render.mjs";
import { videoSchema } from "./schema.mjs";

export async function build(name) {
  const dir = projectDir(name);
  const parsed = videoSchema.safeParse(JSON.parse(readFileSync(join(dir, "video.json"), "utf8")));
  if (!parsed.success) throw new Error("video.json is not valid:\n" + parsed.error.issues.map((i) => `${i.path.join(".")}: ${i.message}`).join("\n"));
  const { voices, generated, reused } = await narrate(dir, parsed.data);
  const video = parsed.data;
  const depth = await depthShots(dir, video, voices);
  const music = await composeMusic(dir, video, video.scenes.reduce((sum, s) => sum + sceneSeconds(s, voices[s.id]), 0));
  return { ...compile(dir, video, voices, { depth, music }), narration: { generated, reused } };
}

export async function check(name) {
  const { ok, out } = await hyperframes(["check"], projectDir(name));
  return { ok, report: out.slice(-4000) };
}

// One still from the middle of each scene, for the agent to look at.
export async function snapshot(name, timeline) {
  const dir = projectDir(name);
  const at = timeline.map((s) => (s.start + s.seconds * 0.8).toFixed(2)).join(",");
  const { ok, out } = await hyperframes(["snapshot", "--at", at], dir);
  // Long films come back as several sheets.
  const sheets = [...out.matchAll(/^\s*(\S.*contact-sheet(?:-\d+)?\.jpg)/gm)].map((m) => m[1]);
  return { ok, contactSheets: sheets, ...(sheets.length ? {} : { report: out.slice(-1500) }) };
}
