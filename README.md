# Text-to-Video

this repository contains the full 2d video generation project from text

## Animated video studio

Text and pictures in, animated MP4 out. Everything runs on your own computer: no account, no key, no card, no limit.

## Start (Windows)

1. Double-click `setup.bat` once. It downloads about 2.3 GB into this folder and needs no admin rights.
2. Double-click `Start studio.bat`. The studio opens in your browser.
3. Paste your text, drop your pictures and choose **Make video**.

You get the MP4, a subtitle file and a thumbnail. Finished films stay in `projects/<name>/renders/`.

## What it can do

- Reads English and Hindi text aloud, with captions that light up word by word.
- Gives characters their own voices. Start a line with who speaks: `Girl: Look at the moon!`
- Turns each sentence into a cartoon scene, a list, a big number or one of your pictures.
- Moves the camera through still pictures so they look three-dimensional.
- Paints pictures from your text on this computer, in seven styles.
- Composes its own background music and sets the sound to YouTube's level.
- Makes wide, tall and square films.
- Remembers a channel's settings, and lets you open an old film, change it and make it again.

The words you type are the words that are spoken. The studio does not research or write scripts; an agent does that.

## With an agent

Open this folder as a project in Claude Code or OpenCode. The `video-studio` server is already set up in `.mcp.json` and `opencode.jsonc`; approve it if asked. In OpenCode choose a model marked Free, and check that `video-studio` shows as connected (it can take a few seconds). Then ask:

> Make a 45-second film on how vaccines train the immune system, for 12-year-olds. Use the pictures in C:\pics.

The agent writes the script and can draw its own scenes, so its films are richer than the web page's. The studio is free; the agent uses whatever plan or free model you already have.

## From a terminal

    studio make examples\rainbow.txt --image examples\rainbow.png --pictures 1
    studio render <project> [draft|looks|delivery]
    studio build|check|snapshot <project>

## Other computers

On Linux or macOS install Node.js 22+, Python 3.10 to 3.13 and FFmpeg, then run `npm ci && npm run setup && npm run web`. AI painting is set up for Windows only. For Claude Code there, change the command in `.mcp.json` to `node` with the arguments in `opencode.jsonc`.

`.github/workflows/render.yml` renders on GitHub, free for public repositories. That makes the project's files public.

## If something goes wrong

- **A picture cannot be painted:** close other programs. It needs about 2 GB of free memory.
- **Setup stops:** run it again. Finished parts are kept.
- **Rendering is slow:** choose Draft and close other programs. The studio renders faster when more memory is free.

## Licences

| Part | Licence |
|---|---|
| HyperFrames, Kokoro voice model, Depth Anything V2 Small | Apache-2.0 |
| kokoro-onnx, stable-diffusion.cpp | MIT |
| DreamShaper 8 LCM image model | CreativeML OpenRAIL-M: commercial use allowed, with a list of forbidden uses |
| GSAP | Free standard licence |
| FFmpeg | GPL, used as a separate program |

The cartoon library and the music are made by this project's own code. Cloudflare and NVIDIA picture services are optional, off by default and need your own key.