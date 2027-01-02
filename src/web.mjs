// A page on this computer only: paste text, drop pictures, get a film. No account, nothing uploaded.
import { spawn } from "node:child_process";
import { createReadStream, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { explain } from "./jobs.mjs";
import { PEOPLE, savedCast } from "./library.mjs";
import { channels, isScene, makeFilm, newName, outline, saveChannel, STYLES, understand } from "./make.mjs";
import { asset, projectDir, ROOT } from "./paths.mjs";
import { cancelRender, outputFile, renderStatus } from "./render.mjs";
import { MOODS, THEMES } from "./schema.mjs";
import { write, writers } from "./writer.mjs";

const PORT = Number(process.env.STUDIO_PORT || 4321), LIMIT = 80 * 1024 * 1024;
const page = join(ROOT, "src", "web.html"), projects = join(ROOT, "projects");
let job = { status: "idle" }, writer;
// Who can write words for free, looked up beside the page so that it never waits for the answer.
const findWriter = () => { writers().then(({ list: [w] }) => { writer = w && { where: w.name, model: w.models[0] }; }).catch(() => {}); return writer; };

const VOICES = ["af_heart", "af_bella", "am_michael", "am_puck", "bf_emma", "bm_george", "hf_alpha", "hm_omega"];
const pick = (value, allowed, fallback) => (allowed.includes(value) ? value : fallback);
function options(b) {
  const voice = pick(b.voice, VOICES, undefined);
  const lang = !voice ? undefined : voice.startsWith("h") ? "hi" : voice.startsWith("b") ? "en-gb" : "en-us";
  return { mode: pick(b.mode, ["auto", "speak", "scene"], "auto"), text: String(b.text ?? "").slice(0, 60_000), title: String(b.title ?? "").slice(0, 120), format: pick(b.format, ["16:9", "9:16", "1:1"], "16:9"), voice, lang,
    theme: pick(b.theme, Object.keys(THEMES), "classic"), music: pick(b.music, ["auto", ...Object.keys(MOODS).map((m) => `auto:${m}`), "none"], "auto"),
    captions: b.captions !== "none", captionStyle: b.captions === "plain" ? "plain" : "highlight", style: pick(b.style, Object.keys(STYLES), "storybook"),
    presenter: pick(b.presenter, [...Object.keys(PEOPLE), ...Object.keys(savedCast())], undefined), quality: pick(b.quality, ["draft", "delivery"], "delivery"), pictures: Math.min(6, Math.max(0, Number(b.pictures) || 0)) };
}

async function body(req) {
  const parts = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > LIMIT) throw new Error("The pictures are larger than 60 MB together. Use smaller ones."); parts.push(c); }
  return JSON.parse(Buffer.concat(parts).toString("utf8"));
}

// The best finished film of a project.
const filmFile = (name) => ["delivery", "looks", "draft"].map((q) => outputFile(join(projects, name), q)).find(existsSync);

function films() {
  if (!existsSync(projects)) return [];
  return readdirSync(projects).flatMap((name) => [filmFile(name)].filter(Boolean).map((file) => {
    let title = name;
    try { title = JSON.parse(readFileSync(join(projects, name, "video.json"), "utf8")).title; } catch { /* keep the folder name */ }
    const s = statSync(file);
    const has = (f) => existsSync(join(projects, name, f));
    return { name, title, editable: has("request.json"), subtitles: has("renders/subtitles.srt"), thumbnail: has("renders/thumbnail.jpg"), made: s.mtimeMs, megabytes: +(s.size / 1e6).toFixed(1), url: `/films/${name}?v=${Math.round(s.mtimeMs)}` };
  })).sort((a, b) => b.made - a.made);
}

async function start(b) {
  const asked = options(b);
  let o, first;
  // The place is taken before the first wait, so a second click cannot start another film.
  job = { status: "running", stage: "Reading your text", startedAt: Date.now() };
  try {
    o = await understand(asked);
    first = outline(o); // checks the text before anything is written
    if (job.stopped) throw new Error("Stopped.");
  } catch (e) { job = { status: "idle" }; throw e; }
  const name = newName(first.title), temp = mkdtempSync(join(tmpdir(), "studio-"));
  const images = (Array.isArray(b.images) ? b.images : []).slice(0, 40).map((img, i) => {
    const file = join(temp, `${String(img.name ?? "picture").replace(/[^\p{L}\p{M}\p{N}. _-]/gu, "").replace(/\.\w+$/, "") || "picture"}-${i + 1}.${pick(String(img.name ?? "").split(".").at(-1).toLowerCase(), ["png", "jpg", "jpeg", "webp"], "png")}`);
    writeFileSync(file, Buffer.from(String(img.data ?? ""), "base64"));
    return file;
  });
  job = { status: "running", project: name, title: first.title, stage: "Starting", startedAt: Date.now() };
  makeFilm(name, { ...o, images }, (stage, left) => { job = { ...job, stage, readyAt: left ? Date.now() + left * 1000 : undefined, rendering: stage.startsWith("Rendering") }; }, () => job.stopped)
    .then((r) => { job = { ...job, status: "done", seconds: r.seconds, notes: r.notes, took: Math.round((Date.now() - job.startedAt) / 1000), url: `/films/${name}?v=${Date.now()}` }; })
    .catch((e) => { if (!job.stopped) console.error(e); job = { ...job, status: "failed", error: explain(e).error }; })
    .finally(() => rmSync(temp, { recursive: true, force: true }));
  return job;
}

