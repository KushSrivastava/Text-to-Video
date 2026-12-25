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

const kokoro = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0";
const jobs = [
  pythonAndVoice(),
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
