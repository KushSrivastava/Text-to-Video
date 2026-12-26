import { existsSync, mkdirSync, readdirSync } from "node:fs";
import { delimiter, dirname, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

// Tools installed by setup live in tools/, so nothing has to be on the system PATH.
process.env.PATH = [join(ROOT, "tools", "ffmpeg", "bin"), dirname(process.execPath), process.env.PATH].join(delimiter);
process.env.HYPERFRAMES_NO_TELEMETRY ??= "1";
process.env.HYPERFRAMES_NO_WARM_CHECK ??= "1"; // otherwise a hidden browser holds memory for five minutes
// HyperFrames only uses an FFmpeg inside the project when it is named outright.
for (const tool of ["ffmpeg", "ffprobe"]) {
  const file = join(ROOT, "tools", "ffmpeg", "bin", `${tool}.exe`);
  if (existsSync(file)) process.env[`HYPERFRAMES_${tool.toUpperCase()}_PATH`] ??= file;
}
export const PYTHON = process.env.STUDIO_PYTHON || join(ROOT, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");

const named = (name) => { if (!/^[a-z0-9][a-z0-9-]*$/.test(name)) throw new Error("Project names use lowercase letters, digits and dashes"); };

// For steps that need a project to exist. A typing mistake must not start a new, empty one.
export function openProject(name) {
  named(name);
  const all = join(ROOT, "projects");
  if (existsSync(join(all, name))) return name;
  const words = name.split("-").filter((w) => w.length > 2);
  const near = existsSync(all) ? readdirSync(all, { withFileTypes: true }).filter((e) => e.isDirectory() && words.some((w) => e.name.includes(w))).map((e) => e.name).slice(0, 4) : [];
  throw new Error(`There is no project called ${name}.${near.length ? ` Did you mean ${near.join(" or ")}?` : ""}`);
}

export function projectDir(name) {
  named(name);
  const dir = join(ROOT, "projects", name);
  mkdirSync(join(dir, "assets"), { recursive: true });
  return dir;
}

// Keeps every asset path inside the project's assets folder.
export function asset(dir, file, mustExist = true) {
  const base = join(dir, "assets");
  const full = resolve(base, file.replace(/^assets\//, ""));
  if (!full.startsWith(base + sep)) throw new Error(`Asset is outside the project: ${file}`);
  if (mustExist && !existsSync(full)) throw new Error(`Missing asset: ${file}`);
  return full;
}
