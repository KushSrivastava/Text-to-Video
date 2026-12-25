// Turns plain text and pictures into a scene plan with fixed rules, so a film needs no agent,
// no AI service and no internet. An agent can still write a richer plan by hand.
import { castNames, voiceOf } from "./library.mjs";
import { videoSchema } from "./schema.mjs";

// First match wins for places. Props and people collect every match, up to a limit.
const PLACE_WORDS = [
  ["meadow", /\b(walk\w*|way|went|going|r[ua]n\w*) (back )?home\b/i],
  ["farm", /\b(near|outside|behind|beside) (a|the|his|her|their|my) (house|home|hut)\b|घर के (पास|बाहर|पीछे)/i],
  ["underwater", /\b(underwater|ocean|sea|fish|whale|shark|coral|submarine)|समुद्र|मछली/i],
  ["moon", /\b(on the moon|lunar|moon landing)\b/i],
  ["space", /\b(space|planets?|galax\w+|orbits?|stars|solar system|universe|astronauts?|comets?|asteroids?|satellites?|mars|jupiter|saturn)\b|अंतरिक्ष|ग्रह/i],
  ["hospital", /\b(hospital|doctors?|patients?|nurses?|vaccin\w+|medicines?|disease|virus\w*|bacteria|germs?|immune|antibod\w+|infection)\b|डॉक्टर|अस्पताल|बीमारी|दवा/i],
  ["lab", /\b(lab|laboratory|scientists?|experiments?|chemicals?|molecules?|atoms?|electrons?|cells?|dna)\b|वैज्ञानिक|प्रयोग/i],
  ["classroom", /\b(schools?|class|classroom|teachers?|students?|lessons?|learn\w*|exams?)\b|स्कूल|पाठशाला|शिक्षक|छात्र/i],
  ["palace", /\b(kings?|queens?|palace|kingdom|castle|emperor|prince\w*)\b|राजा|रानी|महल/i],
  ["snow", /\b(snow\w*|ice|icy|winter|arctic|polar|glaciers?|frozen)\b|बर्फ/i],
  ["beach", /\b(beach|coast|shore|island|waves|sail\w*|boats?|ships?)\b/i],
  ["desert", /\b(deserts?|camels?|dunes?|drought)\b|रेगिस्तान/i],
  ["mountains", /\b(mountains?|hills?|climb\w*|volcano\w*|rivers?|valley)\b|पहाड़|नदी/i],
  ["forest", /\b(forests?|jungle|woods|trees|lions?|wild|animals?)\b|जंगल|शेर/i],
  ["farm", /\b(farm\w*|crops?|harvest|soil|village|cows?|wheat|seeds?)\b|किसान|खेत|गाँव|गांव/i],
  ["kitchen", /\b(kitchen|cook\w*|recipe|bak(e|ing)|meals?)\b|रसोई/i],
  ["office", /\b(office|business|compan\w+|money|bank\w*|invest\w*|market|sales|computers?|software|internet|data|code)\b|पैसा|पैसे/i],
  ["city", /\b(city|cities|streets?|traffic|cars?|buildings?|factor(y|ies)|pollution|towns?|shops?|trains?)\b|शहर|सड़क/i],
  ["home", /\b(home|house|family|bed\w*|mother|father|parents?|sleep\w*)\b|घर|माँ|परिवार/i],
];
const PROP_WORDS = [
  ["idea", /\b(ideas?|invent\w*|discover\w*|bulb)\b/i, "pulse"], ["rocket", /\b(rockets?|launch\w*|spaceship)\b/i, "launch"],
  ["moon", /\bmoon(light)?\b|चाँद|चांद/i, "float"], ["earth", /\b(earth|world|globe|planet)\b|पृथ्वी|दुनिया|धरती/i, "spin"], ["sun", /\b(sun|sunlight|sunny|solar)\b|सूरज|सूर्य|गर्मी|धूप/i, "spin"],
  ["rain", /\b(rain\w*|storms?|clouds?)\b|बारिश|वर्षा|बादल/i, "float"], ["lightning", /\b(lightning|thunder|electric\w*|energy|power)\b|बिजली/i, "pulse"],
  ["water", /\b(water|drops?|drink\w*|liquid|vapou?r)\b|पानी|जल/i, "float"], ["fire", /\b(fires?|burn\w*|heat|hot|flames?)\b|आग/i, "pulse"],
  ["germ", /\b(virus\w*|germs?|bacteria|infection|disease)\b|वायरस/i, "float"], ["shield", /\b(protect\w*|immune|antibod\w+|safe\w*|defen[cs]e|secur\w+)\b|सुरक्षा/i, "pulse"],
  ["medicine", /\b(medicines?|vaccin\w+|pills?|treatment)\b|दवा/i, "float"], ["heart", /\b(hearts?|love|blood|kind\w*|health\w*)\b|दिल|प्यार/i, "pulse"],
  ["brain", /\b(brains?|think\w*|memory|mind)\b|दिमाग/i, "pulse"], ["book", /\b(books?|read\w*|stor(y|ies)|stud(y|ies))\b|किताब|कहानी/i, "float"],
  ["computer", /\b(computers?|software|internet|website|code|laptop|ai)\b|कंप्यूटर/i, "still"], ["phone", /\b(phones?|mobile|app|call)\b|फोन|मोबाइल/i, "pulse"],
  ["money", /\b(money|coins?|rich|bank\w*|sav(e|ing)|price|pay\w*|cost)\b|पैसा|पैसे|धन/i, "drop"], ["chart", /\b(grow(th|s|ing)?|increase\w*|rise|rising|profit|percent)\b/i, "grow"],
  ["battery", /\b(batter(y|ies)|charg\w+)\b/i, "pulse"], ["gear", /\b(machines?|engines?|work(s|ing)|process|robots?)\b|मशीन/i, "spin"],
  ["clock", /\b(times?|hours?|minutes?|clock|late|wait\w*)\b|समय/i, "pulse"], ["food", /\b(food|fruit|apples?|eat\w*|hungry|meals?)\b|खाना|फल|सेब/i, "drop"],
  ["plant", /\b(plants?|flowers?|seeds?|leaf|leaves|photosynthesis|crops?)\b|पौधा|पौधे|फूल|बीज/i, "grow"], ["tree", /\b(trees?)\b|पेड़/i, "grow"],
  ["car", /\b(cars?|traffic|driv\w+)\b|गाड़ी|कार /i, "drive"], ["train", /\b(trains?|railway)\b|ट्रेन|रेल/i, "drive"],
  ["plane", /\b(planes?|flights?|airport|aircraft)\b|हवाई/i, "float"], ["boat", /\b(boats?|ships?|sail\w*)\b|नाव/i, "float"],
  ["factory", /\b(factor(y|ies)|industr\w+|pollution|smoke|carbon)\b/i, "still"], ["recycle", /\b(recycl\w+|reuse|waste|plastic)\b/i, "spin"],
  ["house", /\b(house|home|hut)\b|घर/i, "still"], ["atom", /\b(atoms?|molecules?|electrons?|particles?|gas(es)?|carbon dioxide|oxygen)\b/i, "spin"],
  ["flask", /\b(chemicals?|experiments?|laborator\w+)\b|प्रयोग/i, "pulse"], ["trophy", /\b(win(s|ner|ning)?|won|success\w*|champion|victory)\b|जीत/i, "drop"],
  ["ball", /\b(ball|football|cricket|play(s|ed|ing)?|games?)\b|गेंद|खेल/i, "drop"], ["star", /\b(stars?|magic\w*|wonder\w*)\b|तारे|जादू/i, "spin"],
];
const WHO_WORDS = [
  ["lion", /\blions?\b|शेर/i], ["rabbit", /\b(rabbits?|hares?)\b|खरगोश/i], ["dog", /\b(dogs?|pupp(y|ies))\b|कुत्त/i], ["cat", /\b(cats?|kittens?)\b|बिल्ली/i],
  ["cow", /\bcows?\b|गाय/i], ["bird", /\b(birds?|crows?|sparrows?|parrots?)\b|चिड़िया|पक्षी|कौआ/i], ["astronaut", /\bastronauts?\b|अंतरिक्ष यात्री/i],
  ["robot", /\b(robots?|artificial intelligence)\b|रोबोट/i], ["doctor", /\b(doctors?|nurses?)\b|डॉक्टर/i], ["scientist", /\b(scientists?|researchers?|inventors?)\b|वैज्ञानिक/i],
  ["teacher", /\bteachers?\b|शिक्षक|अध्यापक/i], ["farmer", /\bfarmers?\b|किसान/i], ["king", /\b(king|emperor)\b|राजा/i], ["worker", /\b(workers?|engineers?|builders?)\b|मज़दूर|मजदूर/i],
  ["grandma", /\b(grandma|grandmother|old woman)\b|दादी|नानी/i], ["grandpa", /\b(grandpa|grandfather|old man)\b|दादा|नाना|बूढ़ा/i],
  ["girl", /\b(girls?|daughter|sister|princess)\b|लड़की|बेटी/i], ["boy", /\b(boys?|son|brother|prince)\b|लड़का|बेटा/i],
  ["woman", /\b(woman|women|mother|mom|queen)\b|माँ|औरत|रानी/i], ["man", /\b(man|men|father|dad)\b|पिता|आदमी/i],
];
const DO_WORDS = [
  ["run", /\b(run(s|ning)?|ran|chas\w+|hurr\w+|race[ds]?|escape\w*)\b|दौड़|भाग/i], ["walk", /\b(walk\w*|went|goes|go|came|arriv\w+|travel\w*|journey|visit\w*)\b|चल|गया|गई|आया|आई/i],
  ["jump", /\b(jump\w*|leap\w*|hop(s|ped)?)\b|कूद/i], ["cheer", /\b(happ\w+|celebrat\w*|won|win|joy\w*|success\w*|great|amazing)\b|खुश|जीत/i],
  ["think", /\b(think\w*|thought|wonder\w*|why|how|question|idea|curious)\b|सोच|क्यों|कैसे/i], ["wave", /\b(hello|hi|welcome|goodbye|bye|thanks?)\b|नमस्ते|धन्यवाद/i],
];

