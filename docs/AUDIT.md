# Repository audit and action plan

Written on 26 December 2026. Sections 1 to 4 were written before the changes, section 5 after them. 19 repositories, one rule: nothing may ever cost money.

I read the structure of every repository and the code that matters to this studio: agent loops, tool servers, job queues, retries, caches and licences. I did not read all of their roughly 50,000 files, and I did not read the source of FFmpeg, which we only run.

## 1. What each repository does best, and how we use it

**Adopt** means we rebuild the idea in our own code. **Integrate** means we run it. **Ignore** means it cannot help here.

| Repository | Licence | What it does best | Decision |
|---|---|---|---|
| locally-uncensored | AGPL-3.0 | Failed tools answer with what to do next. Calls that repeat are caught. Only "not now" errors are retried. | Adopt. Its licence forbids copying code into ours. |
| freefield | MIT | One description file per app; forms, checks and tests come from it. Clear download errors. | Adopt the "one description" idea. The models need a 24 GB NVIDIA card. |
| 3d-animator-lite | Own licence | Real 3D sea, rain and light, drawn by code alone. | Do not copy. The licence bans its files, even rewritten, from any repository. You may use it yourself outside this project. |
| opentv | Apache-2.0 | Short tool answers, a guard around each agent turn, one safe message per kind of failure. | Adopt. Its picture and video models are paid. |
| open-higgsfield (wide-trace) | None given | A typed catalogue of video models. | Ignore. No licence, and every model is paid. |
| Open-Higgsfield (synvia) | MIT | Skills the agent loads only when needed. A picture worker that exits and gives its memory back. | Adopt the skills idea. The agent itself needs a paid Claude key. |
| openjutsu | MIT | Swapping faces and objects with ComfyUI. | Ignore. It needs a strong graphics card, and we do not put real people into invented scenes. |
| VoiceStudio | AGPL-3.0 | One line for heavy jobs, jobs that survive a restart, several voice engines side by side. | Adopt the ideas only, because of the licence. |
| FreeVideo | Apache-2.0 | The best agent server here: status calls that wait, errors with a code and a next step, turns for the graphics card. | Adopt. Its video model needs an NVIDIA RTX card. |
| hyperframes | Apache-2.0 | Films from web pages. | Integrated already. |
| FFmpeg | LGPL/GPL | Joining, mixing and measuring film. | Integrated already. We now let it do much more. |
| rapier | Apache-2.0 | Exact physics. | Ignore. Our falling rocks are drawn from the picture and need no physics engine. |
| TheaterJS | MIT | Typing effect. | Ignore. GSAP does this already. |
| postprocessing | Zlib | Glow, grain and lens effects in the browser. | Adopted earlier in `scripts/depth.py`. |
| Tone.js | MIT | Music in the browser. | Ignore. `scripts/music.py` composes without a browser. |
| remotion | Own licence | Films from React; finished parts are reused. | Adopt the reuse idea. Two film engines would only double the work. |
| moviepy | MIT | Joins clips without a browser. | Adopt the idea with FFmpeg directly. |
| MoneyPrinter | MIT | A free local model writes the script. A small job queue that can be cancelled. | Adopt both. |
| motion-skills | MIT | Craft rules split into small skills. | Adopt. |

## 2. Where we were weaker

Measured on this laptop (Intel i5-1235U, 8 GB of memory, no NVIDIA card).

| Weak point | What happened | Who does it better |
|---|---|---|
| Two agents at once | Each could start the 1.7 GB picture painter at the same time and fill the memory | VoiceStudio, FreeVideo |
| A typing mistake in a project name | An empty project appeared and a render started that could only fail | FreeVideo, opentv |
| Error messages | `ENOENT: no such file or directory, open 'C:\...'` and no hint | locally-uncensored |
| Painting jobs | Known only to the program that started them; lost when it closed | VoiceStudio, MoneyPrinter |
| Waiting | The agent had to ask again and again, and each question costs a full turn | FreeVideo |
| Films made only of moving pictures | A browser photographed finished film again: 64 seconds for a 20-second film | moviepy, FFmpeg |
| Rendering twice | An unchanged film was rendered from the start | remotion |
| Words | The page could not write a script. "How volcanoes work" was refused | MoneyPrinter |
| Voices | One voice engine only | VoiceStudio |
| Guidance | All rules were sent to the agent with every request | synvia, motion-skills, hyperframes |

## 3. Zero-cost mapping

