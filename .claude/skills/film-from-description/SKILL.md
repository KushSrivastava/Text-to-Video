---
name: film-from-description
description: Make a film from a described scene, such as "Make a cinematic video of a boy riding in the rain". Use it when the user describes what should be seen and gives no words to read aloud.
---

# Film from a description

The request is not a script. Never narrate it.

1. Write the film as a chain of 4 to 8 shots: wide view, the person, the view through their eyes, the event, what they do after it. Change the shot size at every cut and keep the direction of travel the same.
2. Show the shots as a table (shot, what is seen, what moves) and wait for the user's yes.
3. Paint all shots with one `create_images` call, then call `images_status`. It waits for news by itself.
4. Save the plan: `image` scenes with `move: "depth"`, `cuts: "swift"`, `look: true`, `captions: false`, and no `heading`. Such a film is joined without a browser, so it renders in seconds.
5. `build_video`, look at every still, repaint what is wrong, then `start_render`.

## Prompts for the painter

- It paints things, not stories: "huge pile of boulders blocking a mountain road", never "he faces a landslide".
- Put the most important thing first. Name the viewpoint: "front view, coming towards the camera" or "back view, seen from behind".
- Repeat the same clothes, vehicle, weather and light in every shot. Use one `style` for the film.
- It reads only English and cannot write letters in a picture.
- A bike is a motorbike with an adult rider in a helmet, unless the user says bicycle.

## Movement

| Shot | effects | camera |
|---|---|---|
| Travelling, seen from behind or through the rider's eyes | `ride`, `engine` | `push` |
| Travelling, seen from the front | `lead`, `engine` | `push` |
| Landslide | `dust`, `rocks`, `slide` | `pull` |
| Weather | `rain`, `snow` or `fog`, in every shot | |
| Hand-held | `shake` | `left` or `right` |
| Landscape | | `rise` |

- `overlay: "camera"` adds the marks of an action camera. Use it on the shot that looks through that camera.
- `music: "auto:epic"` grows until the first scene with `rocks`. Cut on the beat: calm 66, curious 84, epic 90, happy 104 beats a minute.
- `clip` plays a short AI video the user has, at most two per film.
- Say honestly what cannot move: people do not walk or turn their heads. Never paint the person in a user's photo into a new scene. Show the photo itself with `untouched: true`.