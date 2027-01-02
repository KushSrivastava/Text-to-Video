# Text-to-Video

this repository contains the full 2d video generation project from text

## Animated video studio

Text and pictures in, animated MP4 out. Everything runs on your own computer: no account, no key, no card, no limit.

## Start (Windows)

1. Double-click `setup.bat` once. It downloads about 2.3 GB into this folder and needs no admin rights.
2. Double-click `Start studio.bat`. The studio opens in your browser.
3. Paste your text, drop your pictures and choose **Make video**.

You get the MP4, a subtitle file and a thumbnail. Finished films are in `00Videos/`, named `<name>-delivery.mp4` or `<name>-draft.mp4`. Git ignores that folder. The subtitle file and thumbnail are in `projects/<name>/renders/`.

## What it can do

- Reads English and Hindi text aloud, with captions that light up word by word.
- Has a second set of ten voices, `F1` to `F5` and `M1` to `M5`, for English and Hindi. They are optional: run `setup.bat --second-voice` in a terminal (0.4 GB). In our small test both sets were understood equally well in Hindi, so choose by ear.
- Gives characters their own voices. Start a line with who speaks: `Girl: Look at the moon!`
- Films a request. `Make a cinematic video of a boy riding a bike in a rainy forest` becomes painted shots that tell a small story, with moving rain, camera shake and storm sound.
- Puts real movement into a painted ride: the road, trees and hills rush past while the rider leans. In a landslide the ground itself slides.
- Joins scenes by movement, and cuts silent films on the beat of the music.
- Shows how many minutes are left, and checks the finished film for black, frozen or silent parts.
- Turns each sentence into a cartoon scene, a list, a big number or one of your pictures.
- Moves the camera through still pictures so they look three-dimensional.
- Paints pictures from your text on this computer, in seven styles.
- Composes its own background music, which steps back while somebody speaks, and sets the sound to YouTube's level.
- Makes wide, tall and square films.
- Joins films made only of moving pictures in seconds, and never renders an unchanged film twice.
- Works for several agents at once: heavy steps take turns, and unfinished painting continues after a restart.
- Remembers a channel's settings, and lets you open an old film, change it and make it again.

Text that starts like `Make a video of...` is filmed. Any other text is read aloud word for word. **What is your text?** on the page lets you choose. An agent, or an optional free writing model, writes the words for you.

Painted shots are still pictures brought to life. The world around a rider moves, but people in them do not walk, turn their heads or talk. Your own photos are shown as they are, never changed.

## With an agent

Open this folder as a project in Claude Code or OpenCode. The `video-studio` server is already set up in `.mcp.json` and `opencode.jsonc`; approve it if asked. In OpenCode choose a model marked Free, and check that `video-studio` shows as connected (it can take a few seconds). Then ask:

> Make a 45-second film on how vaccines train the immune system, for 12-year-olds. Use the pictures in C:\pics.

The agent writes the script and can draw its own scenes, so its films are richer than the web page's. The studio is free; the agent uses whatever plan or free model you already have.

The detailed rules are four small skills in `.claude/skills/`. Both programs load them only when they are needed. After an update of this project, close and reopen the program so that it sees the new tools.

## Words from a free writing model (optional)

Everything works without this. With it, the page shows **Write the words for me**: type a topic, read what comes back, change it, then make the video. Models make mistakes, so check the facts.

| Choice | How | Good to know |
|---|---|---|
| A model on this computer | Install Ollama, LM Studio or llama.cpp and load a model. Ollama is found by itself; for others set `LLM_URL` in `.env` | Private and without limits. It needs 2 to 5 GB of free memory |
| OpenRouter | Put a key in `OPENROUTER_API_KEY` | The studio uses only models whose every price is 0, and stops if a cost is ever reported. Do not add credits. About 50 requests a day |
| Gemini or Groq | Put a key in `GEMINI_API_KEY` or `GROQ_API_KEY` | Use an account without a card or billing. The studio cannot see whether yours has one. Google may use free-plan text to improve its products |

They are tried in this order. If one is busy, the next one is asked. Copy `.env.example` to `.env` for the settings, and never share `.env`.

## From a terminal

    studio make examples\rainbow.txt --image examples\rainbow.png --pictures 1
    studio render <project> [draft|looks|delivery]
    studio build|check|snapshot <project>
    studio write "How volcanoes work" --seconds 45
    studio doctor

## Other computers

On Linux or macOS install Node.js 22+, Python 3.10 to 3.13 and FFmpeg, then run `npm ci && npm run setup && npm run web`. AI painting is set up for Windows only. For Claude Code there, change the command in `.mcp.json` to `node` with the arguments in `opencode.jsonc`.

`.github/workflows/render.yml` renders on GitHub, free for public repositories. That makes the project's files public.

## If something goes wrong

- **Not sure what is wrong:** run `studio doctor`. It lists what is installed, missing and running.
- **It says it is waiting:** another film on this computer is being made. Yours starts by itself.
- **A picture cannot be painted:** close other programs. It needs about 2 GB of free memory.
- **Setup stops:** run it again. Finished parts are kept.
- **Rendering is slow:** choose Draft and close other programs. The studio renders faster when more memory is free.

## Licences

| Part | Licence |
|---|---|
| HyperFrames, Kokoro voice model, Depth Anything V2 Small | Apache-2.0 |
| kokoro-onnx, stable-diffusion.cpp | MIT |
| DreamShaper 8 LCM image model | CreativeML OpenRAIL-M: commercial use allowed, with a list of forbidden uses |
| Supertonic 3 voices (optional) | OpenRAIL-M: commercial use allowed, with a list of forbidden uses |
| GSAP | Free standard licence |
| FFmpeg | GPL, used as a separate program |

The cartoon library, the music, the sounds and the movement in the pictures are made by this project's own code. Ideas for the cuts, pacing and checks came from the open skills of HyperFrames, motion-skills, OpenTV and FreeVideo. `docs/AUDIT.md` lists the 19 projects that were studied and what was learned from each. None of their code is copied here. Cloudflare and NVIDIA picture services are optional, off by default and need your own key.