const INSIDE = ["classroom", "lab", "home", "hospital", "office", "kitchen", "palace"], OUTSIDE_ONLY = ["car", "train", "plane", "boat", "house", "factory", "tree", "rocket"];
const clean = (s) => s.replace(/\s+/g, " ").trim();
const countWords = (s) => s.split(/\s+/).length;
const listItem = /^\s*(?:[-*•]|\d+[.)])\s+/;

function sentences(text) {
  // Keeps decimals and common short forms in one piece.
  const parts = text.replace(/\b(Mr|Mrs|Ms|Dr|St|vs|etc|e\.g|i\.e)\./g, "$1\u0001").match(/[^.!?।]+(?:[.!?।]+(?=["'”’)\s]|$)["'”’)]*|[.](?=\S)|$)/g) ?? [];
  const out = [];
  for (const p of parts) {
    if (out.length && /\d\.$/.test(out.at(-1)) && /^\d/.test(p)) out[out.length - 1] += p;
    else if (out.length && /\S\.$/.test(out.at(-1)) && /^\S/.test(p)) out[out.length - 1] += p;
    else out.push(p);
  }
  return out.map((s) => clean(s.replaceAll("\u0001", "."))).filter((s) => /[\p{L}\p{N}]/u.test(s));
}

// Long sentences become two scenes at a comma, so no picture stays up too long.
function split(sentence, max = 26) {
  if (countWords(sentence) <= max) return [sentence];
  const cuts = [...sentence.matchAll(/[,;:—]\s/g)].map((m) => m.index + 1), middle = sentence.length / 2;
  const at = cuts.filter((c) => countWords(sentence.slice(0, c)) > 4 && countWords(sentence.slice(c)) > 4).sort((a, b) => Math.abs(a - middle) - Math.abs(b - middle))[0];
  return at ? [...split(clean(sentence.slice(0, at)), max), ...split(clean(sentence.slice(at)), max)] : [sentence];
}

// A number with a unit is worth a full-screen counter, when it opens up a fact rather than a list.
function statOf(line) {
  const m = line.match(/(?<![\w.])([$₹€£]?)(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(%|percent|°\s?[CF]|degrees(?: celsius)?|million|billion|trillion|lakh|crore|thousand|kilomet(?:er|re)s?(?: per hour)?|km\/h|km|met(?:er|re)s?|kg|kilograms?|tons?|tonnes|years?|people|times|litres?|liters?)(?![\w])/i);
  if (!m || (line.match(/\d+/g) ?? []).length > 3) return null;
  const value = Number(m[2].replaceAll(",", ""));
  if (value < 5 || !Number.isSafeInteger(Math.round(value))) return null;
  const unit = /^percent$/i.test(m[3]) ? "%" : /^degrees/i.test(m[3]) ? "°" : m[3];
  const label = clean(line);
  return { type: "stat", value, prefix: m[1], suffix: /^[%°]/.test(unit) ? unit : ` ${unit}`, label: label.length <= 90 ? label : `${label.slice(0, 87).replace(/\s+\S*$/, "")}…` };
}

// "Grandma: Come here." is a line of dialogue. Unknown names count once they speak twice.
const SPOKEN = /^\s*([\p{L}\p{M}][\p{L}\p{M} .'-]{0,24}?)\s*[:：]\s+(\S.*)$/u;
const NARRATOR = /^(narrator|voice ?over|कथावाचक|सूत्रधार)$/i;
function speakers(lines) {
  const names = lines.filter((l) => !listItem.test(l)).map((l) => SPOKEN.exec(l)?.[1].toLowerCase()).filter(Boolean), known = castNames(), found = new Map(), spare = ["girl", "boy", "woman", "man"];
  for (const name of new Set(names)) {
    if (NARRATOR.test(name)) { found.set(name, null); continue; }
    const who = known.includes(name) ? name : hits(WHO_WORDS, name)[0]?.[0];
    if (who) found.set(name, who);
    else if (names.filter((x) => x === name).length > 1) found.set(name, spare.find((s) => ![...found.values()].includes(s)) ?? "woman");
  }
  return found;
}

const hits = (table, text) => table.filter(([, re]) => re.test(text));

export function direct({ title, text, images = [], format = "16:9", lang, voice, theme = "classic", music = "auto:calm", captions = true, captionStyle, presenter }) {
  text = String(text ?? "").replace(/\r/g, "").trim();
  if (!/[\p{L}\p{N}]/u.test(text)) throw new Error("Write some text first. It becomes the narration.");
  const lines = text.split("\n");
  // A short first line without a full stop is the title.
  if (!title && lines.length > 1 && lines[0].trim() && countWords(lines[0].trim()) <= 10 && !/[.!।]$/.test(lines[0].trim()) && !listItem.test(lines[0])) title = lines.shift().trim().replace(/^#+\s*/, "");
  title = clean(title || sentences(text)[0].split(/\s+/).slice(0, 8).join(" ").replace(/[.,!?।]+$/, ""));
  lang ||= /[\u0900-\u097f]/.test(text) ? "hi" : "en-us";
  voice ||= lang === "hi" ? "hf_alpha" : "af_heart";

  const talkers = speakers(lines), shots = [];
  let loose = [], list = [], intro = "";
  const flushText = () => {
    let held = "";
    const push = (narration) => { if (narration) shots.push({ narration }); };
    for (const s of sentences(loose.join(" ")).flatMap((s) => split(s))) {
      // Join very short sentences so scenes don't flicker.
      if (held && countWords(held) + countWords(s) > 16) { push(held); held = s; } else held = clean(`${held} ${s}`);
      if (countWords(held) >= 9) { push(held); held = ""; }
    }
    push(held);
    loose = [];
  };
  const flushList = () => {
    for (let i = 0; i < list.length; i += 4) {
      const items = list.slice(i, i + 4);
      shots.push({ narration: `${intro && !i ? `${intro}: ` : ""}${items.map((x) => (/[.!?।]$/.test(x) ? x : `${x}.`)).join(" ")}`, card: items.length === 1 ? null : { type: "bullets", heading: intro || title, items } });
    }
    list = [];
  };
  for (const line of lines) {
    const said = SPOKEN.exec(line), name = said?.[1].toLowerCase();
    if (said && talkers.has(name)) {
      flushList(); flushText();
      const speaker = talkers.get(name);
      if (!speaker) { loose.push(said[2]); flushText(); }
      else for (const part of sentences(said[2]).flatMap((s) => split(s)).reduce((out, s) => { if (out.length && countWords(out.at(-1)) + countWords(s) <= 18) out[out.length - 1] += ` ${s}`; else out.push(s); return out; }, [])) shots.push({ narration: part, speaker });
    } else if (listItem.test(line)) {
      // "Remember:" above a list becomes the heading of the list's card.
      if (!list.length) intro = "";
      if (loose.length && /:\s*$/.test(loose.at(-1)) && countWords(loose.at(-1).trim()) <= 9) intro = clean(loose.pop()).replace(/:$/, "");
      flushText(); list.push(clean(line.replace(listItem, "")));
    } else { flushList(); if (line.trim()) loose.push(line.replace(/^#+\s*/, "")); else flushText(); }
  }
  flushList(); flushText();
  if (shots.length > 80) throw new Error("That is too long for one film. Split the text into parts of about 1,000 words.");

  // Pictures go to the scene whose words match the file name, otherwise they are spread evenly.
  const free = [...images], at = new Map();
  for (const img of images) {
    const words = img.toLowerCase().replace(/\.\w+$/, "").split(/[^\p{L}]+/u).filter((w) => w.length > 3 && !/^(image|photo|picture|screenshot|img|whatsapp)$/.test(w));
    const i = shots.findIndex((s, i) => !at.has(i) && words.some((w) => s.narration.toLowerCase().includes(w)));
    if (i >= 0) { at.set(i, img); free.splice(free.indexOf(img), 1); }
  }
  const spoken = shots.length; // scenes added below for spare pictures are already taken
  free.forEach((img, k) => {
    let i = Math.floor(((k + 0.5) * spoken) / free.length);
    for (let tries = 0; at.has(i) && tries < spoken; tries++) i = (i + 1) % spoken;
    if (at.has(i)) { shots.push({ narration: "", card: { type: "image", image: img, move: "depth" } }); } else at.set(i, img);
  });

  const speakingOrder = [...new Set([...talkers.values()].filter(Boolean))]; // the order they first speak in
  const all = `${title} ${text}`, homePlace = hits(PLACE_WORDS, all)[0]?.[0] ?? "meadow";
  const cast = hits(WHO_WORDS, all).map(([who]) => who);
  const lead = presenter || cast[0] || { hospital: "doctor", lab: "scientist", space: "astronaut", moon: "astronaut", farm: "farmer", classroom: "teacher", palace: "king" }[homePlace] || "girl";
  const night = /\b(night|midnight|dark|moonlight|sleep\w*)\b|रात/i, dusk = /\b(sunset|evening|dusk|dawn|sunrise)\b|शाम|सुबह/i, noon = /\b(morning|noon|daytime|sun|sunny|next day)\b|दिन|सूरज|धूप/i;
  let lastPlace = homePlace, lastWho = lead, lastStat = -9, time = "day";

  const artFor = (words) => hits(PROP_WORDS, words).map(([what]) => what).slice(0, 2);
  const scenes = [{ id: "open", type: "title", heading: title, sub: "", seconds: 2.6, narration: "", art: artFor(all) }];
  shots.forEach((shot, i) => {
    const id = `s${i + 1}`, line = shot.narration, voice = shot.speaker ? voiceOf(shot.speaker, lang) : undefined;
    if (at.has(i)) { scenes.push({ id, type: "image", image: at.get(i), move: "depth", narration: line, voice }); return; }
    if (shot.card) { scenes.push({ id, ...shot.card, ...(shot.card.type === "bullets" ? { art: artFor(line) } : {}), narration: line, ...(line ? {} : { seconds: 4 }) }); return; }
    const stat = i - lastStat > 2 && !shot.speaker ? statOf(line) : null;
    if (stat) { lastStat = i; scenes.push({ id, ...stat, art: artFor(line), narration: line }); return; }

    // The setting stays until the words move the story somewhere else.
    const where = hits(PLACE_WORDS, line)[0]?.[0] ?? lastPlace;
    lastPlace = where;
    const named = hits(WHO_WORDS, line).map(([who]) => who).slice(0, 2);
    // In a conversation both people stay in view and keep their sides.
    const partner = shot.speaker && (shots.slice(0, i).findLast((s) => s.speaker && s.speaker !== shot.speaker) ?? shots.slice(i).find((s) => s.speaker && s.speaker !== shot.speaker))?.speaker;
    const people = shot.speaker ? [shot.speaker, partner].filter(Boolean).sort((a, b) => speakingOrder.indexOf(a) - speakingOrder.indexOf(b)) : named.length ? named : [i % 3 === 2 && cast.length > 1 ? cast[1] : lastWho];
    lastWho = named[0] ?? lastWho;
    // Night stays night until the words say otherwise.
    time = night.test(line) ? "night" : dusk.test(line) ? "sunset" : noon.test(line) ? "day" : time;
    const props = hits(PROP_WORDS, line).filter(([what]) => !(INSIDE.includes(where) && OUTSIDE_ONLY.includes(what))).slice(0, 2);
    const act = hits(DO_WORDS, line)[0]?.[0], tall = format === "9:16";
    const side = i % 2 ? 1 : -1; // alternate sides so consecutive scenes don't look alike
    const roll = ["talk", "point", "think", "wave"][i % 4];
    const actors = people.map((who, k) => {
      const both = people.length > 1, x = both ? 50 + (k ? 1 : -1) * (tall ? 24 : 19) : 50 + side * (tall ? 20 : 22);
      const does = shot.speaker ? (who === shot.speaker ? "talk" : "idle") : act ?? (both ? (k === i % 2 ? "talk" : "idle") : props.length ? (roll === "wave" ? "talk" : roll) : "talk");
      return { who, at: x, do: does, face: x > 50 ? "left" : "right" };
    });
    const things = props.map(([what, , move], k) => ({
      what, do: move, after: 0.4 + k * 0.9,
      at: tall && people.length < 2 ? 50 - side * (k ? -8 : 22) : people.length > 1 ? 50 + (props.length > 1 ? (k ? 9 : -9) : 0) : 50 - side * 17 + (props.length > 1 ? (k ? 1 : -1) * 13 : 0),
      up: ["still", "drive", "grow", "launch", "drop"].includes(move) ? 0 : people.length > 1 ? (tall ? 40 : 44) : tall ? 17 + k * 15 : 20 + k * 8,
      size: ["house", "factory", "tree"].includes(what) ? 1.4 : people.length > 1 ? 0.95 : tall ? 1.05 : 1.5,
    }));
    scenes.push({ id, type: "story", place: where, time, actors, props: things, narration: line, voice });
  });
  // Shorts are judged in the first seconds, so they open on the action with the title on top.
  if (format === "9:16" && ["story", "image"].includes(scenes[1]?.type)) { scenes.shift(); scenes[0].heading = title; }
  return videoSchema.parse({ title, format, lang, voice, theme, captions, captionStyle, ...(music === "none" ? {} : { music }), scenes });
}

// A painter needs things to paint, not a sentence: name the objects and the place.
export function picturePrompt(scene, title) {
  const things = scene.props.map((p) => p.what), who = things.length ? [] : scene.actors.map((a) => `a ${a.who}`);
  const words = scene.narration.toLowerCase().match(/[a-z]{5,}/g)?.filter((w) => !/^(which|there|their|about|these|those|every|really|together|other|would|could|because|where|while|after|before|again)$/.test(w)).slice(0, 5) ?? [];
  // The image model only reads English.
  return [[...things, ...who].join(" and "), ...words, scene.place === "plain" ? "" : `${scene.place} background`, scene.time, /[a-z]{3}/i.test(title) ? `about ${title}` : ""].filter(Boolean).join(", ");
}

// Swaps some cartoon scenes for pictures made on this computer, choosing scenes with something to show.
export function pictureScenes(video, count) {
  const all = video.scenes.filter((s) => s.type === "story" && s.narration), concrete = all.filter((s) => s.props.length);
  const cartoons = concrete.length >= count ? concrete : all;
  if (!count || !cartoons.length) return [];
  const step = Math.max(1, cartoons.length / count);
  return Array.from({ length: Math.min(count, cartoons.length) }, (_, i) => cartoons[Math.floor(i * step)]);
}
