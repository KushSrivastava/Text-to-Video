// One call from text and pictures to a finished film. The web page, the command line and the MCP server share it.
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, extname, join } from "node:path";
import { direct, picturePrompt, pictureScenes } from "./director.mjs";
import { createImage } from "./media.mjs";
import { asset, projectDir, ROOT } from "./paths.mjs";
import { renderStatus, startRender } from "./render.mjs";
import { build } from "./studio.mjs";

const PICTURES = [".png", ".jpg", ".jpeg", ".webp"], MEDIA = [...PICTURES, ".mp4", ".webm", ".mp3", ".wav"];

export function addFile(name, path, onlyPictures = false) {
  if (!(onlyPictures ? PICTURES : MEDIA).includes(extname(path).toLowerCase())) throw new Error(`${basename(path)} is not a supported file type`);
  const file = basename(path).toLowerCase().replace(/[^\p{L}\p{M}\p{N}.]+/gu, "-");
  copyFileSync(path, asset(projectDir(name), file, false));
  return file;
}

export function newName(title) {
  const base = title.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40).replace(/-+$/, "") || "film";
  let name = base;
  for (let i = 2; existsSync(join(ROOT, "projects", name)); i++) name = `${base}-${i}`;
  return name;
}

// How AI pictures look. One style per film keeps its pictures together.
export const STYLES = {
  storybook: "colourful storybook illustration, clean shapes, soft light, children's book art",
  watercolour: "soft watercolour painting, pastel washes, visible paper texture, gentle light",
  papercut: "layered cut paper art, craft paper texture, soft shadows between layers, simple shapes",
  clay: "clay model scene, rounded handmade shapes, miniature set, bright studio light",
  cartoon3d: "3d animated film still, rounded friendly shapes, vivid colours, soft global light",
  cinematic: "cinematic photograph, dramatic natural light, shallow depth of field, rich colour",
  sketch: "pencil and ink sketch, cross hatching, cream paper, muted colour wash",
};

// A channel remembers settings, so films made weeks apart look and sound like one series.
const channelFile = join(ROOT, "library", "channels.json");
export const channels = () => (existsSync(channelFile) ? JSON.parse(readFileSync(channelFile, "utf8")) : {});
const KEPT = ["format", "voice", "lang", "theme", "music", "captions", "captionStyle", "style", "pictures", "presenter"];
export function saveChannel(name, settings) {
  name = String(name ?? "").trim().slice(0, 60);
  if (!name || name === "__proto__") throw new Error("Give the channel a name.");
  mkdirSync(join(ROOT, "library"), { recursive: true });
  const kept = Object.fromEntries(KEPT.filter((k) => settings[k] !== undefined).map((k) => [k, settings[k]]));
  writeFileSync(channelFile, JSON.stringify({ ...channels(), [name]: kept }, null, 2));
  return { saved: name, settings: kept };
}

export function planFilm(name, { images = [], channel, ...options }) {
  if (channel) {
    const saved = channels()[channel];
    if (!saved) throw new Error(`There is no channel called ${channel}.`);
    options = { ...saved, ...Object.fromEntries(Object.entries(options).filter(([, v]) => v !== undefined)) };
  }
  const files = images.map((path) => addFile(name, path, true));
  // Kept so the film can be opened and changed later.
  writeFileSync(join(projectDir(name), "request.json"), JSON.stringify({ ...options, images: files }, null, 2));
  const video = direct({ ...options, images: files });
  writeFileSync(join(projectDir(name), "video.json"), JSON.stringify(video, null, 2));
  return video;
}

export async function makeFilm(name, options, stage = () => {}, stopped = () => false) {
  const go = () => { if (stopped()) throw new Error("Stopped."); };
  if (options.style && !STYLES[options.style]) throw new Error(`Unknown picture style. Choose from: ${Object.keys(STYLES).join(", ")}`);
  const channel = options.channel ? channels()[options.channel] : undefined, count = options.pictures ?? channel?.pictures ?? 0;
  const look = STYLES[options.style ?? channel?.style ?? "storybook"];
  stage("Planning the scenes");
  const video = planFilm(name, options), dir = projectDir(name);
  const chosen = pictureScenes(video, count);
  for (const [i, s] of chosen.entries()) {
    go();
    stage(`Painting picture ${i + 1} of ${chosen.length} on this computer`);
    const { file } = await createImage(dir, { name: s.id, prompt: `${look}, ${picturePrompt(s, video.title)}`, format: video.format });
    video.scenes[video.scenes.indexOf(s)] = { id: s.id, type: "image", image: file, move: "depth", heading: "", narration: s.narration };
    writeFileSync(join(dir, "video.json"), JSON.stringify(video, null, 2));
  }
  go();
  stage("Recording the voice and building the scenes");
  const built = await build(name);
  go();
  stage(`Rendering ${Math.round(built.seconds)} seconds of video`);
  await startRender(name, options.quality ?? "delivery");
  go();
  const result = renderStatus(name);
  if (result.status !== "done") throw new Error(`The render failed. ${result.log ?? ""}`);
  const { seconds: renderSeconds, ...rest } = result;
  return { project: name, title: video.title, seconds: built.seconds, scenes: video.scenes.length, renderSeconds, ...rest };
}