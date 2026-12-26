// "Make a cinematic video of a boy riding a bike in the rain" asks for scenes. It is not a script to read aloud.
// Fixed rules split such a request into camera shots for the picture model. An agent writes better shots by hand.

const LEAD = /^\s*(?:(?:please|kindly|can you|could you|i want(?: you)?(?: to)?|i need(?: you)?(?: to)?|i would like(?: you)?(?: to)?)\s+)*(?:make|create|generate|produce|build|give me|show me|film)\s+(?:me\s+)?(?:(?:an?|the|one|some)\s+)?((?:[\w-]+\s+){0,6}?)(?:video|film|movie|clip|short|reel|animation|scene)s?\b\s*(?:of|about|on|where|in which|showing|with|for)?\s*/i;
const LENGTH = /(?:[,.]?\s*(?:and\s+)?\bmake (?:it|this|the video)\s+|\b(?:for|of|in|around|about)\s+)?(?:an?\s+)?\b(\d{1,3})[\s-]*(sec(?:ond)?s?|min(?:ute)?s?)\b(?:\s+long)?(?:\s+(?:video|clip|film|reel|short))?\.?/i;
const MAKE_IT = /\bmake (?:it|this|the video)\b[^.\n]*\b(?:video|clip|film|reel|short|long|sec\w*|min\w*)\b/i;
const HINDI = /(?:वीडियो|विडियो|फिल्म|फ़िल्म|रील)\s*(?:बना|चाहिए|दिखा)/;

export const isIdea = (text) => LEAD.test(text) || MAKE_IT.test(text) || HINDI.test(text);

const LOOKS = [["cinematic", /\b(cinematic|realistic|photo\w*|movie-like)\b/i], ["cartoon3d", /\b(3d|cartoon|animated|pixar)\b/i], ["watercolour", /\bwatercolou?r\b/i], ["clay", /\bclay\b/i], ["papercut", /\bpaper ?cut\b/i], ["sketch", /\b(sketch|pencil)\b/i]];
const WEATHER = [["rain", /\b(rain\w*|storm\w*|monsoon|downpour|drizzl\w*)\b/i, "heavy rain, wet ground, dark clouds"], ["snow", /\b(snow\w*|blizzard)\b/i, "falling snow, cold light"], ["fog", /\b(fog\w*|mist\w*|haz[ey])\b/i, "thick mist"]];
const TIMES = [["night", /\b(night|midnight|moonlight)\b/i], ["golden sunset light", /\b(sunset|dusk|evening)\b/i], ["sunrise light", /\b(sunrise|dawn|early morning)\b/i]];
// What the event looks like, because the model paints things and not words such as "faces".
const EVENTS = [["dust", /\b(land ?slides?|rock ?slides?|mud ?slides?|rock ?falls?)\b/i, "huge pile of brown boulders and mud blocking a mountain road, broken trees, big rocks falling, dust cloud"], ["snow", /\bavalanches?\b/i, "avalanche, wall of snow rushing down a mountain"],
  ["dust", /\bearthquakes?\b/i, "earthquake, cracked ground, falling debris, dust cloud"], ["dust", /\b(explosions?|explod\w+|blast)\b/i, "large explosion, smoke and flying debris"], ["rain", /\bfloods?\b/i, "flood, fast brown water rushing over the road"], ["dust", /\b(volcano\w*|eruption)\b/i, "volcano erupting, lava and ash cloud"]];
