// Installs everything the studio needs. Safe to run again: finished parts are skipped.
// On Windows the tools go in tools/ inside this folder, so nothing needs admin rights.
// Every download is pinned to one version and checked against its published SHA-256.
import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, createReadStream, existsSync, mkdirSync, readdirSync, renameSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const win = process.platform === "win32";
const noImages = process.argv.includes("--no-images");
const python = join(root, ".venv", win ? "Scripts/python.exe" : "bin/python");
const tools = join(root, "tools"), models = join(root, "models");
for (const d of [tools, models]) mkdirSync(d, { recursive: true });

const run = (cmd, args, env = {}) => new Promise((ok, fail) => {
  const p = spawn(cmd, args, { cwd: root, stdio: "inherit", env: { ...process.env, ...env } });
  p.on("error", fail);
  p.on("exit", (code) => (code === 0 ? ok() : fail(new Error(`${cmd} stopped with code ${code}`))));
});

async function sha256(file) {
  const h = createHash("sha256");
  for await (const chunk of createReadStream(file)) h.update(chunk);
  return h.digest("hex");
}

async function download(url, out, sha) {
  if (existsSync(out)) return;
  console.log(`Downloading ${out.slice(root.length + 1)}`);
  // curl ships with Windows 10+, macOS and Linux, and can resume a broken download.
  await run(win ? "curl.exe" : "curl", ["-fL", "-sS", "-C", "-", "--retry", "5", "--retry-delay", "3", "-o", `${out}.part`, url]);
  if (sha && (await sha256(`${out}.part`)) !== sha) {
    rmSync(`${out}.part`);
    throw new Error(`${url} did not match its checksum, so it was deleted. Run setup again.`);
  }
  renameSync(`${out}.part`, out);
}

// Downloads a zip into tools/<name>, dropping a single wrapping folder if there is one.
async function unzip(name, probe, url, sha) {
  const dir = join(tools, name);
  if (existsSync(join(dir, probe))) return;
  const zip = join(tools, `${name}.zip`), tmp = join(tools, `${name}.tmp`);
  await download(url, zip, sha);
  rmSync(tmp, { recursive: true, force: true });
  mkdirSync(tmp);
  await run("tar", ["-xf", zip, "-C", tmp]);
  const inside = readdirSync(tmp);
  rmSync(dir, { recursive: true, force: true });
  if (inside.length === 1 && !inside[0].includes(".exe")) { renameSync(join(tmp, inside[0]), dir); rmSync(tmp, { recursive: true }); }
  else renameSync(tmp, dir);
  rmSync(zip);
}

async function pythonAndVoice() {
  if (!existsSync(python)) {
    if (win) {
      await unzip("uv", "uv.exe", "https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip",
        "4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f");
      await run(join(tools, "uv", "uv.exe"), ["venv", ".venv", "--python", "3.12", "--managed-python", "--seed"],
        { UV_PYTHON_INSTALL_DIR: join(tools, "python"), UV_CACHE_DIR: join(tools, "uv-cache") });
    } else await run(process.env.PYTHON || "python3", ["-m", "venv", ".venv"]);
  }
  await run(python, ["-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", "requirements.txt"]);
}

// A second set of voices (OpenRAIL-M, 0.4 GB), only with --second-voice.
const supertonic = "https://huggingface.co/Supertone/supertonic-3/resolve/3cadd1ee6394adea1bd021217a0e650ede09a323";
const SECOND = !process.argv.includes("--second-voice") ? {} : {
  "LICENSE": undefined,
  "onnx/duration_predictor.onnx": "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db",
  "onnx/text_encoder.onnx": "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff",
  "onnx/unicode_indexer.json": "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f",
  "onnx/vector_estimator.onnx": "883ac868ea0275ef0e991524dc64f16b3c0376efd7c320af6b53f5b780d7c61c",
  "voice_styles/F1.json": "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2",
  "voice_styles/F2.json": "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6",
  "voice_styles/F3.json": "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab",
  "voice_styles/F4.json": "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b",
  "voice_styles/F5.json": "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d",
  "voice_styles/M1.json": "e35604687f5d23694b8e91593a93eec0e4eca6c0b02bb8ed69139ab2ea6b0a5b",
  "voice_styles/M2.json": "b76cbf62bac707c710cf0ae5aba5e31eea1a6339a9734bfae33ab98499534a50",
  "voice_styles/M3.json": "ea1ac35ccb91b0d7ecad533a2fbd0eec10c91513d8951e3b25fbba99954e159b",
  "voice_styles/M4.json": "ca8eefad4fcd989c9379032ff3e50738adc547eeb5e221b82593a6d7b3bac303",
  "voice_styles/M5.json": "dd22b92740314321f8ae11c5e87f8dd60d060f15dd3a632b5adf77f471f77af2",
  "onnx/vocoder.onnx": "085de76dd8e8d5836d6ca66826601f615939218f90e519f70ee8a36ed2a4c4ba", // last, because the studio looks for this one
};
async function secondVoice() {
  if (Object.keys(SECOND).length) for (const d of ["onnx", "voice_styles"]) mkdirSync(join(models, "supertonic3", d), { recursive: true });
  for (const [file, sha] of Object.entries(SECOND)) await download(`${supertonic}/${file}`, join(models, "supertonic3", ...file.split("/")), sha);
}

const kokoro = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0";
const jobs = [
  pythonAndVoice(),
  secondVoice(),
  download(`${kokoro}/kokoro-v1.0.int8.onnx`, join(models, "kokoro-v1.0.int8.onnx")),
  download(`${kokoro}/voices-v1.0.bin`, join(models, "voices-v1.0.bin")),
  // Depth model (Apache-2.0): turns a flat picture into a moving 3D-style shot.
  download("https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model_quantized.onnx",
    join(models, "depth-small.onnx"), "fcf51f1b230362b28690bb9d1809bf0431f29cad20534e3f589bd7285547f20d"),
];
if (win) {
  jobs.push(unzip("ffmpeg", "bin/ffmpeg.exe", "https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip",
    "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd"));
  if (!noImages) jobs.push(
    unzip("sd", "sd-cli.exe", "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1307-0a45f1e/sd-master-0a45f1e-bin-win-vulkan-x64.zip",
      "c5243240d92027d2b59e835e8e863d83bfad5494b2ba551707189767ef56b8f8"),
    // Image model (CreativeML OpenRAIL-M): runs on this computer, no key and no limit.
    download("https://huggingface.co/haven-ai-companion/dreamshaper8-lcm-gguf/resolve/56ac67e016b599c1eaf5be04e68980ff6bbdfa32/DreamShaper8_LCM_q8_0.gguf",
      join(models, "dreamshaper8-lcm-q8.gguf"), "dd06826d1eca711efa38190395a5ee949d0427fc6422c39433358a815e5b066c"));
} else for (const tool of ["ffmpeg", "ffprobe"]) {
  try { execFileSync(tool, ["-version"], { stdio: "ignore" }); }
  catch { console.error(`${tool} is missing. Install FFmpeg and run this again.`); process.exitCode = 1; }
}

const failed = (await Promise.allSettled(jobs)).filter((r) => r.status === "rejected");
if (!existsSync(join(root, ".env"))) copyFileSync(join(root, ".env.example"), join(root, ".env"));
if (failed.length) {
  for (const f of failed) console.error(`Problem: ${f.reason.message}`);
  console.error("Run setup again to continue from here.");
  process.exit(1);
}
console.log("Everything is installed.");
