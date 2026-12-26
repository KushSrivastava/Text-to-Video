import { readFileSync } from "node:fs";
import { basename, extname } from "node:path";
import { parseArgs } from "node:util";
import { makeFilm, newName } from "./make.mjs";
import { renderStatus, startRender } from "./render.mjs";
import { build, check, snapshot } from "./studio.mjs";

const { values: o, positionals: [cmd, name, quality = "draft"] } = parseArgs({
  allowPositionals: true,
  options: { image: { type: "string", multiple: true }, format: { type: "string" }, theme: { type: "string" }, voice: { type: "string" },
    music: { type: "string" }, title: { type: "string" }, pictures: { type: "string" }, quality: { type: "string" }, name: { type: "string" },
    style: { type: "string" }, channel: { type: "string" }, presenter: { type: "string" }, mode: { type: "string" } },
});
if (!["make", "build", "check", "snapshot", "render"].includes(cmd) || !name) {
  console.error(`Usage:
  studio make script.txt [--image a.jpg --image b.png] [--format 16:9|9:16|1:1] [--pictures 2]
                         [--theme classic|ocean|berry|forest|paper] [--music auto|auto:calm|auto:happy|auto:curious|auto:epic|none]
                         [--voice af_heart] [--presenter teacher] [--style storybook|watercolour|papercut|clay|cartoon3d|cinematic|sketch]
                         [--mode auto|speak|scene] [--channel "My channel"] [--title "..."] [--name my-film] [--quality draft|delivery]
  studio <build|check|snapshot> <project>
  studio render <project> [draft|looks|delivery]`);
  process.exit(2);
}
process.on("uncaughtException", (e) => { console.error(e.message); process.exit(1); });
let result;
if (cmd === "make") {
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