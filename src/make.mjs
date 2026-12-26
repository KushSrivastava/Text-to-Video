// One call from text and pictures to a finished film. The web page, the command line and the MCP server share it.
import { copyFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { basename, extname, join } from "node:path";
import { saveJson } from "./jobs.mjs";
import { filmOf } from "./join.mjs";
import { direct, picturePrompt, pictureScenes } from "./director.mjs";
import { imagine, isIdea } from "./idea.mjs";
import { createImage } from "./media.mjs";
import { asset, projectDir, ROOT } from "./paths.mjs";
import { renderStatus, startRender } from "./render.mjs";
import { MOODS, videoSchema } from "./schema.mjs";
import { build } from "./studio.mjs";
import { toEnglish, writers } from "./writer.mjs";

const PICTURES = [".png", ".jpg", ".jpeg", ".webp"], MEDIA = [...PICTURES, ".mp4", ".webm", ".mp3", ".wav"];

export function addFile(name, path, onlyPictures = false) {
  if (!(onlyPictures ? PICTURES : MEDIA).includes(extname(path).toLowerCase())) throw new Error(`${basename(path)} is not a supported file type`);
  if (!existsSync(path)) throw new Error(`There is no such file: ${path}`);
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
  saveJson(channelFile, { ...channels(), [name]: kept });
  return { saved: name, settings: kept };
}

// A request ("Make a video of a boy riding") is filmed. Anything else is read aloud. The page can also say which one it is.
export const isScene = ({ mode = "auto", text }) => mode === "scene" || (mode === "auto" && isIdea(String(text ?? "")));

// A scene described in Hindi is put into English first, when a free writing model is set up.
export async function understand(options) {
  if (!isScene(options) || /[a-z]{3}/i.test(options.text) || !(await writers()).list.length) return options;
  return { ...options, text: await toEnglish(options.text) };
}

// What a film will contain, before anything is written or painted.
export function outline(options) {
  if (!isScene(options)) { const v = direct(options); return { title: v.title, scenes: v.scenes }; }
  const idea = imagine(options);
  return { title: idea.title, scenes: idea.shots.map((s) => ({ type: "shot", narration: s.show, effects: s.effects })) };
}

// How long each step took lately on this computer, so the page can say how much time is left.
const paceFile = join(ROOT, "projects", ".pace.json");
function pace() {
  const usual = { paint: 50, build: 6, render: 4, join: 0.4 }; // seconds a picture, and seconds for each second of film
  try { return { ...usual, ...JSON.parse(readFileSync(paceFile, "utf8")) }; } catch { return usual; }
}
function learn(step, seconds) {
  const p = pace();
  saveJson(paceFile, { ...p, [step]: +((p[step] + seconds) / 2).toFixed(2) });
}
const since = (start) => (Date.now() - start) / 1000;
const finishing = (seconds, how = "render") => seconds * (pace().build + pace()[how]);

// Paints each shot of a described scene. The user's own pictures follow it unchanged.
async function filmScene(name, options, stage, go, wait) {
  const idea = imagine(options), dir = projectDir(name), { format = "16:9", theme = "classic", music = "auto" } = options;
  const files = (options.images ?? []).map((path) => addFile(name, path, true));
  saveJson(join(dir, "request.json"), { ...options, images: files });
  // Every cut lands on a beat of the music, unless the request fixed the length.
  const track = music === "auto" ? `auto:${idea.mood}` : music, beat = 60 / (MOODS[track.slice(5)] ?? 60);
  const onBeat = (seconds) => (idea.exact ? seconds : Math.max(1, Math.round(seconds / beat)) * beat);
  const scenes = [], still = { type: "image", move: "depth", narration: "" };
  for (const [i, shot] of idea.shots.entries()) {
    go();
    stage(`Painting shot ${i + 1} of ${idea.shots.length} on this computer`, (idea.shots.length - i) * pace().paint + finishing(idea.shots.length * idea.seconds + files.length * idea.ownSeconds, "join"));
    const began = Date.now(), { file, cached } = await createImage(dir, { name: `shot-${i + 1}`, prompt: `${shot.show}, ${STYLES[idea.style]}`, format, seed: 7 + i }, wait);
    if (!cached) learn("paint", since(began));
    scenes.push({ ...still, id: `s${i + 1}`, image: file, seconds: onBeat(idea.seconds), effects: shot.effects, camera: shot.camera, overlay: shot.overlay });
  }
  files.forEach((image, i) => scenes.push({ ...still, id: `own${i + 1}`, image, seconds: onBeat(idea.ownSeconds), untouched: true }));
  const video = videoSchema.parse({ title: idea.title, format, theme, captions: false, cuts: "swift", look: true, ...(track === "none" ? {} : { music: track }), scenes });
  saveJson(join(dir, "video.json"), video);
  return video;
}

export function planFilm(name, { images = [], channel, ...options }) {
  if (channel) {
    const saved = channels()[channel];
    if (!saved) throw new Error(`There is no channel called ${channel}.`);
    options = { ...saved, ...Object.fromEntries(Object.entries(options).filter(([, v]) => v !== undefined)) };
  }
  if (options.music === "auto") options.music = "auto:calm";
  const files = images.map((path) => addFile(name, path, true));
  // Kept so the film can be opened and changed later.
  saveJson(join(projectDir(name), "request.json"), { ...options, images: files });
  const video = direct({ ...options, images: files });
  saveJson(join(projectDir(name), "video.json"), video);
  return video;
}

export async function makeFilm(name, options, tell = () => {}, stopped = () => false) {
  let now = [];
  const stage = (...news) => { now = news; tell(...news); };
  const go = () => { if (stopped()) throw new Error("Stopped."); };
  // Another film may be using the computer. This one says so and starts by itself.
  const wait = { stopped, waiting: () => tell("Waiting for another film on this computer"), resumed: () => tell(...now) };
  options = await understand(options);
  if (options.style && !STYLES[options.style]) throw new Error(`Unknown picture style. Choose from: ${Object.keys(STYLES).join(", ")}`);
  const channel = options.channel ? channels()[options.channel] : undefined, count = options.pictures ?? channel?.pictures ?? 0;
  const look = STYLES[options.style ?? channel?.style ?? "storybook"];
  stage("Planning the scenes");
  const scene = isScene(options), dir = projectDir(name);
  const video = scene ? await filmScene(name, { ...channel, ...Object.fromEntries(Object.entries(options).filter(([, v]) => v !== undefined)) }, stage, go, wait) : planFilm(name, options);
  const chosen = scene ? [] : pictureScenes(video, count);
  const guess = video.scenes.reduce((sum, s) => sum + Math.max(s.seconds ?? 0, s.narration.split(/\s+/).length / 2.5 + 0.6), 0);
  for (const [i, s] of chosen.entries()) {
    go();
    stage(`Painting picture ${i + 1} of ${chosen.length} on this computer`, (chosen.length - i) * pace().paint + finishing(guess));
    const began = Date.now(), { file, cached } = await createImage(dir, { name: s.id, prompt: `${look}, ${picturePrompt(s, video.title)}`, format: video.format }, wait);
    if (!cached) learn("paint", since(began));
    video.scenes[video.scenes.indexOf(s)] = { id: s.id, type: "image", image: file, move: "depth", heading: "", narration: s.narration };
    saveJson(join(dir, "video.json"), video);
  }
  go();
  stage(scene ? "Bringing the pictures to life" : "Recording the voice and building the scenes", finishing(guess));
  let began = Date.now();
  const built = await build(name, wait), how = filmOf(projectDir(name)) ? "join" : "render"; // joining is many times faster
  learn("build", since(began) / built.seconds);
  go();
  stage(`Rendering ${Math.round(built.seconds)} seconds of video`, built.seconds * pace()[how]);
  began = Date.now();
  await startRender(name, options.quality ?? "delivery", wait);
  go();
  const result = renderStatus(name);
  if (result.status === "done" && !result.reused) learn(how, since(began) / built.seconds);
  if (result.status !== "done") throw new Error(`The render failed. ${result.log ?? ""}`);
  const { seconds: renderSeconds, ...rest } = result;
  return { project: name, title: video.title, seconds: built.seconds, scenes: video.scenes.length, renderSeconds, ...rest };
}