const PLACE = "forest|jungle|woods|mountains?|hills?|valley|river|lake|waterfall|road|highway|city|street|beach|sea|ocean|desert|village|fields?|park|garden|snow|space|sky|house|school|farm|bridge|cave|island|market|station|temple|castle";
const PLACE_PHRASE = new RegExp(`\\b(?:in|on|at|through|near|along|across|by|inside|beside|over|into|down|up)\\s+(?:the\\s+|an?\\s+)?(?:middle of\\s+(?:the\\s+|an?\\s+)?)?((?:(?!and\\b|or\\b|with\\b|left\\b|right\\b)[\\w-]+\\s+){0,2}?(?:${PLACE}))\\b`, "gi");
const MOVING = /\b(rid\w+|driv\w+|cycl\w+|runn\w+|rac\w+|fly\w+|sail\w+|chas\w+|walk\w+|bik\w+)\b/i;
const RIDE = /\b(rid\w+|driv\w+|cycl\w+|rac\w+|bik\w+)\b/i, MOTOR = /\b(motorcycle|car|truck|jeep|bus|scooter|van|taxi)s?\b/i;
const JOLLY = /\b(play\w*|danc\w*|party|happy|fun\w*|laugh\w*|festival|pupp\w+|birthday)\b/i;
const CAMERA = /\b(go ?pro|vlog\w*|action cam\w*|helmet cam\w*)\b/i;
const VIEWS = ["full body, medium shot", "moving away from the camera, back view, seen from behind", "low angle shot", "close-up", "side view"];
const SHOT_SECONDS = 3.6;

const tidy = (s) => s.replace(/\s+/g, " ").replace(/^[\s,.;]+|[\s,.;]+$/g, "");
const find = (table, text) => table.filter(([, re]) => re.test(text));

