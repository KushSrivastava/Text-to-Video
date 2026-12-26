// The contract between the agent and the renderer. The agent writes video.json; code does the rest.
import { z } from "zod";
import { ACTIONS, PLACES, PROP_MOVES, PROPS, TIMES } from "./library.mjs";

// Ready-made colour sets. A palette in the plan overrides the theme.
export const THEMES = {
  classic: { bg: "#14213d", ink: "#fff8e7", accent: "#fca311" },
  ocean: { bg: "#0b3954", ink: "#f1faff", accent: "#4fd1c5" },
  berry: { bg: "#3c1642", ink: "#fff1fb", accent: "#ff8fab" },
  forest: { bg: "#1b3a2d", ink: "#f4f9ec", accent: "#f4c95d" },
  paper: { bg: "#fdf6e9", ink: "#2d2a32", accent: "#c44d2b" },
};
export const EFFECTS = ["rain", "snow", "fog", "dust", "rocks", "slide", "shake", "ride", "lead", "engine"];
// Moods the studio can compose, in beats a minute. Silent films cut on these beats.
export const MOODS = { calm: 66, happy: 104, curious: 84, epic: 90 };
const percent = z.number().min(-20).max(120);

const base = {
  id: z.string().regex(/^[a-z][a-z0-9-]*$/, "lowercase letters, digits and dashes"),
  narration: z.string().default(""),
  voice: z.string().optional().describe("Voice for this scene only, for a character who speaks. Leave out for the narrator"),
  seconds: z.number().min(1).max(60).optional().describe("Only for scenes without narration, or to hold longer"),
};

// Names are checked here and listed once by list_library, so the agent does not receive the whole list with every request.
const art = z.array(z.string().refine((p) => Object.hasOwn(PROPS, p), { error: "is not a drawing in the library. Call list_library" })).max(2).default([]).describe("Up to two drawings from the library beside the words");

const scene = z.discriminatedUnion("type", [
  z.object({ ...base, type: z.literal("title"), heading: z.string(), sub: z.string().default(""), art }),
  z.object({ ...base, type: z.literal("image"), image: z.string().describe("File in the project's assets folder"),
    heading: z.string().default(""), move: z.enum(["in", "out", "left", "right", "depth"]).default("in")
      .describe("depth separates near from far and moves the camera, so a still picture looks three-dimensional"),
    camera: z.enum(["push", "pull", "left", "right", "rise"]).optional().describe("Path of the camera in a depth shot. Left out, the shots vary by themselves"),
    overlay: z.enum(["none", "camera"]).default("none").describe("camera adds the recording marks of an action camera"),
    untouched: z.boolean().default(false).describe("Never change the colours. Use it for the user's own photos"),
    effects: z.array(z.enum(EFFECTS)).max(6).default([]).describe("Real movement inside a depth shot, with matching sound. ride: the road and scenery rush past, seen from behind or through the rider's eyes; lead: the same, seen from the front; engine: motor sound; dust, rocks and slide together make a landslide") }),
  z.object({ ...base, type: z.literal("story"), place: z.enum(PLACES).default("meadow"), time: z.enum(TIMES).default("day"),
    heading: z.string().default(""),
    actors: z.array(z.object({
      who: z.string().describe("A built-in or saved character. list_library shows them"),
      at: percent.default(50).describe("Position across the screen, 0 left to 100 right"),
      do: z.enum(ACTIONS).default("idle"), from: percent.optional().describe("Where a walk or run starts"),
      face: z.enum(["left", "right"]).default("right"), size: z.number().min(0.3).max(2).default(1),
      lift: z.number().min(0).max(100).default(0),
    })).max(4).default([]),
    props: z.array(z.object({
      what: z.string(), at: percent.default(50), up: z.number().min(0).max(90).default(0).describe("Height above the ground, percent of the screen"),
      size: z.number().min(0.2).max(4).default(1), do: z.enum(PROP_MOVES).default("still"),
      after: z.number().min(0).max(30).optional().describe("Seconds before it appears"),
    })).max(8).default([]),
  }).describe("An animated cartoon scene made from the built-in characters, places and props"),
  z.object({ ...base, type: z.literal("bullets"), heading: z.string(), items: z.array(z.string()).min(1).max(5), art }),
  z.object({ ...base, type: z.literal("steps"), heading: z.string(), items: z.array(z.string()).min(2).max(4) }),
  z.object({ ...base, type: z.literal("stat"), value: z.number(), prefix: z.string().default(""),
    suffix: z.string().default(""), label: z.string(), art }),
  z.object({ ...base, type: z.literal("drawn") })
    .describe("An illustrated scene the agent draws and animates in compositions/<id>.html"),
  z.object({ ...base, type: z.literal("clip"), video: z.string().describe("Muted mp4 in the assets folder"),
    seconds: z.number().min(1).max(60) }),
]);

export const videoSchema = z.object({
  title: z.string(),
  format: z.enum(["16:9", "9:16", "1:1"]).default("16:9"),
  fps: z.union([z.literal(24), z.literal(30)]).default(24),
  voice: z.string().default("af_heart").describe("Kokoro voice. Hindi: hf_alpha, hf_beta, hm_omega, hm_psi. F1 to F5 and M1 to M5 are a second engine, if installed"),
  lang: z.string().default("en-us"),
  captions: z.boolean().default(true),
  captionStyle: z.enum(["highlight", "plain"]).default("highlight").describe("highlight colours each word as it is spoken"),
  music: z.string().optional().describe("Audio file in the assets folder, or auto:calm, auto:happy, auto:curious or auto:epic to compose a track"),
  cuts: z.enum(["soft", "swift", "none"]).default("soft").describe("How scenes join: every scene leaves and the next one arrives in the same direction. swift suits action"),
  look: z.boolean().default(false).describe("Film look for depth shots: matched colours, glow, soft edges and fine grain. Use it for realistic pictures"),
  theme: z.enum(Object.keys(THEMES)).default("classic"),
  palette: z.object({ bg: z.string(), ink: z.string(), accent: z.string() }).optional(),
  scenes: z.array(scene).min(1),
}).superRefine((v, ctx) => {
  const seen = new Set();
  for (const s of v.scenes) {
    if (seen.has(s.id)) ctx.addIssue({ code: "custom", message: `duplicate scene id: ${s.id}` });
    seen.add(s.id);
  }
}).transform((v) => ({ ...v, palette: v.palette ?? THEMES[v.theme] }));