// The text, settings and pictures of an earlier film, to change and make again.
function reopen(name) {
  const dir = films().some((f) => f.name === name) && projectDir(name);
  if (!dir || !existsSync(join(dir, "request.json"))) throw new Error("That video was not made on this page, so it cannot be reopened here.");
  const { images = [], ...rest } = JSON.parse(readFileSync(join(dir, "request.json"), "utf8"));
  return { ...rest, captions: rest.captions === false ? "none" : rest.captionStyle ?? "highlight",
    images: images.map((f) => ({ name: f.replace(/-\d+(\.\w+)$/, "$1"), data: readFileSync(asset(dir, f)).toString("base64") })) };
}

function sendExtra(res, name, file, type) {
  const full = join(projects, name, "renders", file);
  if (!films().some((f) => f.name === name) || !existsSync(full)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "Content-Type": type, "Content-Disposition": `attachment; filename="${name}-${file}"` });
  res.end(readFileSync(full));
}

function sendFilm(req, res, name) {
  const film = films().find((f) => f.name === name);
  if (!film) { res.writeHead(404); return res.end(); }
  const file = filmFile(name), size = statSync(file).size;
  const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? "");
  let from = 0, to = size - 1;
  if (m && (m[1] || m[2])) { from = m[1] ? Number(m[1]) : Math.max(0, size - Number(m[2])); if (m[1] && m[2]) to = Math.min(to, Number(m[2])); }
  if (from > to) { res.writeHead(416, { "Content-Range": `bytes */${size}` }); return res.end(); }
  res.writeHead(m ? 206 : 200, { "Content-Type": "video/mp4", "Accept-Ranges": "bytes", "Content-Length": to - from + 1, ...(m ? { "Content-Range": `bytes ${from}-${to}/${size}` } : {}) });
  createReadStream(file, { start: from, end: to }).on("error", () => res.destroy()).pipe(res);
}

const server = createServer(async (req, res) => {
  const json = (code, data) => { res.writeHead(code, { "Content-Type": "application/json" }); res.end(JSON.stringify(data)); };
  // Only this computer's own page may talk to the studio, not other websites open in the browser.
  const hosts = [`localhost:${PORT}`, `127.0.0.1:${PORT}`];
  if (!hosts.includes(req.headers.host) || (req.headers.origin && !hosts.some((h) => req.headers.origin === `http://${h}`))) return json(403, { error: "Open the studio from this computer." });
  const { pathname } = new URL(req.url, `http://${hosts[0]}`);
  try {
    if (req.method === "GET" && pathname === "/") { res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); return res.end(readFileSync(page)); }
    if (req.method === "GET" && pathname === "/api/state") {
      const live = job.status === "running" && job.rendering ? { ...job, percent: renderStatus(job.project).percent ?? 0 } : job;
      return json(200, { job: live, films: films(), examples: JSON.parse(readFileSync(join(ROOT, "examples", "scripts.json"), "utf8")), channels: channels(), people: [...Object.keys(savedCast()), ...Object.keys(PEOPLE)], styles: Object.keys(STYLES), writer: findWriter(), painter: existsSync(join(ROOT, "models", "dreamshaper8-lcm-q8.gguf")) });
    }
    const extra = req.method === "GET" && /^\/(open|subtitles|thumbnail)\/([a-z0-9-]+)$/.exec(pathname);
    if (extra?.[1] === "open") return json(200, reopen(extra[2]));
    if (extra?.[1] === "subtitles") return sendExtra(res, extra[2], "subtitles.srt", "application/x-subrip");
    if (extra) return sendExtra(res, extra[2], "thumbnail.jpg", "image/jpeg");
    if (req.method === "GET" && pathname.startsWith("/films/")) return sendFilm(req, res, pathname.slice(7));
    if (req.method === "POST" && req.headers["content-type"] === "application/json") {
      if (pathname === "/api/plan") { const o = await understand(options(await body(req))); return json(200, { ...outline(o), scene: isScene(o) }); }
      if (pathname === "/api/write") { const b = await body(req); return json(200, await write({ topic: b.text, lang: String(b.voice ?? "").startsWith("h") ? "hi" : "en" })); }
      if (pathname === "/api/channel") { const b = await body(req); return json(200, saveChannel(b.name, options(b))); }
      if (pathname === "/api/stop") { if (job.status === "running") { job = { ...job, stopped: true, stage: "Stopping" }; if (job.project) cancelRender(job.project); } return json(200, {}); }
      if (pathname === "/api/make") {
        const b = await body(req);
        if (job.status === "running") return json(409, { error: "A film is already being made. Wait for it to finish." });
        return json(202, await start(b));
      }
    }
    json(404, { error: "Not found" });
  } catch (e) { json(400, { error: e.message }); }
});

const open = () => { if (process.platform === "win32" && !process.argv.includes("--no-open")) spawn("cmd", ["/c", "start", "", `http://localhost:${PORT}`], { stdio: "ignore" }); };
server.on("error", (e) => {
  if (e.code !== "EADDRINUSE") throw e;
  console.log(`Something is already using port ${PORT}. If that is the studio, it is at http://localhost:${PORT}`);
  open();
});
server.listen(PORT, "127.0.0.1", () => { console.log(`The studio is open at http://localhost:${PORT}\nKeep this window open while you use it.`); open(); });