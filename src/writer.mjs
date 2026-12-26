// Writes words with a language model that costs nothing. The rest of the studio works without it.
// Every service speaks the same protocol, so a model or a whole provider can be replaced by one line here or in .env.
import { explain } from "./jobs.mjs";

const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const env = (name) => (process.env[name] ?? "").trim();
const auth = (key) => (key ? { Authorization: `Bearer ${key}` } : {});

async function getJson(url, key, ms) {
  const r = await fetch(url, { headers: auth(key), signal: AbortSignal.timeout(ms) });
  if (!r.ok) throw new Error(`${new URL(url).host} answered ${r.status}`);
  return r.json();
}

// Free means that every price is zero. Some models cost nothing per word and still charge for each request.
export const isFree = (m) => /:free$/.test(m.id) && Object.values(m.pricing ?? { none: 1 }).flat().every((p) => Number(p) === 0)
  && (m.architecture?.output_modalities ?? ["text"]).join() === "text" && (m.context_length ?? 0) >= 8000;
// Larger families first. A name that is not in this list is still used, after the others.
const LIKED = [/glm/, /nemotron.*(ultra|super)/, /gemma/, /intellect/, /qwen|llama|mistral/];
const rank = (id) => { const i = LIKED.findIndex((re) => re.test(id)); return i < 0 ? LIKED.length : i; };

const onThisComputer = (url) => { try { return ["localhost", "127.0.0.1", "[::1]"].includes(new URL(url).hostname); } catch { return false; } };

const PROVIDERS = {
  // Ollama, LM Studio or llama.cpp. Nothing leaves the computer.
  local: async () => {
    const url = env("LLM_URL") || "http://127.0.0.1:11434/v1";
    if (!onThisComputer(url)) throw new Error("LLM_URL must be an address on this computer, such as http://127.0.0.1:11434/v1");
    const { data = [] } = await getJson(`${url}/models`, "", 800);
    const names = data.map((m) => m.id).filter((id) => !/embed|rerank|whisper/i.test(id));
    return { url, models: env("LLM_MODEL") ? [env("LLM_MODEL")] : names.slice(0, 1) };
  },
  openrouter: async () => {
    const key = env("OPENROUTER_API_KEY");
    if (!key) return;
    const { data } = await getJson("https://openrouter.ai/api/v1/models", "", 15_000);
    const free = data.filter(isFree).map((m) => m.id), wanted = env("OPENROUTER_MODEL");
    if (wanted && !free.includes(wanted)) throw new Error(`${wanted} is not free on OpenRouter today, so it is not used.`);
    return { url: "https://openrouter.ai/api/v1", key, models: wanted ? [wanted] : free.filter((id) => !id.startsWith("~")).sort((a, b) => rank(a) - rank(b)).slice(0, 4) };
  },
  // The studio cannot see whether these accounts have billing. Use a key from an account without a card.
  gemini: async () => env("GEMINI_API_KEY") && { url: "https://generativelanguage.googleapis.com/v1beta/openai", key: env("GEMINI_API_KEY"), models: ["gemini-3.8-flash", "gemini-3.6-flash"] },
  groq: async () => env("GROQ_API_KEY") && { url: "https://api.groq.com/openai/v1", key: env("GROQ_API_KEY"), models: ["openai/gpt-oss-120b", "openai/gpt-oss-20b"] },
};

let known = { at: 0, list: [], problems: [] };
// Who can write right now, in the order they are asked. Looked up at most once a minute.
export async function writers(fresh = false) {
  if (!fresh && Date.now() - known.at < 60_000) return known;
  const names = Object.keys(PROVIDERS), found = await Promise.allSettled(names.map((n) => PROVIDERS[n]()));
  const list = [], problems = [];
  found.forEach((f, i) => {
    if (f.status === "fulfilled" && f.value?.models?.length) list.push({ name: names[i], ...f.value });
    else if (f.status === "rejected" && (names[i] !== "local" || env("LLM_URL"))) problems.push(`${names[i]}: ${explain(f.reason).error}`);
  });
  return (known = { at: Date.now(), list, problems });
}

// "Not now" answers are worth a second try. Everything else goes straight to the next model.
async function ask({ name, url, key }, model, messages, words) {
  for (let attempt = 0; ; attempt++) {
    const r = await fetch(`${url}/chat/completions`, { method: "POST", headers: { "Content-Type": "application/json", ...auth(key) },
      body: JSON.stringify({ model, messages, temperature: 0.7, max_tokens: Math.min(8000, words * 8 + 1500) }), signal: AbortSignal.timeout(name === "local" ? 600_000 : 90_000) });
    if (r.ok) {
      const j = await r.json();
      if (Number(j.usage?.cost) > 0) throw Object.assign(new Error(`${model} reported a cost, so the studio stopped using it. Check your ${name} account.`), { stop: true });
      return String(j.choices?.[0]?.message?.content ?? "");
    }
    const wait = Math.min(10, Number(r.headers.get("retry-after")) || 2 * (attempt + 1));
    if (attempt || ![429, 502, 503, 504].includes(r.status)) throw new Error(`${name} answered ${r.status}`);
    await pause(wait * 1000);
  }
}

