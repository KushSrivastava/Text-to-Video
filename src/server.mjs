import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { ACTIONS, ANIMALS, castNames, PEOPLE, PLACES, PROP_MOVES, PROPS, savedCast, TIMES } from "./library.mjs";
import { examine } from "./doctor.mjs";
import { isIdea } from "./idea.mjs";
import { alive, explain, readJson, saveJson, until } from "./jobs.mjs";
import { addFile, channels, planFilm, saveChannel, STYLES } from "./make.mjs";
import { createImage } from "./media.mjs";
import { openProject, projectDir, ROOT } from "./paths.mjs";
import { cancelRender, renderStatus, startRender } from "./render.mjs";
import { THEMES, videoSchema } from "./schema.mjs";
import { build, check, snapshot } from "./studio.mjs";

const server = new McpServer({ name: "video-studio", version: "0.3.0" });
const project = z.string().describe("Project name, for example how-lightning-works");

const wait = z.number().min(0).max(50).default(40).describe("Seconds to wait for news. The answer comes at once when the work is done");

// These work on a project that is there already. A typing mistake must not start a new, empty one.
const EXISTING = new Set(["images_status", "build_video", "start_render", "render_status", "cancel_render"]);
let lastFailure = "";

// Every failure says what to do next. The same failing call twice in a row gets a plain warning, or a small model may repeat it for ever.
function tool(name, description, inputSchema, fn) {
  server.registerTool(name, { description, inputSchema }, async (args) => {
    const call = JSON.stringify([name, args]);
    try {
      if (EXISTING.has(name)) openProject(args.project);
      const answer = await fn(args);
      lastFailure = "";
      return { content: [{ type: "text", text: JSON.stringify(answer) }] };
    } catch (e) {
      const { error, next } = explain(e), again = call === lastFailure ? "\nThis exact call failed before. Change something, or ask the user." : "";
      lastFailure = call;
      return { isError: true, content: [{ type: "text", text: `${error}${next ? `\nNext: ${next}` : ""}${again}` }] };
    }
  });
}
tool("save_video_plan", "Validate and save the scene plan (video.json) for a project. Call this first, and again after any change.",
  { project, video: videoSchema }, ({ project, video }) => {
    saveJson(join(projectDir(project), "video.json"), video);
    return { saved: true, scenes: video.scenes.length };
  });

tool("plan_from_text", "Draft a complete scene plan from finished narration text and pictures, using fixed rules and no AI. A quick start: improve the plan it returns, then call save_video_plan.",
  { project, text: z.string().describe("The narration, word for word. A short first line becomes the title"), images: z.array(z.string()).default([]).describe("Absolute paths of the user's pictures"),
    format: z.enum(["16:9", "9:16", "1:1"]).optional(), theme: z.enum(Object.keys(THEMES)).optional(),
    channel: z.string().optional().describe("A saved channel whose settings to use"), presenter: z.string().optional().describe("Character who leads the film") },
  ({ project, ...options }) => {
    if (isIdea(options.text)) throw new Error("This text asks for a video. It is not narration, so do not read it aloud. Write 4 to 8 shots yourself, paint them with one create_images call, and use image scenes with move depth, effects (ride, lead, rain, slide and others), cuts swift, look true and music auto:epic or another mood. Add narration only if it helps the story. Then call save_video_plan.");
    return planFilm(project, options);
  });

tool("save_channel", "Save the settings of a series, so later films look and sound the same.",
  { name: z.string(), format: z.enum(["16:9", "9:16", "1:1"]).optional(), voice: z.string().optional(), lang: z.string().optional(), theme: z.enum(Object.keys(THEMES)).optional(),
    music: z.string().optional(), captionStyle: z.enum(["highlight", "plain"]).optional(), style: z.enum(Object.keys(STYLES)).optional(), presenter: z.string().optional() },
  ({ name, ...settings }) => saveChannel(name, settings));

tool("list_library", "Everything a story scene can use: characters, places, times, props and their movements.", {},
  () => ({ characters: castNames(), saved: savedCast(), actions: ACTIONS, places: PLACES, times: TIMES, props: Object.keys(PROPS), propMoves: PROP_MOVES, themes: Object.keys(THEMES), pictureStyles: STYLES, channels: channels() }));

