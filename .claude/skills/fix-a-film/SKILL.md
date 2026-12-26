---
name: fix-a-film
description: Check a finished film, fix what is wrong with it, or find out why a build, painting or render failed. Use it after every render and whenever a studio tool returns an error.
---

# Fix a film

1. Read `notes` in `render_status`. It names black, frozen and silent parts and a wrong length.
2. Look at the contact sheet from `build_video` again. Ask of each still: what do I see first, and is it the subject? Is anything cut off, empty or repeated?
3. Name the worst fault, fix only that scene, and build again. Voices, pictures, moving shots and unchanged films are kept, so only the changed part costs time.
4. Render `draft`. Render `delivery` only after the user approves.

## When a tool fails

- The answer ends with `Next:`. Do that. Never repeat the same call without changing something.
- `interrupted`: the program that painted was closed. Call `create_images` again with the same shots.
- `waiting`: another film is using the computer. Do nothing. It starts by itself.
- Anything else: call `check_studio`, and tell the user in plain words what is missing.
- Try the same step at most twice. Then tell the user what you tried and what you saw.