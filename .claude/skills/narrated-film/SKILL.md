---
name: narrated-film
description: Make an explainer, a story or a conversation with a narrator, in English or Hindi. Use it when the user gives a script or a topic to explain, or wants a YouTube video or a Short with a voice.
---

# Narrated film

1. For a finished script and a quick film, call `plan_from_text` and improve the plan it returns.
2. Otherwise write the script first: 2.5 spoken words a second, one idea a scene, 3 to 10 seconds a scene. State no fact you have not checked.
3. Show a table (scene, narration, what moves) and wait for the user's yes.
4. Call `list_library` once. Call `add_image` for each file the user gave, and `create_images` only where a painting beats a drawn scene.
5. `save_video_plan`, `build_video`, look at every still, fix, then render `draft`. Render `delivery` after the user approves.

## Scene types

- `story` is the default for people, animals, places and everyday objects. Give characters different actions from scene to scene.
- `drawn` is for what the library cannot show: a process, a cross-section, a map, a machine. Load the drawn-scene skill.
- `steps`, `bullets`, `stat` and `title` carry structure. Never use two of the same type in a row. `title`, `bullets` and `stat` take `art`: up to two library drawings.
- `image` shows a still. `move: "depth"` gives it a three-dimensional camera move.

## Conversations, Hindi and Shorts

- When a character speaks, set the scene's `voice`, give that character `talk` and the listener `idle`. Keep each person on the same side.
- Hindi: `lang: "hi"` and the voice `hf_alpha`, `hf_beta`, `hm_omega` or `hm_psi`. Write in Devanagari, in everyday words, and write numbers as words.
- A Short (9:16) must earn attention in three seconds: open on movement and the most surprising line, never on a silent title card.

## A series

Save recurring characters with `save_character` and the settings with `save_channel`, and reuse both.