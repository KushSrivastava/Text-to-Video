---
name: drawn-scene
description: Draw and animate a scene with SVG and GSAP for a process, a cross-section, a map or a machine. Use it before writing any compositions/<id>.html file.
---

# Drawn scene

Copy the structure of `projects/demo/compositions/strike.html` into `compositions/<id>.html`. Good scenes are kept in `library/drawings/`: start from one that is close, and rename the scene id everywhere in the copy.

## Must

- Everything goes inside `<template>`. The file name, scene id, `data-composition-id` and timeline key are the same word.
- Prefix every id with the scene id. Draw with inline SVG. Use the plan's palette.
- Use `fromTo`, never `from`. Give a second tween on the same property `immediateRender: false`.
- No `Date.now()`, no unseeded `Math.random()`, no timers, no network, no endless repeats.
- Something moves in every second of the scene. Keep the bottom 20% clear for captions.
- Do not fade the scene in or out. The studio joins scenes by itself.

## Movement

- Things arrive fast and settle: 0.3 to 0.8 seconds, `power3.out` or `power4.out`. They leave in about three quarters of that time.
- Start the items of a group 0.04 to 0.08 seconds apart, half a second in all.
- Keep new things arriving while the scene plays. Do not let finished drawings only float or pulse.
- Fast movement needs a still moment of 0.3 to 0.7 seconds before the biggest event. One camera move and one idea a shot.
- The subject fills 60 to 80% of the picture. Use about six words on screen, and no step numbers or corner labels.
- Large blurs, shadows and masks make the render slow. Use few.