import { existsSync, mkdirSync } from "node:fs";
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

export function projectDir(name) {
  if (!/^[a-z0-9][a-z0-9-]*$/.test(name)) throw new Error("Project names use lowercase letters, digits and dashes");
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
