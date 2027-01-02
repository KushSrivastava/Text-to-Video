// The eight shots. Each takes the 3D world and returns a function that draws the shot at a time in seconds.
const SCENES = {
  // 1. Wide: the black car alone on the highway.
  cruise(R) {
    const { place, line1, south, BLACK, wave, lerp, step } = R;
    const y = (t) => 180 + 52 * t;
    const black = (t) => { const s = y(t), q = line1.go(s, 1.5 + 0.12 * Math.sin(t * 1.4)); return place(BLACK, { ...q, spin: s * 0.21, roll: 0.006 * wave(t, 1), pitch: 0.004 * wave(t, 2) }); };
    return (t) => {
      const c = black(t), k = step(t, 0, 3.3), p = [c.x + lerp(12.4, 5.6, k), c.y + lerp(-9.5, -7.6, k), lerp(4.2, 1.2, k) + 0.02 * wave(t)];
      R.frame({ camera: { p, look: [c.x + lerp(2.2, 1.1, k), c.y + lerp(4.6, 2.6, k), lerp(1.7, 1.2, k)], fov: 60, roll: 0.006 * wave(t, 4), v: [0, 52, 0] }, cars: [c], rush: 0.7,
        things: [() => R.rail(south, p[1] + 2990, p[1] + 3220, 8.2), () => R.posts(south, p[1] + 2996, p[1] + 3200, -8.2), () => R.lampPosts(south, p[1] + 3000, p[1] + 3300, 9.6)] });
    };
  },
  // 2. From behind the black car: the red one shoots in and pulls level.
  arrival(R) {
    const { place, line1, south, BLACK, RED, wave, keys, step } = R;
    const y = (t) => 380 + 54 * t, gain = keys([[0, -19], [0.5, -9.5], [1.1, 0.2], [1.6, 3], [2.4, 3.2], [3.2, 1.2], [4, 0.2]]);
    const black = (t) => { const s = y(t); return place(BLACK, { ...line1.go(s, 2.4 + 0.35 * step(t, 0.7, 1.3)), nose: 0.035 * (step(t, 0.7, 0.95) - step(t, 1, 1.35)), spin: s * 0.21, roll: 0.008 * wave(t, 1), pitch: 0.018 * step(t, 2.35, 2.6) + 0.004 * wave(t, 2), flame: 0.5 * (step(t, 2.3, 2.36) - step(t, 2.44, 2.62)) + 0.4 * (step(t, 2.7, 2.75) - step(t, 2.8, 2.95)) }); };
    const red = (t) => { const s = y(t) + gain(t); return place(RED, { ...line1.go(s, -2 - 0.5 * (1 - step(t, 0.4, 1.3))), nose: 0.03 * (step(t, 0.5, 0.9) - step(t, 0.9, 1.5)), spin: s * 0.21, roll: 0.01 * wave(t, 5), pitch: 0.02 * (1 - step(t, 1.2, 1.8)) + 0.004 * wave(t, 6), flame: 0.7 * (step(t, 0.95, 1.0) - step(t, 1.08, 1.3)) }); };
    return (t) => {
      const b = black(t), r = red(t), jolt = step(t, 0.45, 0.65) * (1 - step(t, 0.9, 1.7)), pull = step(t, 0.9, 2.2);
      const p = [0.35 - 0.1 * pull, b.y - 7.6 - 1.1 * pull, 1.75 + 0.05 * jolt * wave(t * 2.2) + 0.015 * wave(t)];
      R.frame({ camera: { p, look: [0.35 + 0.95 * pull, b.y + 12, 0.95 + 0.12 * jolt * wave(t * 2, 3)], fov: 62 + 5 * jolt, roll: 0.02 * jolt * wave(t * 2, 7) + 0.004 * wave(t, 4), v: [0, 54, 0] }, cars: [b, r], rush: 1,
        things: [() => R.rail(south, p[1] + 2996, p[1] + 3220, 8.2), () => R.posts(south, p[1] + 2996, p[1] + 3200, -8.2), () => R.lampPosts(south, p[1] + 3000, p[1] + 3300, 9.6)] });
    };
  },
  // 3. Low from the side: they surge forward and swap the lead.
  duel(R) {
    const { place, line1, south, BLACK, RED, wave, keys, step, lerp } = R;
    const y = (t) => 520 + 58 * t, bg = keys([[0, 7.4], [0.9, 4.2], [1.9, -1.6], [2.8, -3.6], [3.4, -3]]), rg = keys([[0, -2.6], [0.45, -2.3], [1.1, 0.2], [1.9, 2.7], [2.8, 3.4], [3.4, 3.1]]);
    const pop = (t, a) => step(t, a, a + 0.05) - step(t, a + 0.12, a + 0.32);
    const black = (t) => { const s = y(t) + bg(t); return place(BLACK, { ...line1.go(s, 1.9), spin: s * 0.21, roll: 0.007 * wave(t, 1), pitch: 0.012 * step(t, 2, 2.5) + 0.004 * wave(t, 2), flame: 0.8 * pop(t, 2.05) + 0.5 * pop(t, 2.62) }); };
    const red = (t) => { const s = y(t) + rg(t); return place(RED, { ...line1.go(s, -1.7), spin: s * 0.21, roll: 0.008 * wave(t, 5), pitch: 0.014 * (step(t, 0.35, 0.8) - step(t, 1.5, 2.1)) + 0.004 * wave(t, 6), flame: 0.9 * pop(t, 0.42) + 0.6 * pop(t, 1.05) }); };
    return (t) => {
      const m = y(t), q = m - 900, k = step(t, 0.1, 2.7), p = [lerp(7.9, 9.9, k), q + lerp(-6, 1, k), 0.78 + 0.02 * wave(t)];
      R.frame({ camera: { p, look: [1, q + lerp(3.4, 0.9, k), 0.86 + 0.02 * wave(t, 3)], fov: lerp(64, 72, k), roll: 0.03 - 0.05 * k + 0.008 * wave(t, 4), v: [0, 58, 0] }, cars: [black(t), red(t)], rush: 1,
        things: [() => R.rail(south, p[1] + 2900, p[1] + 3220, 8.2), () => R.lampPosts(south, p[1] + 2900, p[1] + 3300, 9.6)] });
    };
  },
  // 4. Through the driver's eyes: the circle comes closer. Then a held breath.
  circle(R) {
    const { place, line1, south, RED, wave, keys, step, travel, lerp, clamp, rnd, PI } = R, T = 3.333;
    const speed = keys([[0, 60], [1.15, 60], [1.7, 42], [2.4, 25], [2.55, 4], [2.98, 3], [3.1, 24], [3.4, 24]]), run = travel(speed, T), end = line1.near(3.4, -54)[0];
    const s = (t) => end - run(T) + run(t), gap = keys([[0, 15], [1.2, 13], [2.4, 7.6], [3.4, 7.4]]), stop = (t) => step(t, 1.18, 1.26) * (1 - step(t, 3.02, 3.12));
    const flash = (t) => (t < 1.7 ? stop(t) * (0.55 + 0.45 * Math.sign(Math.sin((t - 1.18) * 42))) : stop(t));
    const red = (t) => { const q = s(t) + gap(t); return place(RED, { ...line1.go(q, -1.6 + 1.2 * step(t, 2, 3.3)), nose: 0.12 * step(t, 2.9, 3.33), steer: -0.12 * step(t, 2.2, 2.9), spin: q * 0.21, roll: 0.008 * wave(t, 5), pitch: -0.03 * stop(t), brake: flash(t) }); };
    const hold = (t) => step(t, 2.42, 2.6) * (1 - step(t, 2.95, 3.08));
    return (t) => {
      const e = line1.go(s(t), 0.9), a = line1.go(s(t) + lerp(26, 15, step(t, 1.5, 3)), 0.4), dive = stop(t) * (1 - hold(t) * 0.4), sh = wave(t * 1.6) * (1 - hold(t));
      const p = [e.x, e.y, 1.12 - 0.05 * dive + 0.012 * sh], turn = -10 * step(t, 2.0, 2.5) + 58 * step(t, 2.98, 3.33) + 2.5 * sh;
      const rpm = clamp(t < 1.15 ? 0.72 + 0.28 * ((t * 1.6) % 1) : 0.75 - 0.6 * step(t, 1.2, 2.4) + 0.55 * step(t, 3, 3.33));
      R.frame({ camera: { p, look: [a.x, a.y, 0.98 - 0.35 * dive + 0.05 * sh], fov: 66 - 9 * hold(t), roll: 0.006 * sh + 0.05 * step(t, 3, 3.33), v: [0, speed(t), 0] }, cars: [red(t)], beams: false, rush: 1 - hold(t),
        things: [() => R.rail(south, p[1] + 2999, 2962, 8.2), () => R.posts(south, p[1] + 2999, 2960, -8.2), () => R.lampPosts(south, p[1] + 3000, 2965, 9.6), () => R.islandBoards(), () => [R.sign(9.6, -104), R.sign(-9.6, -104)]], front: () => cockpit(turn, rpm, dive, sh) });
    };
    function cockpit(turn, rpm, dive, sh) {
      const lights = Array.from({ length: 9 }, (_, i) => `<rect x="${830 + i * 30}" y="908" width="22" height="13" rx="4" fill="${i / 9 < rpm ? (i < 4 ? "#59e08a" : i < 7 ? "#ffd24a" : "#ff3b2f") : "#2a2730"}"/>`).join("");
      const hand = (a, flip) => { const x = 262 * Math.cos(a), y = 262 * Math.sin(a), d = (a * 180) / PI; return `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${(d + 90).toFixed(1)}) scale(${flip} 1)"><path d="M-64 -34Q-70 -58 -40 -60L44 -56Q70 -52 66 -22L60 46Q54 74 18 72L-34 66Q-62 60 -62 30Z" fill="#b3201d"/><path d="M-60 -36Q-64 -56 -40 -58L42 -54Q62 -50 62 -30Q10 -44 -60 -36Z" fill="#e0453a"/><path d="M-56 -8L58 -4M-56 18L56 22M-52 42L52 46" stroke="#7d1212" stroke-width="7" fill="none"/></g>`; };
      const dy = 22 * dive + 5 * sh;
      return `<g transform="translate(0 ${(-dy * 1.4).toFixed(1)})"><path d="M250 1130L392 872Q1040 792 1668 872L1820 1130Z" fill="#17151d"/><path d="M392 872Q1040 792 1668 872L1662 884Q1040 806 398 884Z" fill="#ff9d63" opacity=".85"/><path d="M940 832L1006 829L1000 1130L870 1130ZM1064 829L1130 832L1206 1130L1076 1130Z" fill="#b9b4c4" opacity=".7"/><path d="M470 900Q700 862 860 850L760 1130H420Z" fill="#3a3044" opacity=".6"/></g>`
        + `<g transform="translate(0 ${dy.toFixed(1)})"><path d="M-40 1140V962Q960 872 1960 962V1140Z" fill="#0f0c14"/><path d="M-40 962Q960 872 1960 962V972Q960 884 -40 972Z" fill="#4b3240"/></g>`
        + `<path d="M0 0H232L20 700L0 720Z M1920 0H1688L1900 700L1920 720Z" fill="#0c0911"/><path d="M232 0L20 700L30 700L250 0ZM1688 0L1900 700L1890 700L1670 0Z" fill="#5a3745"/><path d="M0 0H1920V40Q960 78 0 40Z" fill="#0c0911"/>`
        + `<g transform="translate(${(3 * sh).toFixed(1)} ${(4 * sh).toFixed(1)})"><path d="M948 40H972V96H948Z" fill="#0c0911"/><rect x="770" y="84" width="380" height="96" rx="26" fill="#0c0911"/><rect x="782" y="95" width="356" height="74" rx="18" fill="#6d5a8c"/><path d="M782 140Q960 118 1138 140V151Q1138 169 1120 169H800Q782 169 782 151Z" fill="#453a55"/><path d="M930 134L990 134L1050 169H870Z" fill="#2c2734"/></g>`
        + `<g transform="translate(960 ${(1112 + dy).toFixed(1)})"><g transform="rotate(${(-turn).toFixed(2)})"><circle r="250" fill="none" stroke="#2e2636" stroke-width="50"/><path d="M-242 -108A265 265 0 0 1 242 -108" fill="none" stroke="#6b4152" stroke-width="7"/><path d="M-20 -276H20V-226H-20Z" fill="#ff3b2f"/><path d="M-232 -24L-70 -46H70L232 -24V34L70 62H-70L-232 34Z" fill="#211b28"/><circle r="66" fill="#2d2536"/><circle r="40" fill="#17131c"/>${hand(-PI + 0.32, 1)}${hand(-0.32, -1)}</g></g><g transform="translate(0 ${dy.toFixed(1)})">${lights}</g>`;
    }
  },
  // 5. High: both cars drift around the circle.
  drift(R) {
    const { place, plan, line1, BLACK, RED, wave, keys, step, travel, lerp, clamp, PI } = R, T = 6;
    const speed = keys([[0, 26], [1, 21], [3, 19.5], [5, 20], [6, 22]]), run = travel(speed, T), end = line1.near(-31, 6.6)[0], s = (t) => end - run(T) + run(t);
    const bn = keys([[-0.5, 0], [0.4, 0.03], [0.85, -0.1], [1.45, 0.42], [2.1, 0.68], [3.4, 0.6], [4.3, 0.7], [5.4, 0.5], [6, 0.42]]), rn = keys([[-0.5, 0], [0.3, 0.02], [0.7, -0.07], [1.3, 0.3], [2, 0.44], [3.2, 0.38], [4.4, 0.45], [5.4, 0.32], [6, 0.26]]);
    const black = (t) => { const q = s(t) - 3.4 + 2.2 * step(t, 2, 5), n = bn(t); return place(BLACK, { ...line1.go(q, lerp(0.7, -3, step(t, 0.7, 2.2)) - 0.5 * step(t, 3.6, 4.6)), nose: n, steer: clamp(-n * 0.95 + 0.05 * wave(t), -0.6, 0.6), spin: q * 0.3, roll: -0.05 * clamp(n * 2), pitch: 0.012, brake: 1 - step(t, 0.4, 0.7) }); };
    const red = (t) => { const q = s(t) + 3.6 - 1.6 * step(t, 2, 5), n = rn(t); return place(RED, { ...line1.go(q, lerp(-0.6, 1.7, step(t, 0.6, 2))), nose: n, steer: clamp(-n * 0.7 + 0.05 * wave(t, 3), -0.6, 0.6), spin: q * 0.26, roll: -0.045 * clamp(n * 2.4), pitch: 0.01, brake: 1 - step(t, 0.3, 0.6) }); };
    const bp = plan(BLACK, black, (t) => clamp((Math.abs(bn(t)) - 0.12) * 2.6), -0.2, T, { life: 2.1, rate: 17, size: 1.15 }), rp = plan(RED, red, (t) => clamp((Math.abs(rn(t)) - 0.1) * 2.6) * 0.72, -0.2, T, { life: 1.5, rate: 11, size: 0.9 });
    return (t) => {
      const b = black(t), r = red(t), m = [(b.x + r.x) / 2, (b.y + r.y) / 2], k = step(t, 0.2, 3), turn = keys([[0, -1.45], [1.4, -1.1], [2.6, -0.3], [3.8, 0.72], [5, 1.62], [6, 2.2]])(t);
      const far = lerp(62, 40, k), p = [far * Math.cos(turn), far * Math.sin(turn), lerp(26, 7, k) + 0.05 * wave(t)], w = lerp(0.5, 0.97, k);
      R.frame({ camera: { p, look: [m[0] * w, m[1] * w, 0.4], fov: lerp(54, 38, k), roll: 0.05 * step(t, 1, 2.5) * (1 - step(t, 5, 6)) + 0.004 * wave(t, 2) }, cars: [b, r],
        flat: () => R.tyreMarks(bp, t) + R.tyreMarks(rp, t), things: [() => R.smoke(bp, t), () => R.smoke(rp, t), () => R.islandBoards()] });
    };
  },
  // 6. Low at the exit: they take the left road, still sliding.
  exit(R) {
    const { place, plan, line1, west, BLACK, RED, wave, keys, step, travel, clamp, lerp } = R, T = 3.333;
    const speed = keys([[0, 20], [0.8, 23], [1.8, 30], [3.33, 42]]), run = travel(speed, T), from = line1.near(-13, 19.8)[0], s = (t) => from + run(t);
    const bn = keys([[-1, 0.6], [0, 0.6], [0.7, 0.55], [1.2, 0.3], [1.65, -0.1], [2.1, 0.04], [2.6, 0]]), rn = keys([[-1, 0.42], [0, 0.4], [0.6, 0.32], [1.1, 0.1], [1.5, -0.04], [2, 0]]);
    const pop = (t, a) => step(t, a, a + 0.05) - step(t, a + 0.14, a + 0.36);
    const black = (t) => { const q = s(t) - 3.6 - 2.2 * step(t, 0.3, 1.1) + 3.6 * step(t, 1.5, 3.3), n = bn(t); return place(BLACK, { ...line1.go(q, lerp(-3, -3.7, step(t, 0.2, 1.1)) + 1.6 * step(t, 1.6, 3)), nose: n, steer: clamp(-n * 0.95, -0.6, 0.6), spin: q * 0.26, roll: -0.05 * clamp(n * 2, -1, 1), pitch: 0.02 * step(t, 1.4, 1.8), flame: 0.9 * pop(t, 1.95) }); };
    const red = (t) => { const q = s(t) + 1.2 + 3.2 * step(t, 0.3, 1.8), n = rn(t); return place(RED, { ...line1.go(q, lerp(1.7, 0.7, step(t, 0.2, 1.4))), nose: n, steer: clamp(-n * 0.7, -0.6, 0.6), spin: q * 0.24, roll: -0.045 * clamp(n * 2.4, -1, 1), pitch: 0.02 * step(t, 1.2, 1.6), flame: 0.9 * pop(t, 1.72) }); };
    const bp = plan(BLACK, black, (t) => clamp((Math.abs(bn(t)) - 0.08) * 2.6) * (1 - step(t, 1.5, 2)), -1.3, T, { life: 1.9, rate: 17, size: 1.1 }), rp = plan(RED, red, (t) => clamp((Math.abs(rn(t)) - 0.08) * 2.8) * 0.7 * (1 - step(t, 1.3, 1.8)), -1.3, T, { life: 1.5, rate: 11, size: 0.9 });
    return (t) => {
      const b = black(t), r = red(t), near = step(t, 0.95, 1.4) * (1 - step(t, 1.7, 2.4)), p = [-47 - 27 * step(t, 1.45, 3.7), -5 + 1.2 * step(t, 1.8, 3.3), 1.05 + 0.1 * near * wave(t * 2)];
      const aim = [(b.x + r.x) / 2 - 1.6 * step(t, 0.7, 1.3), (b.y + r.y) / 2];
      R.frame({ camera: { p, look: [aim[0], aim[1], 0.95 + 0.05 * near * wave(t * 2, 3)], fov: lerp(27, 70, step(t, 0.35, 1.35)) - 30 * step(t, 1.7, 3.2), roll: 0.03 * near * wave(t * 1.7, 5) }, cars: [b, r],
        flat: () => R.tyreMarks(bp, t) + R.tyreMarks(rp, t), things: [() => R.smoke(bp, t), () => R.smoke(rp, t), () => R.islandBoards(), () => R.posts(west, 24, 130, -7.4), () => R.posts(west, 24, 130, 7.6)] });
    };
  },
  // 7. Chase: they flick the other way and drift right.
  flick(R) {
    const { place, plan, line1, west, BLACK, RED, wave, keys, step, travel, clamp, lerp } = R, T = 3.333;
    const speed = keys([[0, 34], [0.7, 27], [1.8, 22.5], [2.6, 25], [3.33, 33]]), run = travel(speed, T), from = line1.near(-122, 0)[0], s = (t) => from + run(t);
    const bn = keys([[-0.5, 0], [0, 0.02], [0.42, 0.24], [0.95, -0.35], [1.4, -0.7], [2.2, -0.62], [2.8, -0.3], [3.2, 0.04], [3.5, 0]]), rn = keys([[-0.5, 0], [0, 0.02], [0.36, 0.17], [0.85, -0.28], [1.3, -0.46], [2, -0.4], [2.6, -0.14], [3, 0.02], [3.5, 0]]);
    const black = (t) => { const q = s(t) - 1.2, n = bn(t); return place(BLACK, { ...line1.go(q, 2.1 + 2.7 * step(t, 0.7, 1.75) - 2.4 * step(t, 2.3, 3.3)), nose: n, steer: clamp(-n * 0.95 + 0.05 * wave(t), -0.6, 0.6), spin: q * 0.28, roll: -0.055 * clamp(n * 2, -1, 1), pitch: 0.018 * step(t, 2.2, 2.8) - 0.02 * (step(t, 0.1, 0.3) - step(t, 0.7, 1)), brake: step(t, 0.12, 0.2) - step(t, 0.75, 0.95) }); };
    const red = (t) => { const q = s(t) + 2.6, n = rn(t); return place(RED, { ...line1.go(q, -1.5 - 0.7 * step(t, 0.8, 1.6) + 0.6 * step(t, 2.4, 3.2)), nose: n, steer: clamp(-n * 0.7 + 0.04 * wave(t, 3), -0.6, 0.6), spin: q * 0.25, roll: -0.05 * clamp(n * 2.4, -1, 1), pitch: 0.018 * step(t, 2.1, 2.7), brake: step(t, 0.05, 0.13) - step(t, 0.65, 0.85), flame: 0.9 * (step(t, 2.55, 2.6) - step(t, 2.68, 2.95)) }); };
    const bp = plan(BLACK, black, (t) => clamp((Math.abs(bn(t)) - 0.14) * 2.6), -0.2, T, { life: 1.7, rate: 18, size: 1.05 }), rp = plan(RED, red, (t) => clamp((Math.abs(rn(t)) - 0.12) * 2.8) * 0.65, -0.2, T, { life: 1.3, rate: 11, size: 0.85 });
    const tail = (t) => black(t).put([-2.15, 0.85, 0.62]), back = (t) => { const c = black(t); return [-Math.cos(c.h), -Math.sin(c.h)]; };
    return (t) => {
      const b = black(t), r = red(t), lag = lerp(9.2, 10.8, step(t, 0.4, 1.6)), e = line1.go(s(t) - lag, 1.6 + 1.2 * step(t, 0.8, 1.8)), w = 0.5 + 0.34 * step(t, 1.1, 1.6) * (1 - step(t, 2.2, 2.9)), m = [b.x * w + r.x * (1 - w), b.y * w + r.y * (1 - w)], hit = step(t, 1.5, 1.6) * (1 - step(t, 1.9, 2.3));
      const p = [e.x, e.y, 2.15 + 0.5 * step(t, 0.8, 2) + 0.08 * hit * wave(t * 2.2) + 0.015 * wave(t)];
      R.frame({ camera: { p, look: [m[0], m[1], 0.7 + 0.08 * hit * wave(t * 2, 3)], fov: 62, roll: 0.07 * step(t, 0.7, 1.4) * (1 - step(t, 2.5, 3.2)) + 0.02 * hit * wave(t * 2, 5), v: [Math.cos(e.h) * speed(t), Math.sin(e.h) * speed(t), 0] }, cars: [b, r], rush: 0.6,
        flat: () => R.tyreMarks(bp, t) + R.tyreMarks(rp, t),
        things: [() => R.smoke(bp, t), () => R.smoke(rp, t), () => R.sparks([[1.55, 2.05, tail, back, 3]], t), () => R.rail(west, 70, 230, 7.35), () => R.posts(west, 40, 230, -7.6), () => R.bendBoards()] });
    };
  },
  // 8. Wide: side by side into the sunset.
  sunset(R) {
    const { place, line1, west, BLACK, RED, wave, keys, step, lerp, WEST, BEND } = R;
    const from = line1.near(WEST - BEND, 90)[0], y = (t) => from + 50 * t + 6 * t * t, bg = keys([[0, -0.6], [1.2, 0.8], [2.2, -0.3], [3.4, 0]]), pop = (t, a) => step(t, a, a + 0.05) - step(t, a + 0.14, a + 0.4);
    const black = (t) => { const q = y(t) + bg(t); return place(BLACK, { ...line1.go(q, 1.75), spin: q * 0.21, roll: 0.007 * wave(t, 1), pitch: 0.014 + 0.004 * wave(t, 2), flame: 0.9 * pop(t, 0.35) + 0.7 * pop(t, 1.05) }); };
    const red = (t) => { const q = y(t) - bg(t); return place(RED, { ...line1.go(q, -1.75), spin: q * 0.21, roll: 0.007 * wave(t, 5), pitch: 0.014 + 0.004 * wave(t, 6), flame: 0.9 * pop(t, 0.5) + 0.7 * pop(t, 1.25) }); };
    return (t) => {
      const b = black(t), r = red(t), k = step(t, 0.5, 3.4), m = (b.y + r.y) / 2, k2 = k ** 1.7, back = lerp(8.2, 31, k2), p = [WEST - BEND + lerp(1.2, 4.2, k), m - back, lerp(1.15, 6.6, k2) + 0.015 * wave(t)];
      R.frame({ camera: { p, look: [WEST - BEND - lerp(1.4, 9, k), m + lerp(12, 50, k), lerp(1.5, 4.2, k2)], fov: lerp(64, 58, k), roll: 0.004 * wave(t, 4), v: [0, 50 * (1 - k * 0.5), 0] }, cars: [b, r], rush: 1 - 0.7 * k,
        things: [() => R.posts(west, 280, 900, -7.6), () => R.posts(west, 280, 900, 7.6), () => R.lampPosts(west, 280, 1000, -9.2)] });
    };
  },
};