// Models add notes, bold signs and labels although they were told not to. The narrator must not read those aloud.
export function clean(text) {
  return text.replace(/<think>[\s\S]*?(<\/think>|$)/g, "").replace(/```\w*/g, "").split(/\r?\n/)
    .map((l) => l.replace(/^\s*(?:#+|[-*•]|\d+[.)])\s+/, "").replace(/^\s*(?:\*\*)?(?:title|script|narration|narrator|scene \d+|शीर्षक)(?:\*\*)?\s*:\s*(?:\*\*)?\s*/i, "").replace(/\*\*|__|(?<!\w)[*_](?=\w)|(?<=\w)[*_](?!\w)/g, "").replace(/^["“](.*)["”]$/, "$1").trim())
    .filter((l) => l && !/^[([].*[)\]]$/.test(l) && !/^(sure|certainly|here is|here's|of course)\b/i.test(l)).join("\n");
}
const count = (text) => text.split(/\s+/).filter(Boolean).length;

// One pass through everybody who can write. `fault` says what is wrong with an answer, or nothing.
async function compose(system, request, words, fault) {
  const { list, problems } = await writers();
  if (!list.length) throw new Error(`No free writing model is set up.${problems.length ? ` ${problems.join(" ")}` : ""}`);
  const failed = [];
  for (const w of list) for (const model of w.models) {
    const messages = [{ role: "system", content: system }, { role: "user", content: request }];
    try {
      for (let round = 0; round < 2; round++) {
        const text = clean(await ask(w, model, messages, words)), wrong = fault(text);
        if (!wrong) return { text, by: model, where: w.name };
        failed.push(`${model}: ${wrong}`);
        messages.push({ role: "assistant", content: text.slice(0, 6000) }, { role: "user", content: `${wrong} Write it again.` });
      }
    } catch (e) {
      if (e.stop) throw e;
      failed.push(`${model}: ${explain(e).error}`);
    }
  }
  throw new Error(`No free model could write this now. ${failed.slice(-3).join(" ")}`);
}

const LANGUAGES = { en: "simple English", hi: "simple, natural Hindi in Devanagari letters" };

// The words of a narrated film. Scenes, timing and pictures are then planned by fixed rules, without a model.
export async function write({ topic, seconds = 45, lang = "en" }) {
  topic = String(topic ?? "").trim().slice(0, 2000);
  if (!topic) throw new Error("Say what the video is about.");
  const asked = /(\d{1,3})[\s-]*(sec|min)/i.exec(topic); // a length in the request counts more than the setting
  if (asked) seconds = Number(asked[1]) * (/min/i.test(asked[2]) ? 60 : 1);
  const hindi = /^hi/.test(lang) || /[\u0900-\u097f]/.test(topic), goal = Math.round(Math.min(300, Math.max(15, Number(seconds) || 45)) * 2.5);
  const system = `You write the words a narrator speaks in a short video, in ${LANGUAGES[hindi ? "hi" : "en"]}. The first line is a title of at most eight words. Then ${goal} words of narration in short sentences, one idea each. Start with the most surprising point. Say only what is well established, and leave out any number you are not sure of. Answer with the title and the narration only: no headings, lists, notes, scene directions or signs such as * and #.`;
  const made = await compose(system, topic, goal, (text) => {
    const n = count(text);
    if (n < goal * 0.5) return `That was ${n} words. It must be about ${goal}.`;
    if (n > goal * 1.7) return `That was ${n} words. It must be about ${goal}.`;
    if (hindi && !/[\u0900-\u097f]{3}/.test(text)) return "That was not in Hindi.";
    return "";
  });
  return { ...made, words: count(made.text) };
}

// The picture painter only reads English, so a scene described in another language is translated first.
export async function toEnglish(text) {
  const made = await compose("Translate this request for a video into one plain English sentence that starts with: Make a video of. Keep every person, place, action, weather and length. Answer with that sentence only.", String(text).slice(0, 1500), 120,
    (t) => (/^make a/i.test(t) && !/[\u0900-\u097f]/.test(t) ? "" : "The sentence must be English and start with: Make a video of."));
  return made.text.split("\n")[0];
}
