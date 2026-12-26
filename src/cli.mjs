import { readFileSync } from "node:fs";
import { basename, extname } from "node:path";
import { parseArgs } from "node:util";
import { examine } from "./doctor.mjs";
import { explain } from "./jobs.mjs";
import { makeFilm, newName } from "./make.mjs";
import { openProject } from "./paths.mjs";
import { renderStatus, startRender } from "./render.mjs";
import { build, check, snapshot } from "./studio.mjs";
import { write } from "./writer.mjs";

const { values: o, positionals: [cmd, name, quality = "draft"] } = parseArgs({
  allowPositionals: true,
  options: { image: { type: "string", multiple: true }, format: { type: "string" }, theme: { type: "string" }, voice: { type: "string" },
    music: { type: "string" }, title: { type: "string" }, pictures: { type: "string" }, quality: { type: "string" }, name: { type: "string" },
    style: { type: "string" }, channel: { type: "string" }, presenter: { type: "string" }, mode: { type: "string" }, seconds: { type: "string" } },
});
if (cmd !== "doctor" && (!["make", "write", "build", "check", "snapshot", "render"].includes(cmd) || !name)) {
  console.error(`Usage:
  studio make script.txt [--image a.jpg --image b.png] [--format 16:9|9:16|1:1] [--pictures 2]
                         [--theme classic|ocean|berry|forest|paper] [--music auto|auto:calm|auto:happy|auto:curious|auto:epic|none]
                         [--voice af_heart] [--presenter teacher] [--style storybook|watercolour|papercut|clay|cartoon3d|cinematic|sketch]
                         [--mode auto|speak|scene] [--channel "My channel"] [--title "..."] [--name my-film] [--quality draft|delivery]
  studio write "How volcanoes work" [--seconds 45]     words from a free writing model, see README.md
  studio doctor                                        what is installed, missing and running
  studio <build|check|snapshot> <project>
  studio render <project> [draft|looks|delivery]`);
  process.exit(2);
}
process.on("uncaughtException", (e) => { const { error, next } = explain(e); console.error(next ? `${error}\n${next}` : error); process.exit(1); });
let result;
if (!["doctor", "write", "make"].includes(cmd)) openProject(name); // a mistyped name must not start a new, empty project
if (cmd === "doctor") result = await examine();
else if (cmd === "write") { console.log((await write({ topic: name, seconds: o.seconds })).text); process.exit(0); }
else if (cmd === "make") {
  const { image = [], pictures, name: wanted, ...rest } = o;
  const project = wanted ?? newName(o.title ?? basename(name, extname(name)));
  result = await makeFilm(project, { ...rest, text: readFileSync(name, "utf8").replace(/^\uFEFF/, ""), images: image, pictures: pictures === undefined ? undefined : Number(pictures) }, (s) => console.error(s));
} else if (cmd === "check") result = await check(name);
else {
  result = await build(name);
  if (cmd === "snapshot") result = await snapshot(name, result.timeline);
  if (cmd === "render") { await startRender(name, quality); result = renderStatus(name); }
}
console.log(JSON.stringify(result, null, 2));
if (result.ok === false || result.status === "failed") process.exit(1);