const colour = z.string().regex(/^#[0-9a-f]{6}$/i).optional();
tool("save_character", "Save a named character so it looks the same in every film.",
  { name: z.string().regex(/^[a-z][a-z0-9-]*$/), base: z.enum(Object.keys(PEOPLE)), skin: colour, hair: colour, top: colour, bottom: colour,
    style: z.enum(["short", "long", "bun", "ponytail", "bald"]).optional(), voice: z.string().optional().describe("Kokoro voice, such as af_sky or hm_omega"), glasses: z.boolean().optional(), beard: z.boolean().optional() },
  ({ name, ...look }) => {
    if (PEOPLE[name] || ANIMALS[name]) throw new Error(`${name} is a built-in character. Pick another name.`);
    mkdirSync(join(ROOT, "library"), { recursive: true });
    saveJson(join(ROOT, "library", "characters.json"), { ...savedCast(), [name]: look });
    return { saved: name };
  });

tool("add_image", "Copy an image or video the user supplied into the project. Returns the file name to use in a scene.",
  { project, path: z.string().describe("Absolute path on this computer") }, ({ project, path }) => {
    return { file: addFile(project, path) };
  });

tool("create_image", "Generate a still on this computer, free and without a key. It takes a few minutes. Repeat the same style words and seed across scenes so they match.",
  { project, name: z.string().regex(/^[a-z][a-z0-9-]*$/), prompt: z.string().min(10), seed: z.number().int().min(1).default(7),
    format: z.enum(["16:9", "9:16", "1:1"]).default("16:9"), provider: z.enum(["local", "cloudflare", "nvidia"]).optional() },
  ({ project, ...rest }) => createImage(projectDir(project), rest));

// Painting several shots takes minutes, so it runs as a job. Its state is a file: any agent can read it, also after a restart.
const painting = (project) => join(projectDir(project), "painting.json");
function paintStatus(project) {
  const p = readJson(painting(project));
  if (!p) return { status: "none" };
  const { status, owner, total, startedAt, painted, error } = p;
  if (status === "running" && !alive(owner)) return { status: "interrupted", painted, next: "The program that painted was closed. Call create_images again with the same shots. Finished pictures are kept." };
  const each = painted.length ? (Date.now() - startedAt) / 1000 / painted.length : 50;
  return { status, painted, ...(error ? { error } : {}), ...(status === "running" ? { secondsLeft: Math.round((total - painted.length) * each) } : {}) };
}
tool("create_images", "Paint every shot of a film in one go, in the background. Returns at once; then call images_status. Better than several create_image calls.",
  { project, format: z.enum(["16:9", "9:16", "1:1"]).default("16:9"), style: z.enum(Object.keys(STYLES)).optional().describe("Added to every prompt, so the pictures match"),
    shots: z.array(z.object({ name: z.string().regex(/^[a-z][a-z0-9-]*$/), prompt: z.string().min(10), seed: z.number().int().min(1).optional() })).min(1).max(12) },
  ({ project, format, style, shots }) => {
    if (paintStatus(project).status === "running") throw new Error("Pictures for this project are already being painted.");
    const dir = projectDir(project), job = { status: "running", owner: process.pid, total: shots.length, painted: [], startedAt: Date.now() }, save = () => saveJson(painting(project), job);
    save();
    (async () => {
      for (const [i, s] of shots.entries()) {
        const { file } = await createImage(dir, { name: s.name, prompt: style ? `${s.prompt}, ${STYLES[style]}` : s.prompt, seed: s.seed ?? 7 + i, format });
        job.painted.push({ name: s.name, file });
        save();
      }
      job.status = "done";
    })().catch((e) => { job.status = "failed"; job.error = explain(e).error; }).finally(save);
    return paintStatus(project);
  });

tool("images_status", "How far create_images is, with the file name of each finished picture.", { project, wait },
  ({ project, wait }) => until(() => paintStatus(project), (s) => s.status === "running", wait));

tool("build_video", "Narrate new lines, compile the scenes, run the checks and take one still per scene. Look at the stills before rendering.",
  { project }, async ({ project }) => {
    const built = await build(project);
    return { ...built, check: await check(project), stills: await snapshot(project, built.timeline) };
  });

tool("start_render", "Start rendering to MP4 and return at once. Use draft for review and delivery for the final file.",
  { project, quality: z.enum(["draft", "looks", "delivery"]).default("draft") }, ({ project, quality }) => {
    if (!existsSync(join(projectDir(project), "index.html"))) throw new Error(`${project} is not built yet.`);
    if (["running", "waiting"].includes(renderStatus(project).status)) throw new Error("A render of this project is already running.");
    startRender(project, quality);
    return renderStatus(project);
  });

tool("render_status", "Progress of the latest render, and the file path once it is done. notes lists anything odd in the finished film, such as a black or silent part: look at those moments and fix them.", { project, wait },
  ({ project, wait }) => until(() => renderStatus(project), (s) => ["running", "waiting"].includes(s.status), wait));

tool("cancel_render", "Stop the render that is running.", { project }, ({ project }) => ({ stopped: cancelRender(project) }));

tool("check_studio", "What is installed, what is missing and what is running. Call it when something does not work.", {}, () => examine());
await server.connect(new StdioServerTransport());
