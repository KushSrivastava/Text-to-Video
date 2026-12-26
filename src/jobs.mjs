// Taking turns, files that are never half written, and errors that say what to do next.
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, utimesSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { ROOT } from "./paths.mjs";

const pause = (ms) => new Promise((r) => setTimeout(r, ms));
export const alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; } };

// On Windows a virus scanner often holds a fresh file for a moment. Waiting a little is all it needs.
const HELD = ["EPERM", "EACCES", "EBUSY"];
export function move(from, to) {
  for (let i = 0; ; i++) {
    try { return renameSync(from, to); } catch (e) {
      if (!HELD.includes(e.code) || i === 6) throw e;
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 50 * 2 ** i);
    }
  }
}

// Another program may read the file at any moment, so it changes in one step.
export function saveJson(file, data) {
  const part = `${file}.${process.pid}.part`;
  writeFileSync(part, JSON.stringify(data, null, 2));
  move(part, file);
}
export function readJson(file) { try { return JSON.parse(readFileSync(file, "utf8")); } catch { return undefined; } }

// Painting, moving pictures and rendering each fill a laptop on their own. Every agent and the page take turns,
// even when they are different programs. The one at work touches the file every few seconds to show it is alive.
export async function turn(label, work, { stopped = () => false, waiting = () => {}, resumed = () => {}, lock = join(ROOT, "projects", ".turn.json"), look = 500 } = {}) {
  const me = { pid: process.pid, label, token: randomUUID() };
  mkdirSync(dirname(lock), { recursive: true });
  let seen = 0, quiet = 0, told = false;
  for (let refused = 0; ;) {
    if (stopped()) throw new Error("Stopped.");
    try { writeFileSync(lock, JSON.stringify(me), { flag: "wx" }); break; } catch (e) {
      if (e.code !== "EEXIST" && (!HELD.includes(e.code) || ++refused > 20)) throw e;
    }
    const other = readJson(lock);
    let touched = 0;
    try { touched = statSync(lock).mtimeMs; } catch { continue; } // it was just released
    // Counting looks instead of minutes keeps this right when the laptop slept in between.
    quiet = touched === seen ? quiet + 1 : 0;
    seen = touched;
    if (quiet > 60 || (other && !alive(other.pid))) {
      const old = `${lock}.${me.token}`;
      try { renameSync(lock, old); } catch { continue; }
      // Somebody else may have taken the turn a moment before. Then it goes back.
      if (other && readJson(old)?.token !== other.token && !existsSync(lock)) renameSync(old, lock); else rmSync(old, { force: true });
      continue;
    }
    if (!told && other) { told = true; waiting(other.label); }
    await pause(look);
  }
  if (told) resumed();
  const beat = setInterval(() => { try { utimesSync(lock, new Date(), new Date()); } catch { /* the next beat tries again */ } }, 5000);
  beat.unref();
  try { return await work(); } finally {
    clearInterval(beat);
    if (readJson(lock)?.token === me.token) rmSync(lock, { force: true, maxRetries: 5 });
  }
}

// Asks again until the answer changes or the time is up, so an agent does not spend a whole turn on each question.
export async function until(ask, busy, seconds) {
  const end = Date.now() + seconds * 1000;
  let answer = ask();
  while (busy(answer) && Date.now() < end) { await pause(500); answer = ask(); }
  return answer;
}

// What went wrong, in one line, and what to do about it.
const ADVICE = [
  [/no project called/i, "Use one of the names in this message, or start a new project with save_video_plan."],
  [/no free writing model/i, "The user can add one, see README.md. Or write the words yourself: nothing else in the studio needs a model."],
  [/is not built yet/i, "Call build_video first."],
  [/has no plan yet|video\.json/i, "Call save_video_plan with every scene, then build_video."],
  [/missing asset/i, "Add the file with add_image, or paint it with create_images, and use the file name that comes back."],
  [/is drawn, so write/i, "Write that file first. Copy the structure of projects/demo/compositions/strike.html."],
  [/unknown character|unknown prop|unknown music/i, "Call list_library and use a name from it."],
  [/second voice engine/i, "Use a Kokoro voice, or ask the user to run setup.bat --second-voice (0.4 GB, free)."],
  [/no space left|ENOSPC/i, "The disk is full. Tell the user. Do not try again."],
  [/could not be painted|out of memory|bad allocation|cannot allocate/i, "The computer is short of memory. Ask the user to close other programs, then try again once."],
  [/not installed|no module named|spawn .* ENOENT/i, "A part of the studio is missing. Ask the user to run setup.bat, then try again."],
  [/no such file|not a supported file/i, "Check the path with the user. It must be a full path to a picture, video or sound on this computer."],
  [/already (running|being painted)/i, "Wait for it with render_status or images_status."],
  [/timed out|fetch failed|answered (429|5\d\d)/i, "The service did not answer. Try again in a minute, or use the local provider."],
];
export function explain(e) {
  // A failed program puts its whole command line in the message. Its last line of output says what happened.
  const said = String(e?.stderr ?? "").trim().split(/\r?\n/).filter((l) => l.trim());
  let text = said.length ? said.at(-1).trim() : String(e?.message ?? e).trim();
  const gone = /ENOENT: no such file or directory, \w+ '([^']+)'/.exec(text);
  if (gone) text = `There is no such file: ${gone[1]}`;
  text = text.replace(/^(?:\w*Error|SystemExit): /, "").slice(0, 900);
  return { error: text, next: ADVICE.find(([re]) => re.test(text) || re.test(String(e?.message ?? "")))?.[1] };
}