export function imagine({ title, text, pictures = 0, style, images = [] }) {
  text = String(text ?? "").trim();
  if (!/[a-z]{3}/i.test(text)) throw new Error("Describe the scene in English. The picture painter on this computer only reads English.");
  const asked = LEAD.exec(text)?.[1] ?? "", length = LENGTH.exec(text);
  const wanted = length ? Number(length[1]) * (/^min/i.test(length[2]) ? 60 : 1) : 0;
  if (wanted > 60) throw new Error("A described scene can be up to 60 seconds long. For a longer film, paste the words you want spoken.");
  let idea = tidy(text.replace(LEAD, "").replace(LENGTH, " ").replace(MAKE_IT, " "));
  // "Bike" means a motorbike unless the words say bicycle. Its rider is an adult with a helmet.
  if (/\b(bikes?|motor ?bikes?|motorcycles?)\b/i.test(idea) && !/\b(bicycles?|cycles?|cycling|pedal\w*)\b/i.test(idea)) idea = idea.replace(/\b(?:motor ?)?bikes?\b/gi, "motorcycle").replace(/\bboy\b/gi, "young man").replace(/\bgirl\b/gi, "young woman");
  if (!idea) throw new Error("Say what the video should show.");
  if (/^(how|why|what|when|explain\w*|the (history|importance|benefits|causes) of|benefits of)\b/i.test(idea)) throw new Error("This asks for an explanation, so it needs words first. Paste the words you want spoken, press Write the words for me if you have set up a free writing model, or ask Claude Code or OpenCode in this folder.");

  const look = find(LOOKS, `${asked} ${idea}`)[0]?.[0] ?? style ?? "cinematic";
  const weather = find(WEATHER, idea), events = find(EVENTS, idea), light = find(TIMES, idea).map(([name]) => name);
  const places = [...new Set([...idea.matchAll(PLACE_PHRASE)].map((m) => tidy(m[1].toLowerCase()).replace(/^(?:the|a|an)\s+/, "")))].slice(0, 3);
  const around = [...places, ...weather.map(([, , words]) => words), ...light].join(", ");

  // Each thing somebody does becomes a shot. Weather, places and events are handled apart.
  const clauses = idea.split(/[.;,\n]+|\b(?:and then|then|while|where|when|but)\b|\band\b(?=\s+(?:he|she|they|it|the|his|her|their|also|\w+ing|\w+\s+\w+ing)\b)/i).map(tidy).filter(Boolean);
  let subject = "";
  const actions = [];
  for (const clause of clauses) {
    if (find(EVENTS, clause).length || /^(the\s+)?(weather|climate)\b|^it(?:'s| is)\b/i.test(clause)) continue;
    let does = tidy(clause.replace(PLACE_PHRASE, " ").replace(/\b(he|she|they)\s+(?:is\s+|are\s+)?(?:also\s+|then\s+)?/i, ""));
    const m = /^((?:an?|the|two|three|some|my|one)\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+((?:is\s+|are\s+)?\w+ing\b.*)$/i.exec(does);
    if (m && !subject) { subject = m[1]; does = tidy(m[2].replace(/^(is|are)\s+/i, "")); }
    if (does.split(" ").length < 2 && !subject) { if (does.length > 2) subject = does; continue; }
    if (does) actions.push(does);
  }
  const rider = /\bmotorcycle\b/.test(idea) ? ", rider wearing a helmet" : "", main = tidy(`${subject} ${actions[0] ?? ""}`) || idea.slice(0, 160), effects = weather.map(([name]) => name);
  // ride follows the traveller and lead goes in front of them, so the road runs the right way.
  const rides = RIDE.test(main), motor = rides && MOTOR.test(idea) ? ["engine"] : [], slides = /slide|rock ?fall/i.test(idea);
  const along = rides ? ["ride", ...motor] : MOVING.test(main) ? ["shake"] : [], ahead = rides ? ["lead", ...motor] : along;

  // rank decides what stays when the film is short; the order of the list is the order on screen.
  const shots = [];
  if (around) shots.push({ rank: 3, show: `wide aerial view of ${around}`, effects, camera: "rise" });
  shots.push({ rank: 0, show: `${main}${rider}, ${rides ? "front view, coming towards the camera, " : ""}${VIEWS[0]}, ${around}`, effects: [...effects, ...ahead], camera: "push" });
  shots.push({ rank: 4, show: `${main}${rider}, ${rides ? VIEWS[1] : "seen from behind, wide shot"}, ${around}`, effects: [...effects, ...along], camera: rides ? "push" : "left" });
  // A helmet camera is best shown by looking through it.
  const eyes = rider ? "first person view over motorcycle handlebars, gloved hands on the grips, road ahead" : `close-up of a small action camera held by ${subject || "a person"}`;
  actions.slice(1, 5).forEach((does, i) => shots.push(CAMERA.test(does) ? { rank: 2, show: `${eyes}, ${around}`, effects: [...effects, ...(rider ? along : ["shake"])], camera: "push", overlay: "camera" }
    : { rank: 2, show: `${tidy(`${subject} ${does}`)}, ${VIEWS[3 - (i % 2)]}, ${around}`, effects: [...effects, "shake"], camera: i % 2 ? "left" : "right" }));
  events.slice(0, 2).forEach(([effect, , words]) => shots.push({ rank: 1, show: [words, ...light].join(", "), effects: [...new Set([...effects, effect, ...(effect === "dust" ? (slides ? ["rocks", "slide"] : []) : ["shake"])])], camera: "pull" }));
  // A story needs its last beat: what the person does after the event.
  if (events.length && slides) shots.push({ rank: 2.5, show: `huge pile of fallen boulders, rocks and mud blocking a mountain road, ${subject || "a person"}${rider ? " in a motorcycle helmet" : ""} standing in front of the rocks, back view, seen from behind, wide shot, ${[...weather.map(([, , words]) => words), ...light].join(", ")}`, effects: [...effects, "fog"], camera: "pull" });
  for (let i = 2; shots.length < 4 || shots.length < Math.max(pictures, Math.round(wanted / 6)); i++) shots.push({ rank: 5 + i, show: `${main}${rider}, ${VIEWS[i % VIEWS.length]}, ${around}`, effects: [...effects, ...along], camera: ["left", "push", "right"][i % 3] });
  const count = Math.min(8, Math.max(1, wanted ? Math.round(wanted / SHOT_SECONDS) : Math.max(pictures, Math.min(6, shots.length))));
  const kept = [...shots].sort((a, b) => a.rank - b.rank).slice(0, count);
  if (kept.length === 1) kept[0].show = `${idea}${rider}, ${around}`; // a single shot has to hold everything
  // A length the user asked for includes their own pictures.
  const seconds = wanted ? Math.max(1, wanted / (kept.length + images.length)) : SHOT_SECONDS;
  return { title: tidy(title || main).slice(0, 70).replace(/^./, (c) => c.toUpperCase()), style: look, mood: events.length || motor.length ? "epic" : JOLLY.test(idea) ? "happy" : "calm", exact: wanted > 0, seconds, ownSeconds: wanted ? seconds : 3,
    shots: shots.filter((s) => kept.includes(s)).map(({ rank, show, ...shot }) => ({ show: tidy(show), ...shot })) };
}