| Paid part in the reference projects | What we use | Cost |
|---|---|---|
| Claude, OpenAI or Gemini writes the script | 1. A model on this computer (Ollama, LM Studio, llama.cpp). 2. OpenRouter models whose every price is 0. 3. Gemini or Groq free plans. All are optional and off until you set them up | 0 |
| An AI model splits the script into scenes | Fixed rules in `src/director.mjs` and `src/idea.mjs`. No model at all | 0 |
| Flux, Seedream or Nano Banana paints pictures | DreamShaper on this computer | 0 |
| Kling, Veo, Seedance or Wan makes the movement | `scripts/depth.py` on this computer | 0 |
| ElevenLabs speaks | Kokoro on this computer. Supertonic is a second, optional engine | 0 |
| Suno writes music | `scripts/music.py` and `scripts/sound.py` | 0 |
| AssemblyAI writes subtitles | We know every word and when it is spoken | 0 |

How the studio keeps this true:

- **OpenRouter:** the studio reads the live price list and accepts a model only when all its prices are 0. This matters: on 26 December three models showed 0 per word but still charged for each request. It also stops if an answer reports any cost.
- **Local model:** only an address on this computer is accepted.
- **Gemini and Groq:** the studio cannot see whether your account has billing. Use a key only from an account without a card. Google uses free-plan text to improve its products.
- With nothing set up, everything still works as before. Only "write the words for me" is missing.

### Cannot run for free here, so we leave it out

- AI video models (Wan, LTX, MiniMax H3): they need an NVIDIA card with 8 to 24 GB, or a paid service.
- Face, body and object swaps; lip-sync on real people.
- Rented graphics cards (RunPod, Vast.ai, Modal) and the paid clouds of opentv, Higgsfield and locally-uncensored.

## 4. Action plan, most useful first

| Step | Files | Result |
|---|---|---|
| 1. Take turns, and survive a restart | new `src/jobs.mjs`; `media.mjs`, `render.mjs`, `server.mjs` | One heavy job at a time on the whole computer. Files are never half written |
| 2. Clear errors and short waits for agents | `jobs.mjs`, `server.mjs`, `paths.mjs` | Every failure says what to do next. Status calls wait for news |
| 3. Join moving pictures without a browser | new `src/join.mjs`; `depth.py`, `compile.mjs`, `studio.mjs`, `render.mjs` | Much faster renders, and the picture is compressed only once |
| 4. Do not render twice | `render.mjs` | An unchanged film is ready at once |
| 5. A free writer with replaceable models | new `src/writer.mjs`; `make.mjs`, `web.mjs`, `web.html`, `cli.mjs`, `.env.example` | "How volcanoes work" becomes a script you can read and change first |
| 6. A second voice engine | `scripts/tts.py`, `media.mjs`, `setup.mjs` | Ten more voices, chosen by name |
| 7. Skills | new `.claude/skills/`; shorter `AGENTS.md` | Claude Code and OpenCode load detailed rules only when needed |
| 8. A health check | new `src/doctor.mjs`; `cli.mjs` | One command shows what is ready and what is missing |
| 9. Proof | `test/` | A test for each part above |

Not now: a full 3D engine, a second film engine, and AI video on Kaggle.

## 5. What was built, and what it changed

All nine steps are done. Measured on the same laptop with the 20-second motorcycle film (six moving shots, 1080 x 1920).

| | Before | After |
|---|---|---|
| Rendering the finished film | 64 s | 5 s |
| Rendering it again, unchanged | 64 s | 0.4 s |
| Building all six moving shots, laptop busy with other programs | 192 s | 99 s |
| Rules sent to the agent with every request (`AGENTS.md`) | 5,360 characters | 1,956 characters |
| Two programs making films at once | Both could start heavy work together and fill the memory | They take turns, and the page says that it is waiting |
| A mistyped project name | An empty project and a render that failed | "There is no project called ... Did you mean ..." |

- The picture is compressed once instead of twice, and it now carries the colour label that players expect.
- The faster build came from measuring: one kind of number silently doubled the size of every calculation, and pictures were worked out one at a time.
- Only films made entirely of moving pictures, without words on the screen, are joined in 5 seconds. Films with captions or drawn scenes still need the browser.

**Changed after testing.** The plan was to let Supertonic speak all Hindi. A listening model (Whisper small) then wrote down what it heard. In the first test (three sentences, two voices each) it got 14% of the letters wrong with Kokoro and 12% with Supertonic. In the second (ten new sentences) it was 16% and 18%, and one Supertonic sentence was badly garbled. That is no real difference, so Kokoro stays the normal Hindi voice and nothing extra is downloaded.

**Not tested.** The free writer was tested with a pretend model on this laptop, because no real model or key is set up here. The rules for prices, wrong answers and refused addresses have tests; the quality of a real model's writing has not been judged.
