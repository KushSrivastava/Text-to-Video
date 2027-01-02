// A small 3D world drawn as inline SVG: a highway, a circle, two racing cars, smoke and a sunset.
// Every frame is worked out from the time alone, so any frame can be drawn in any order.
// World: x east, y north, z up, in metres. Angles are measured from east, turning left.
function makeRace(ID, svg) {
  const W = 1920, H = 1080, PI = Math.PI;
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const ease = (k) => { k = clamp(k); return k * k * (3 - 2 * k); };
  const step = (t, a, b) => ease((t - a) / (b - a));
  const rnd = (i, j = 0) => { const v = Math.sin(i * 127.1 + j * 311.7 + 17.3) * 43758.5453; return v - Math.floor(v); };
  const wave = (t, k = 0) => Math.sin(t * 7.3 + k) * 0.5 + Math.sin(t * 17.9 + k * 2.1) * 0.3 + Math.sin(t * 31.7 + k * 3.7) * 0.2;
  // Values at given moments, joined by one smooth line that never overshoots: keys([[0, 10], [2, 30]])(1)
  const keys = (list) => {
    const g = list.slice(1).map((q, i) => (q[1] - list[i][1]) / (q[0] - list[i][0]));
    const m = list.map((_, i) => (!i ? g[0] : i === g.length ? g.at(-1) : g[i - 1] * g[i] <= 0 ? 0 : (2 * g[i - 1] * g[i]) / (g[i - 1] + g[i])));
    return (t) => {
      if (t <= list[0][0]) return list[0][1];
      for (let i = 1; i < list.length; i++) if (t <= list[i][0]) {
        const d = list[i][0] - list[i - 1][0], k = (t - list[i - 1][0]) / d, a = k * k * (3 - 2 * k);
        return list[i - 1][1] * (1 - a) + list[i][1] * a + d * (m[i - 1] * k * (1 - k) * (1 - k) - m[i] * k * k * (1 - k));
      }
      return list.at(-1)[1];
    };
  };
  // Distance covered when the speed is given by a function of time.
  const travel = (speed, end) => {
    const dt = 1 / 240, sum = [0];
    for (let i = 1; i <= Math.ceil((end + 0.1) / dt); i++) sum.push(sum[i - 1] + speed((i - 0.5) * dt) * dt);
    return (t) => { if (t <= 0) return t * speed(0); const x = Math.min(t / dt, sum.length - 1.001), i = Math.floor(x); return lerp(sum[i], sum[i + 1], x - i); };
  };

  // ---- colour
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const mix = (a, b, k) => [0, 1, 2].map((i) => a[i] + (b[i] - a[i]) * k);
  const css = (c, a) => { const v = c.map((x) => Math.round(255 * clamp(x))); return a === undefined ? `rgb(${v})` : `rgba(${v},${a.toFixed(3)})`; };

  // ---- vectors and camera
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const unit = (a) => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const NEAR = 0.25;
  let cam = {};
  function setCam({ p, look, fov = 62, roll = 0, v = [0, 0, 0] }) {
    const f = unit(sub(look, p));
    let r = unit(cross(f, [0, 0, 1])), u = cross(r, f);
    const c = Math.cos(roll), s = Math.sin(roll);
    [r, u] = [add([r[0] * c, r[1] * c, r[2] * c], u, s), add([u[0] * c, u[1] * c, u[2] * c], r, -s)];
    const F = W / 2 / Math.tan((fov * PI) / 360), flat = Math.hypot(f[0], f[1]);
    cam = { p, f, r, u, F, v, horizon: H / 2 + (F * f[2]) / Math.max(flat, 0.05), az: Math.atan2(f[1], f[0]) };
    cam.warm = clamp(0.5 + 0.5 * Math.cos(cam.az - SUN_AZ)) ** 0.8;
    cam.haze = mix(HAZE_COOL, HAZE_WARM, cam.warm);
  }
  const eye = (p) => { const d = sub(p, cam.p); return [dot(d, cam.r), dot(d, cam.u), dot(d, cam.f)]; };
  const dir = (d) => [dot(d, cam.r), dot(d, cam.u), dot(d, cam.f)];
  const flat = (e) => [W / 2 + (cam.F * e[0]) / e[2], H / 2 - (cam.F * e[1]) / e[2]];
  const at = (p) => { const e = eye(p); return e[2] > NEAR ? [...flat(e), e[2], cam.F / e[2]] : null; };
  const depth = (p) => dot(sub(p, cam.p), cam.f);
  const n1 = (v) => v.toFixed(1);
  // The outline of a flat shape in the world, cut where it passes behind the camera.
  function shape(points, isEye) {
    const e = isEye ? points : points.map(eye), out = [];
    for (let i = 0; i < e.length; i++) {
      const a = e[i], b = e[(i + 1) % e.length], ina = a[2] > NEAR, inb = b[2] > NEAR;
      if (ina) out.push(flat(a));
      if (ina !== inb) { const k = (NEAR - a[2]) / (b[2] - a[2]); out.push(flat([lerp(a[0], b[0], k), lerp(a[1], b[1], k), NEAR])); }
    }
    if (out.length < 3) return "";
    if (out.every((q) => q[0] < -50) || out.every((q) => q[0] > W + 50) || out.every((q) => q[1] < -50) || out.every((q) => q[1] > H + 50)) return "";
    const box = out.some((q) => Math.abs(q[0] - W / 2) > 3000 || Math.abs(q[1] - H / 2) > 3000) ? inBox(out) : out;
    if (box.length < 3) return "";
    // All shapes turn the same way, so overlapping ones in a single path never cancel out.
    let area = 0; for (let i = 0; i < box.length; i++) { const a = box[i], b = box[(i + 1) % box.length]; area += a[0] * b[1] - b[0] * a[1]; }
    if (area < 0) box.reverse();
    return "M" + box.map((q) => `${n1(q[0])} ${n1(q[1])}`).join("L") + "Z";
  }
  // Shapes that pass close to the camera reach far outside the picture, so they are cut to a frame around it.
  function inBox(p) {
    for (const [i, edge, sign] of [[0, -400, 1], [0, W + 400, -1], [1, -400, 1], [1, H + 400, -1]]) {
      const o = [], side = (q) => (q[i] - edge) * sign;
      for (let j = 0; j < p.length; j++) {
        const a = p[j], b = p[(j + 1) % p.length], da = side(a), db = side(b);
        if (da >= 0) o.push(a);
        if (da >= 0 !== db >= 0) { const k = da / (da - db); o.push([lerp(a[0], b[0], k), lerp(a[1], b[1], k)]); }
      }
      p = o; if (p.length < 3) return [];
    }
    return p;
  }
  const path = (d, fill, more = "") => (d ? `<path d="${d}" fill="${fill}"${more}/>` : "");

  // ---- light
  const SUN_AZ = PI / 2 + 0.3; // a little left of north
  const SUN = [Math.cos(SUN_AZ), Math.sin(SUN_AZ), 0.1];
  const KEY = unit([Math.cos(SUN_AZ + 0.55), Math.sin(SUN_AZ + 0.55), 0.62]);
  const HAZE_WARM = hex("#ffb36b"), HAZE_COOL = hex("#c98b93");
  const SKY = {
    warm: ["#2a2a63", "#6a4590", "#d9607a", "#ff9a5c", "#ffd08a"].map(hex),
    cool: ["#1f2352", "#3d4080", "#7a6097", "#b87f95", "#dba096"].map(hex),
  };
  const fog = (c, d) => mix(c, cam.haze, 1 - Math.exp(-Math.max(0, d) / 330));
  // What a shiny surface mirrors when it looks in direction d.
  function around(d) {
    const sunny = clamp(0.5 + 0.5 * Math.cos(Math.atan2(d[1], d[0]) - SUN_AZ)) ** 2;
    if (d[2] < 0) return mix(mix([0.42, 0.26, 0.25], [0.75, 0.42, 0.24], sunny), [0.12, 0.1, 0.13], clamp(-d[2] * 3.5));
    const low = mix([0.72, 0.52, 0.6], [1.15, 0.76, 0.44], sunny), high = mix([0.24, 0.26, 0.5], [0.42, 0.33, 0.6], sunny);
    return mix(low, high, clamp(d[2] * 1.7) ** 0.7);
  }
  const PAINT = { paint: [0.62, 0.95, 0.09, 1], trim: [0.7, 0.45, 0.03, 0.3], glass: [0.3, 0.1, 0.16, 1.15], metal: [0.6, 0.6, 0.2, 0.7] };
  function lit(color, n, mid, kind, gloss = 1) {
    const [amb, sun, f0, shine] = PAINT[kind], look = unit(sub(mid, cam.p)), facing = clamp(-dot(look, n));
    const light = amb * (0.66 + 0.34 * n[2]) + 0.34 * facing, d = Math.max(0, dot(n, KEY)), back = add(look, n, -2 * dot(look, n));
    const mirror = around(unit(back)), k = gloss * shine * (f0 + (1 - f0) * (1 - facing) ** 4), glint = Math.max(0, dot(unit(back), KEY)) ** 26 * shine * 0.8;
    return [0, 1, 2].map((i) => color[i] * (light * [0.95, 0.88, 1.08][i] + sun * d * [1.25, 1.0, 0.76][i]) + k * mirror[i] + glint * [1, 0.85, 0.6][i]);
  }

  // ---- the cars. Points are [forward, left, up] in metres.
  const curve = (list, k) => { // smooth line through evenly spaced values
    const i = Math.min(Math.floor(k), list.length - 2), f = k - i, a = list[Math.max(0, i - 1)], b = list[i], c = list[i + 1], d = list[Math.min(list.length - 1, i + 2)];
    return b.map((_, j) => 0.5 * (2 * b[j] + (c[j] - a[j]) * f + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * f * f + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * f * f * f));
  };
  function buildCar(o) {
    const body = [], marks = [], cabin = [], wing = [], mirrors = [], under = [];
    const face = (to, p, color, kind = "paint", more = {}) => {
      const mid = p.reduce((a, b) => add(a, b), [0, 0, 0]).map((v) => v / p.length);
      let n = cross(sub(p[1], p[0]), sub(p[2], p[0]));
      if (Math.hypot(...n) < 1e-6) n = cross(sub(p[2], p[0]), sub(p[3], p[0]));
      n = unit(n);
      const out = more.out ?? sub(mid, more.from ?? [clamp(mid[0], -1.6, 1.6), 0, 0.45]);
      if (dot(n, out) < 0) n = n.map((v) => -v);
      to.push({ p, n, mid, color, kind, ...more });
    };
    const both = (fn) => { fn(1); fn(-1); };
    // body: slices from tail to nose
    const count = (o.slices.length - 1) * 2 + 1, slices = Array.from({ length: count }, (_, i) => curve(o.slices, i / 2));
    const ring = ([f, zb, wb, zm, wm, zs, ws, zc], s) => [[f, s * wb, zb], [f, s * lerp(wb, wm, 0.75), zb + 0.1], [f, s * wm, zm], [f, s * ws, zs], [f, s * ws * 0.56, lerp(zs, zc, 0.82)], [f, 0, zc]];
    both((s) => {
      for (let i = 0; i < count - 1; i++) {
        const a = ring(slices[i], s), b = ring(slices[i + 1], s);
        for (let j = 0; j < 5; j++) face(body, [a[j], b[j], b[j + 1], a[j + 1]], j ? o.color : o.dark, j ? "paint" : "trim");
      }
    });
    const cap = (i, to) => { const l = ring(slices[i], 1), r = ring(slices[i], -1).reverse(); face(body, [...l, ...r.slice(1)], to, "trim", { out: [i ? 1 : -1, 0, 0] }); };
    cap(0, o.dark); cap(count - 1, o.color);
    // stripes over nose, roof and tail
    const top = (i, y) => { const c = slices[i], q = Math.abs(y) / (c[6] * 0.56); return [c[0], y, lerp(c[7], lerp(c[5], c[7], 0.82), clamp(q)) + 0.012]; };
    for (const [y0, y1] of o.stripes) for (let i = 0; i < count - 1; i++) if (slices[i][0] > o.cabin.front[0] - 0.35 || slices[i + 1][0] < o.cabin.back[0] + 0.3)
      face(marks, [top(i, y0), top(i + 1, y0), top(i + 1, y1), top(i, y1)], o.stripe, "paint", { out: [0, 0, 1] });
    // lamps, air intakes and pipes
    both((s) => {
      const m = (list) => list.map(([f, l, u]) => [f, l * s, u]);
      face(marks, m(o.headlamp), [1, 0.96, 0.85], "lamp", { out: [1, 0.4 * s, 0.3], lamp: "head" });
      face(marks, m(o.taillamp), [0.95, 0.06, 0.05], "lamp", { out: [-1, 0, 0.1], lamp: "tail" });
      face(marks, m(o.intake), [0.03, 0.03, 0.04], "trim", { out: [0.2, s, 0] });
      face(marks, m(o.grille), [0.03, 0.03, 0.04], "trim", { out: [1, 0, 0] });
      const [pf, pl, pu, pr] = o.pipe;
      face(marks, Array.from({ length: 10 }, (_, i) => [pf, s * pl + pr * Math.cos((i * PI) / 5), pu + pr * Math.sin((i * PI) / 5)]), [0.5, 0.47, 0.5], "metal", { out: [-1, 0, 0] });
      face(marks, Array.from({ length: 10 }, (_, i) => [pf - 0.01, s * pl + pr * 0.66 * Math.cos((i * PI) / 5), pu + pr * 0.66 * Math.sin((i * PI) / 5)]), [0.03, 0.02, 0.03], "trim", { out: [-1, 0, 0] });
    });
    const tail = slices[0], bumper = tail[1];
    for (const y of o.fins) face(marks, [[tail[0] - 0.03, y - 0.02, bumper], [tail[0] - 0.03, y + 0.02, bumper], [tail[0] - 0.02, y + 0.02, bumper + 0.13], [tail[0] - 0.02, y - 0.02, bumper + 0.13]], [0.13, 0.13, 0.16], "trim", { out: [-1, 0, 0] });
    if (o.bar) face(marks, o.bar, [0.95, 0.06, 0.05], "lamp", { out: [-1, 0, 0.1], lamp: "tail" });
    if (o.scoop) {
      const [f0, f1, w, z0, z1, h] = o.scoop;
      face(marks, [[f0, w, z0], [f0, -w, z0], [f1, -w * 0.9, z1 + h], [f1, w * 0.9, z1 + h]], o.color, "paint", { out: [0, 0, 1] });
      face(marks, [[f1, w * 0.9, z1 + h], [f1, -w * 0.9, z1 + h], [f1 + 0.06, -w, z1], [f1 + 0.06, w, z1]], [0.03, 0.03, 0.04], "trim", { out: [1, 0, 0] });
      both((s) => face(marks, [[f0, s * w, z0], [f1, s * w * 0.9, z1 + h], [f1 + 0.06, s * w, z1]], o.color, "paint", { out: [0, s, 0] }));
    }
    // splitter
    const nose = slices.at(-1);
    face(under, [[nose[0] + 0.1, 0.62, nose[1]], [nose[0] + 0.1, -0.62, nose[1]], [nose[0] - 0.25, -0.95, nose[1]], [nose[0] - 0.25, 0.95, nose[1]]], o.stripe, "trim", { out: [0, 0, 1] });
    // cabin: [forward, half width, height] at windscreen foot, roof front, roof back, rear glass foot
    const { front: A, roofA: B, roofB: C, back: D } = o.cabin, v = (q, s, k = 1, up = 0) => [q[0], q[1] * s * k, q[2] + up];
    const inside = { from: [(B[0] + C[0]) / 2, 0, 0.8] };
    const pane = (p, k = 0.1) => { const m = p.reduce((a, b) => add(a, b), [0, 0, 0]).map((x) => x / p.length); return p.map((q) => add(q, sub(m, q), k)); };
    const crown = 0.045, glass = [0.05, 0.06, 0.09];
    both((s) => {
      face(cabin, [v(B, s), v(C, s), v(C, s, 0.4, crown), v(B, s, 0.4, crown)], o.color, "paint", inside);
      const side = [v(A, s, 1.06), v(B, s), v(C, s), v(D, s, 1.06)];
      face(cabin, side, o.color, "paint", inside);
      const p = pane(side, 0.13), split = 0.52, hi = lerp3(p[1], p[2], split), lo = lerp3(p[0], p[3], split);
      face(cabin, [p[0], p[1], add(hi, [0.03, 0, 0]), add(lo, [0.03, 0, 0])], glass, "glass", inside);
      face(cabin, [add(lo, [-0.03, 0, 0]), add(hi, [-0.03, 0, 0]), p[2], p[3]], glass, "glass", inside);
      const c = [[A[0] - 0.12, s * (A[1] + 0.17), A[2] + 0.06], [A[0] - 0.12, s * (A[1] + 0.36), A[2] + 0.08], [A[0] - 0.12, s * (A[1] + 0.36), A[2] + 0.2], [A[0] - 0.12, s * (A[1] + 0.19), A[2] + 0.2]];
      const e = c.map((q) => [q[0] - 0.13, q[1], q[2]]), m = [];
      for (let i = 0; i < 4; i++) face(m, [c[i], c[(i + 1) % 4], e[(i + 1) % 4], e[i]], o.color, "paint", { from: [A[0] - 0.18, s * (A[1] + 0.27), A[2] + 0.13] });
      face(m, c, o.color, "paint", { out: [1, 0, 0] }); face(m, e, [0.2, 0.2, 0.26], "glass", { out: [-1, 0, 0] });
      mirrors.push({ side: s, faces: m });
    });
    face(cabin, [v(B, 0.4, 1, crown), v(C, 0.4, 1, crown), v(C, -0.4, 1, crown), v(B, -0.4, 1, crown)], o.color, "paint", inside);
    const screen = [v(A, 1), v(B, 1), v(B, 0.4, 1, crown), v(B, -0.4, 1, crown), v(B, -1), v(A, -1)], rear = [v(D, 1), v(C, 1), v(C, 0.4, 1, crown), v(C, -0.4, 1, crown), v(C, -1), v(D, -1)];
    face(cabin, screen, o.color, "paint", inside); face(cabin, pane(screen, 0.07), glass, "glass", inside);
    face(cabin, rear, o.color, "paint", inside); face(cabin, pane(rear, 0.12), glass, "glass", inside);
    for (const [y0, y1] of o.stripes) face(cabin, [[B[0], y0, B[2] + crown + 0.006], [C[0], y0, C[2] + crown + 0.006], [C[0], y1, C[2] + crown + 0.006], [B[0], y1, B[2] + crown + 0.006]], o.stripe, "paint", { out: [0, 0, 1] });
    // rear wing
    const { f, z, half, chord, tilt, foot } = o.wing, q = (a, b, c) => [f + a, b, z + c], near = { from: [f, 0, z] };
    const blade = [[-chord / 2, tilt], [chord / 2, 0], [chord / 2 - 0.02, -0.05], [-chord / 2 + 0.02, tilt - 0.05]];
    const plates = {};
    both((s) => { const t = []; plates[s] = t; face(t, [q(-chord / 2 - 0.05, s * half, tilt + 0.07), q(chord / 2 + 0.03, s * half, 0.06), q(chord / 2 + 0.03, s * half, -0.14), q(-chord / 2 - 0.05, s * half, -0.12)], o.color, "paint", { out: [0, s, 0], both: true }); });
    const struts = [];
    both((s) => face(struts, [q(-0.08, s * half * 0.62, 0), q(0.08, s * half * 0.62, 0), [foot[0] + 0.12, s * half * 0.56, foot[1]], [foot[0] - 0.12, s * half * 0.56, foot[1]]], [0.08, 0.08, 0.1], "trim", { out: [0, s, 0], both: true }));
    for (let i = 0; i < 4; i++) { const a = blade[i], b = blade[(i + 1) % 4]; face(wing, [q(a[0], half, a[1]), q(b[0], half, b[1]), q(b[0], -half, b[1]), q(a[0], -half, a[1])], i ? [0.09, 0.09, 0.11] : o.color, i ? "trim" : "paint", near); }
    return { ...o, under, body, marks, cabin, wing, struts, plates, mirrors };
  }
  function lerp3(a, b, k) { return [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)]; }

  // slices: forward, bottom, half width at the bottom, widest height, widest, shoulder height, shoulder, middle height
  const BLACK = buildCar({
    name: "2x4", fins: [-0.56, -0.4, 0, 0.4, 0.56], gloss: 0.5, color: [0.05, 0.055, 0.082], dark: [0.05, 0.05, 0.06], stripe: [0.8, 0.8, 0.86], rim: hex("#d9a441"), label: "#f4f1ea", drive: "rear",
    slices: [[-2.2, 0.3, 0.74, 0.6, 0.86, 0.83, 0.74, 0.86], [-1.85, 0.2, 0.84, 0.6, 0.99, 0.88, 0.84, 0.92], [-1.32, 0.18, 0.88, 0.57, 1.03, 0.9, 0.88, 0.95], [-0.7, 0.16, 0.86, 0.5, 0.96, 0.82, 0.86, 0.9],
      [0, 0.16, 0.85, 0.47, 0.93, 0.78, 0.85, 0.86], [0.7, 0.16, 0.86, 0.47, 0.96, 0.78, 0.86, 0.83], [1.35, 0.17, 0.88, 0.5, 1.01, 0.77, 0.86, 0.74], [1.9, 0.16, 0.84, 0.42, 0.93, 0.6, 0.76, 0.59], [2.25, 0.18, 0.62, 0.36, 0.7, 0.47, 0.58, 0.47]],
    cabin: { front: [1.0, 0.76, 0.8], roofA: [0.12, 0.53, 1.13], roofB: [-0.55, 0.51, 1.12], back: [-1.5, 0.64, 0.9] },
    stripes: [[-0.24, -0.08], [0.08, 0.24]], wheels: { front: 1.35, back: -1.32, r: 0.335, out: 0.98 },
    headlamp: [[2.12, 0.42, 0.52], [2.0, 0.76, 0.56], [1.72, 0.83, 0.68], [1.9, 0.5, 0.635]], taillamp: [[-2.23, 0.3, 0.72], [-2.22, 0.76, 0.75], [-2.22, 0.74, 0.66], [-2.23, 0.3, 0.65]],
    bar: [[-2.235, 0.3, 0.705], [-2.235, -0.3, 0.705], [-2.235, -0.3, 0.675], [-2.235, 0.3, 0.675]],
    intake: [[-0.35, 0.935, 0.66], [-0.85, 1.0, 0.74], [-0.92, 1.0, 0.42], [-0.6, 0.965, 0.36]], grille: [[2.27, 0.1, 0.36], [2.2, 0.62, 0.38], [2.2, 0.6, 0.22], [2.27, 0.1, 0.22]],
    pipe: [-2.25, 0.2, 0.46, 0.06], wing: { f: -1.98, z: 1.24, half: 0.92, chord: 0.36, tilt: 0.07, foot: [-1.85, 0.88] },
  });
  const RED = buildCar({
    name: "4x4", fins: [-0.2, -0.07, 0.07, 0.2], gloss: 0.85, color: [0.86, 0.055, 0.05], dark: [0.06, 0.05, 0.06], stripe: [0.95, 0.94, 0.92], rim: hex("#f2efe8"), label: "#ffffff", drive: "all",
    slices: [[-2.1, 0.36, 0.76, 0.66, 0.88, 0.92, 0.76, 0.96], [-1.8, 0.27, 0.86, 0.66, 1.0, 0.95, 0.84, 1.0], [-1.28, 0.24, 0.9, 0.63, 1.06, 0.96, 0.88, 1.01], [-0.7, 0.22, 0.87, 0.57, 0.97, 0.91, 0.86, 0.96],
      [0, 0.22, 0.86, 0.55, 0.94, 0.88, 0.85, 0.94], [0.7, 0.22, 0.87, 0.55, 0.97, 0.88, 0.86, 0.93], [1.32, 0.23, 0.9, 0.58, 1.05, 0.87, 0.87, 0.87], [1.82, 0.22, 0.86, 0.5, 0.97, 0.74, 0.8, 0.76], [2.12, 0.24, 0.7, 0.44, 0.78, 0.6, 0.64, 0.62]],
    cabin: { front: [0.95, 0.77, 0.9], roofA: [0.25, 0.58, 1.29], roofB: [-0.85, 0.56, 1.28], back: [-1.6, 0.68, 0.97] },
    stripes: [[-0.2, 0.2]], wheels: { front: 1.32, back: -1.28, r: 0.37, out: 1.01 },
    headlamp: [[2.02, 0.46, 0.66], [1.93, 0.8, 0.67], [1.74, 0.86, 0.79], [1.86, 0.5, 0.76]], taillamp: [[-2.13, 0.5, 0.88], [-2.12, 0.77, 0.88], [-2.12, 0.79, 0.68], [-2.13, 0.54, 0.68]],
    intake: [[1.02, 0.985, 0.76], [0.78, 0.975, 0.76], [0.72, 0.975, 0.52], [0.86, 0.98, 0.52]], grille: [[2.14, 0, 0.52], [2.09, 0.66, 0.52], [2.09, 0.66, 0.3], [2.14, 0, 0.3]],
    scoop: [0.95, 1.5, 0.27, 0.94, 0.88, 0.1],
    pipe: [-2.15, 0.42, 0.42, 0.07], wing: { f: -1.82, z: 1.37, half: 0.86, chord: 0.34, tilt: 0.08, foot: [-1.72, 0.98] },
  });

  // Where a car stands. nose: how far the car points away from its path. roll and pitch lean the body.
  const place = (car, { x, y, h, nose = 0, steer = 0, roll = 0, pitch = 0, spin = 0, brake = 0, flame = 0, lamps = 1, z = 0 }) => {
    const a = h + nose, f = [Math.cos(a), Math.sin(a), 0], l = [-f[1], f[0], 0];
    return { car, x, y, z, h, a, f, l, steer, roll, pitch, spin, brake, flame, lamps, pos: [x, y, z],
      put: ([pf, pl, pu], still) => [x + f[0] * pf + l[0] * pl, y + f[1] * pf + l[1] * pl, z + pu + (still ? 0 : pl * roll + pf * pitch)] };
  };
  const turnN = (c, n) => { const v = [n[0], n[1], n[2]]; return unit([c.f[0] * v[0] + c.l[0] * v[1], c.f[1] * v[0] + c.l[1] * v[1], v[2] - v[0] * c.pitch - v[1] * c.roll]); };
  function drawFaces(c, faces, sorted) {
    const list = [], far = Math.max(0, depth(c.pos));
    for (const q of faces) {
      const mid = c.put(q.mid); let n = turnN(c, q.n);
      let front = dot(n, sub(cam.p, mid));
      if (q.both && front < 0) { n = n.map((v) => -v); front = 1; }
      if (front <= 0) continue;
      const d = shape(q.p.map((p) => c.put(p)));
      if (!d) continue;
      let color;
      if (q.kind === "lamp") color = q.lamp === "tail" ? mix([0.55, 0.03, 0.04], [1, 0.3, 0.22], c.brake) : mix([0.85, 0.82, 0.78], [1, 0.98, 0.9], c.lamps);
      else color = fog(lit(q.color, n, mid, q.kind, q.kind === "paint" && q.color === c.car.color ? c.car.gloss : 1), far);
      const s = css(color);
      list.push([depth(mid), `<path d="${d}" fill="${s}" stroke="${s}" stroke-width="1" stroke-linejoin="round"/>`]);
    }
    if (sorted) list.sort((a, b) => b[0] - a[0]);
    return list.map((q) => q[1]).join("");
  }
  // Smallest outline around a set of screen points.
  function hull(points) {
    const p = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = (list) => { const o = []; for (const q of list) { while (o.length > 1 && (o.at(-1)[0] - o.at(-2)[0]) * (q[1] - o.at(-2)[1]) - (o.at(-1)[1] - o.at(-2)[1]) * (q[0] - o.at(-2)[0]) <= 0) o.pop(); o.push(q); } o.pop(); return o; };
    return [...half(p), ...half(p.reverse())];
  }
  const line = (p) => "M" + p.map((q) => `${n1(q[0])} ${n1(q[1])}`).join("L") + "Z";
  function wheel(c, where, s, onlyFace) {
    const w = c.car.wheels, f0 = w[where], turn = where === "front" ? c.steer : 0, far = Math.max(0, depth(c.pos));
    const cs = Math.cos(turn), sn = Math.sin(turn), mid = s * (w.out - 0.14);
    const p = (a, r, side) => { const lf = r * Math.cos(a), ll = side; return c.put([f0 + lf * cs - ll * sn, mid + lf * sn + ll * cs, w.r + r * Math.sin(a)], true); };
    const circle = (r, side, n = 22) => Array.from({ length: n }, (_, i) => at(p((i / n) * 2 * PI, r, side)));
    const outer = circle(w.r, s * 0.14), inner = circle(w.r, -s * (onlyFace ? 0.02 : 0.15));
    if ([...outer, ...inner].some((q) => !q)) return "";
    let out = "";
    const rubber = css(fog([0.07, 0.065, 0.08], far)), side = css(fog([0.115, 0.105, 0.12], far));
    out += path(line(hull([...outer, ...inner])), rubber);
    if (!onlyFace) return out;
    out += path(line(outer), side) + path(line(circle(w.r * 0.76, s * 0.142)), css(fog([0.05, 0.045, 0.055], far)));
    const n = turnN(c, [-s * sn, s * cs, 0]), rim = css(fog(lit(c.car.rim, n, c.put([f0, s * w.out, w.r]), "metal"), far)), dim = css(fog(c.car.rim.map((v) => v * 0.45), far));
    // spokes, with paler copies behind them that read as speed
    const spokes = (off, r1) => Array.from({ length: 5 }, (_, i) => { const a = -s * c.spin * s + off + (i * 2 * PI) / 5; return [p(a - 0.5, w.r * 0.14, s * 0.145), p(a - 0.13, r1, s * 0.145), p(a + 0.13, r1, s * 0.145), p(a + 0.5, w.r * 0.14, s * 0.145)].map(at); }).filter((q) => q.every(Boolean)).map(line).join("");
    out += path(spokes(0.3, w.r * 0.72), dim, ' opacity=".55"') + path(spokes(0.15, w.r * 0.73), dim, ' opacity=".8"') + path(spokes(0, w.r * 0.74), rim);
    const lip = circle(w.r * 0.76, s * 0.146);
    return out + `<path d="${line(lip)}" fill="none" stroke="${rim}" stroke-width="${n1(clamp(lip[0][3] * 0.028, 0.6, 9))}"/>`;
  }
  // Drive label on the door, laid onto the slope of the side.
  function label(c, s) {
    const u = c.car.name === "4x4" ? 0.76 : 0.66, o = c.put([0.05, s * 0.965, u - 0.13]), a = at(o), b = at(c.put([0.05 - s * 0.1, s * 0.965, u - 0.13])), d = at(c.put([0.05, s * 0.975, u - 0.23]));
    if (!a || !b || !d || dot(turnN(c, [0, s, 0]), sub(cam.p, o)) <= 0.4) return "";
    const m = [(b[0] - a[0]) / 10, (b[1] - a[1]) / 10, (d[0] - a[0]) / 10, (d[1] - a[1]) / 10, a[0], a[1]].map((v) => v.toFixed(4));
    return `<path transform="matrix(${m}) translate(0 12) skewX(-12)" d="${c.car.name === "4x4" ? "M-14 0V-23L-25 -7H-8" : "M-24 -17Q-24 -23 -17 -23Q-10 -23 -10 -17Q-10 -12 -17 -7L-24 -2H-8"}M-3 -13L6 0M6 -13L-3 0M22 0V-23L11 -7H28" fill="none" stroke="${c.car.label}" stroke-width="4.6"/>`;
  }
  function drawCar(c) {
    const k = c.car, e = sub(cam.p, c.pos), f = dot(e, c.f), l = dot(e, c.l), far = Math.max(0, depth(c.pos));
    if (depth(c.put([-2.3, 0, 0.5])) < 0.4 && depth(c.put([2.3, 0, 0.5])) < 0.4) return "";
    const near = Math.abs(l) > 1.02 ? Math.sign(l) : 0;
    let out = "";
    for (const w of ["front", "back"]) for (const s of [1, -1]) out += wheel(c, w, s, false);
    const farWheel = f > 0 ? "back" : "front", slim = near && (Math.abs(l) - k.wheels.out) * (2.6 / (Math.abs(f) + 1.3)) < 0.42;
    if (slim) out += wheel(c, farWheel, near, true);
    out += drawFaces(c, k.under) + drawFaces(c, k.body, true) + drawFaces(c, k.marks);
    const away = f > -1.5, wing = () => drawFaces(c, k.plates[l > 0 ? -1 : 1]) + drawFaces(c, k.struts) + drawFaces(c, k.wing) + drawFaces(c, k.plates[l > 0 ? 1 : -1]);
    for (const m of k.mirrors) if (m.side * l < 0) out += drawFaces(c, m.faces);
    if (away) out += wing();
    out += drawFaces(c, k.cabin);
    for (const m of k.mirrors) if (m.side * l >= 0) out += drawFaces(c, m.faces);
    if (!away) out += wing();
    if (near) {
      out += label(c, near);
      for (const w of f > 0 ? ["back", "front"] : ["front", "back"]) {
        if (slim && w === farWheel) continue;
        const x = k.wheels[w], arch = Array.from({ length: 15 }, (_, i) => { const a = -0.12 * PI + (i / 14) * 1.24 * PI; return c.put([x + (k.wheels.r + 0.035) * Math.cos(a), near * (k.wheels.out + 0.005), k.wheels.r + (k.wheels.r + 0.035) * Math.sin(a)]); });
        out += path(shape(arch), css(fog([0.02, 0.018, 0.025], far))) + wheel(c, w, near, true);
      }
    }
    // light from the lamps
    const glow = (p, r, id, o) => { const q = at(c.put(p)); return q && o > 0.02 ? `<circle cx="${n1(q[0])}" cy="${n1(q[1])}" r="${n1(Math.min(900, r * q[3]))}" fill="url(#${ID}-${id})" opacity="${clamp(o).toFixed(2)}"/>` : ""; };
    const toward = f / Math.hypot(...e);
    for (const s of [1, -1]) {
      if (toward < 0) out += glow([k.taillamp[0][0] - 0.02, s * (k.taillamp[0][1] + k.taillamp[1][1]) / 2, k.taillamp[0][2] - 0.03], 0.3 + 0.34 * c.brake, "red", (0.4 + 0.5 * c.brake) * clamp(-toward * 1.5));
      else out += glow([k.headlamp[1][0], s * 0.66, k.headlamp[1][2] + 0.04], 0.5 + 0.7 * toward, "lamp", 0.95 * c.lamps * clamp(toward * 1.3));
      if (c.flame > 0.02 && toward < 0.35) {
        const [pf, pl, pu] = k.pipe, len = 0.95 * c.flame, w = 0.085, tip = (L, W2) => shape([[pf, s * pl - W2, pu], [pf - L * 0.4, s * pl - W2 * 1.2, pu + 0.01], [pf - L, s * pl, pu + 0.06], [pf - L * 0.4, s * pl + W2 * 1.2, pu + 0.03], [pf, s * pl + W2, pu]].map((q) => c.put(q))) + shape([[pf, s * pl, pu - W2], [pf - L * 0.4, s * pl, pu - W2], [pf - L, s * pl, pu + 0.06], [pf - L * 0.4, s * pl, pu + W2 * 1.4], [pf, s * pl, pu + W2]].map((q) => c.put(q)));
        out += glow([pf - 0.35, s * pl, pu], 0.75, "fire", c.flame * 0.9) + path(tip(len, w), "#ff8a2a") + path(tip(len * 0.62, w * 0.6), "#fff0b8");
      }
    }
    return out;
  }
  function shadow(c) {
    const foot = [[2.1, 0.7], [1.6, 0.98], [-1.7, 1.0], [-2.15, 0.8], [-2.15, -0.8], [-1.7, -1.0], [1.6, -0.98], [2.1, -0.7]].map(([f, l]) => c.put([f, l, 0], true));
    const cast = [-Math.cos(SUN_AZ + 0.35) * 1.9, -Math.sin(SUN_AZ + 0.35) * 1.9];
    const long = hull([...foot, ...foot.map((p) => [p[0] + cast[0], p[1] + cast[1]])]).map((p) => [p[0], p[1], 0.01]);
    return path(shape(long), "#1a1026", ' opacity=".38"') + path(shape(foot.map((p) => [p[0], p[1], 0.01])), "#0d0814", ' opacity=".62"');
  }
  const beam = (c, k = 1) => path(shape([[2.2, 0.8], [12, 3.2], [24, 4.2], [24, -4.2], [12, -3.2], [2.2, -0.8]].map(([f, l]) => c.put([f, l, 0.01], true))), "#ffe9b8", ` opacity="${(0.04 * k).toFixed(3)}"`) + path(shape([[2.2, 0.7], [9, 1.9], [13, 1.7], [13, -1.7], [9, -1.9], [2.2, -0.7]].map(([f, l]) => c.put([f, l, 0.01], true))), "#fff0c8", ` opacity="${(0.06 * k).toFixed(3)}"`);

  // ---- roads: lines of points with their direction and length
  function track(points, soft) {
    let p = [];
    for (let i = 0; i < points.length - 1; i++) { const n = Math.max(2, Math.ceil(Math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1]))); for (let j = 0; j < n; j++) p.push(curve(points, i + j / n)); }
    p.push(points.at(-1));
    for (let k = 0; k < soft; k++) p = p.map((q, i) => (i && i < p.length - 1 ? [(p[i - 1][0] + 2 * q[0] + p[i + 1][0]) / 4, (p[i - 1][1] + 2 * q[1] + p[i + 1][1]) / 4] : q));
    const len = [0]; for (let i = 1; i < p.length; i++) len.push(len[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
    const spot = (s) => { let a = 0, b = len.length - 1; if (s <= 0) b = 1; else if (s >= len[b]) a = b - 1; else while (b - a > 1) { const m = (a + b) >> 1; if (len[m] <= s) a = m; else b = m; } const k = (s - len[a]) / (len[b] - len[a]); return [lerp(p[a][0], p[b][0], k), lerp(p[a][1], p[b][1], k)]; };
    const go = (s, n = 0) => { const a = spot(s - 0.6), b = spot(s + 0.6), h = Math.atan2(b[1] - a[1], b[0] - a[0]), q = spot(s); return { x: q[0] - Math.sin(h) * n, y: q[1] + Math.cos(h) * n, h }; };
    return { go, length: len.at(-1), near: (x, y) => { let best = 0, d = 1e9; for (let i = 0; i < p.length; i++) { const e = (p[i][0] - x) ** 2 + (p[i][1] - y) ** 2; if (e < d) { d = e; best = i; } } return [len[best], Math.sqrt(d)]; } };
  }
  const arc = (cx, cy, r, a, b, n) => Array.from({ length: n + 1 }, (_, i) => { const t = ((a + ((b - a) * i) / n) * PI) / 180; return [cx + r * Math.cos(t), cy + r * Math.sin(t)]; });
  const BEND = 26, WEST = -150;
  const south = track([[0, -3000], [0, -1500], [0, -400], [0, -30]], 0);
  const west = track([[-28, 0], [-60, 0], [-100, 0], [-135, 0], ...arc(WEST, BEND, BEND, -90, -180, 9), [WEST - BEND, 60], [WEST - BEND, 120], [WEST - BEND, 400], [WEST - BEND, 2500]], 8);
  const north = track([[0, 30], [0, 200], [0, 1500]], 0), east = track([[30, 0], [200, 0], [1500, 0]], 0);
  // The line the cars take: up the highway, left round the circle, out to the west, then right.
  const line1 = track([[1.5, -900], [1.5, -400], [1.5, -150], [1.5, -90], [1.8, -68], [3.2, -52], [7, -38], [12.4, -27], ...arc(0, 0, 23.6, -38, 128, 9), [-27, 8.5], [-38, 3.4], [-52, 0.6], [-70, 0], [-100, 0], [-130, 0],
    ...arc(WEST, BEND, BEND, -90, -180, 7), [WEST - BEND, 45], [WEST - BEND, 90], [WEST - BEND, 400], [WEST - BEND, 2500]], 40);
  const onRoad = (x, y, more = 0) => (Math.abs(x) < 8.5 + more && y < -20) || Math.hypot(x, y) < 33 + more || (Math.min(Math.abs(x), Math.abs(y)) < 17 + more && Math.hypot(x, y) < 52) || (Math.abs(y) < 7.5 + more && x > WEST - 5 && x < 1500) || (Math.abs(x) < 7.5 + more && y > 0)
    || (x < WEST + 8 && x > WEST - BEND - 8.5 - more && y < BEND && Math.abs(Math.hypot(x - WEST, y - BEND) - BEND) < 8 + more) || (Math.abs(x - WEST + BEND) < 7.5 + more && y >= BEND);

  function ribbon(road, a, b, gap, n0, n1b, z = 0) {
    let d = "", last;
    for (let s = a; ; s += gap) {
      const e = Math.min(s, b), u = road.go(e, n0), v = road.go(e, n1b), now = [[u.x, u.y, z], [v.x, v.y, z]];
      if (last) d += shape([last[0], now[0], now[1], last[1]]);
      last = now; if (e >= b) break;
    }
    return d;
  }
  const ringPart = (r0, r1, a, b, z = 0, n = Math.max(1, Math.ceil((b - a) / 0.09))) => { let d = ""; for (let i = 0; i < n; i++) { const t0 = lerp(a, b, i / n), t1 = lerp(a, b, (i + 1) / n), c = (r, t) => [r * Math.cos(t), r * Math.sin(t), z]; d += shape([c(r0, t0), c(r1, t0), c(r1, t1), c(r0, t1)]); } return d; };

  // Flat colours that fade into the haze, as gradients that follow the horizon.
  const FLATS = { grass: hex("#5f6b36"), tuft: hex("#48552f"), pale: hex("#8a8745"), road: hex("#3a3742"), patch: hex("#322f3b"), paint: hex("#f6ead6"), kerb: hex("#d8322c"), sand: hex("#a3835a"), island: hex("#6f7d3c") };
  function defs() {
    let out = "";
    const y = cam.horizon, h = cam.p[2];
    for (const [name, c] of Object.entries(FLATS)) {
      const stops = [0, 3, 8, 18, 40, 90, 200, 480, 1100].map((dy) => `<stop offset="${(dy / 1100).toFixed(4)}" stop-color="${css(fog(c, dy ? (h * cam.F) / dy : 5000))}"/>`).join("");
      out += `<linearGradient id="${ID}-${name}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${n1(y)}" y2="${n1(y + 1100)}">${stops}</linearGradient>`;
    }
    const sky = SKY.warm.map((c, i) => mix(SKY.cool[i], c, cam.warm));
    out += `<linearGradient id="${ID}-sky" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${n1(y - 760)}" y2="${n1(y)}">${sky.map((c, i) => `<stop offset="${[0, 0.42, 0.74, 0.9, 1][i]}" stop-color="${css(c)}"/>`).join("")}</linearGradient>`;
    return `<defs>${out}</defs>`;
  }
  const use = (name) => `url(#${ID}-${name})`;

  // ---- sky, sun and far hills
  function sky() {
    let out = `<rect width="${W}" height="${H}" fill="${use("sky")}"/>`;
    const s = dir([SUN[0], SUN[1], 0.085]);
    if (s[2] > 0.05) { const q = flat(s); out += `<circle cx="${n1(q[0])}" cy="${n1(q[1])}" r="${n1(cam.F * 0.75)}" fill="${use("halo")}"/><circle cx="${n1(q[0])}" cy="${n1(q[1])}" r="${n1(cam.F * 0.062)}" fill="#fff3cf"/>`; }
    for (let i = 0; i < 26; i++) { // long thin clouds
      const a = cam.az + (((i * 0.618) % 1) - 0.5) * 2.6, base = Math.round((a - 0) / 0.001) * 0.001, e = 0.1 + rnd(i, 5) * 0.3, w = 0.1 + rnd(i, 6) * 0.22, t = 0.004 + rnd(i, 7) * 0.01, az = ((i * 2.399) % (2 * PI)) + base * 0;
      const c = [[-w, 0], [-w * 0.5, t], [w * 0.1, t * 1.5], [w * 0.6, t * 0.8], [w, 0], [w * 0.4, -t * 0.7], [-w * 0.5, -t * 0.5]].map(([da, de]) => dir([Math.cos(az + da), Math.sin(az + da), e + de]));
      const warm = clamp(0.5 + 0.5 * Math.cos(az - SUN_AZ)) ** 2;
      out += path(shape(c, true), css(mix([0.72, 0.5, 0.66], [1, 0.72, 0.5], warm)), ` opacity="${(0.5 - e * 0.7).toFixed(2)}"`);
    }
    const range = (seed, low, high, stepA, color) => {
      const pts = [], first = Math.floor((cam.az - 1.15) / stepA), last = Math.ceil((cam.az + 1.15) / stepA);
      for (let i = last; i >= first; i--) { const k = ((i % 4000) + 4000) % Math.round((2 * PI) / stepA); const e = low + (high - low) * (0.55 * rnd(k, seed) + 0.45 * rnd(Math.floor(k / 3), seed + 9)); const d = dir([Math.cos(i * stepA), Math.sin(i * stepA), e]); if (d[2] > 0.05) pts.push(d); }
      if (pts.length < 2) return "";
      const base = (d) => { const q = flat(d); return [q[0], cam.horizon + 6]; };
      return path(line([base(pts[0]), ...pts.map(flat), base(pts.at(-1))]), css(color));
    };
    out += range(1, 0.035, 0.12, 0.085, mix(cam.haze, [0.5, 0.3, 0.52], 0.45)) + range(2, 0.02, 0.075, 0.06, mix(cam.haze, [0.33, 0.2, 0.4], 0.66)) + range(3, 0.008, 0.035, 0.035, mix(cam.haze, [0.24, 0.17, 0.3], 0.8));
    return out;
  }
  function ground() {
    const ring = Array.from({ length: 28 }, (_, i) => [cam.p[0] + 6000 * Math.cos((i * PI) / 14), cam.p[1] + 6000 * Math.sin((i * PI) / 14), 0]);
    let out = path(shape(ring), use("grass")), dark = "", pale = "";
    const cell = 9, R = cam.p[2] > 12 ? 11 : 9, cx = Math.floor((cam.p[0] + cam.f[0] * 55) / cell), cy = Math.floor((cam.p[1] + cam.f[1] * 55) / cell);
    for (let i = cx - R; i <= cx + R; i++) for (let j = cy - R; j <= cy + R; j++) {
      const x = (i + rnd(i, j)) * cell, y = (j + rnd(j, i)) * cell, a = 1.2 + 3 * rnd(i + 3, j), b = 0.5 + 1.2 * rnd(i, j + 5);
      if (onRoad(x, y, 2.5)) continue;
      const d = shape([[x - a, y, 0], [x - a * 0.3, y + b, 0], [x + a * 0.8, y + b * 0.6, 0], [x + a, y - b * 0.4, 0], [x, y - b, 0]]);
      if (rnd(i, j + 2) > 0.4) dark += d; else pale += d;
    }
    return out + path(dark, use("tuft"), ' opacity=".7"') + path(pale, use("pale"), ' opacity=".5"');
  }
  function roads() {
    let base = "", edge = "", paint = "", patch = "", red = "", white = "";
    const flare = (sx, sy) => { const f = (a, b) => (sx ? [sx * a, b, 0] : [b, sy * a, 0]); return shape([f(56, 6), f(46, 7.4), f(38, 10.2), f(30.6, 14.4), f(23.7, 20), f(23.7, -20), f(30.6, -14.4), f(38, -10.2), f(46, -7.4), f(56, -6)]); };
    const sand = (sx, sy) => { const f = (a, b) => (sx ? [sx * a, b, 0] : [b, sy * a, 0]); return shape([f(57, 7.3), f(46, 8.8), f(37.4, 11.6), f(30.8, 15.9), f(24, 21.8), f(24, -21.8), f(30.8, -15.9), f(37.4, -11.6), f(46, -8.8), f(57, -7.3)]); };
    edge += ringPart(12, 32.4, 0, 2 * PI) + sand(0, -1) + sand(-1, 0) + sand(1, 0) + sand(0, 1);
    base += ringPart(14, 31, 0, 2 * PI) + flare(0, -1) + flare(-1, 0) + flare(1, 0) + flare(0, 1);
    for (const [road, half, lanes] of [[south, 6.5, [-2.2, 2.2]], [west, 6, [0]], [north, 6, [0]], [east, 6, [0]]]) {
      const [s, gap] = road.near(cam.p[0], cam.p[1]);
      if (gap > 420) continue;
      const curved = road === west, from = Math.max(0, s - 60), to = Math.min(road.length, s + 1500), parts = curved ? [[from, Math.min(to, 260), 2.5], [Math.max(from, 260), to, 400]] : [[Math.max(0, s - 400), to, 4000]];
      for (const [a, b, g] of parts) if (b > a) {
        edge += ribbon(road, a, b, g, -half - 1.3, half + 1.3); base += ribbon(road, a, b, g, -half, half);
        const stop = road === south ? Math.min(b, road.length - 16) : b, start = road === south ? a : Math.max(a, 20);
        if (stop > start) paint += ribbon(road, start, stop, g, half - 0.55, half - 0.37) + ribbon(road, start, stop, g, -half + 0.37, -half + 0.55);
      }
      const first = Math.max(0, Math.floor((s - 40) / 12) * 12), last = Math.min(road.length - 20, s + 230);
      for (let q = first; q < last; q += 12) {
        if (road !== south && q < 22) continue;
        for (const n of lanes) paint += ribbon(road, q, q + 4.5, 4.5, n - 0.09, n + 0.09);
        const w = 1 + rnd(q, 3) * 3, n = (rnd(q, 4) - 0.5) * 7;
        patch += ribbon(road, q + 6 * rnd(q, 8), q + 6 * rnd(q, 8) + 3 + 5 * rnd(q, 9), 8, n - w / 2, n + w / 2);
      }
    }
    // red and white kerbs: round the island and on both sides of the bend
    const rim = ringPart(14.2, 15.1, 0, 2 * PI, 0.5);
    const b0 = Math.floor((WEST * -1 - 28 - 14) / 2.4), kerbs = Math.hypot(cam.p[0] - WEST, cam.p[1]) < 170;
    if (kerbs) for (let i = b0; i < b0 + 30; i++) for (const [n0, n1b] of [[-6.9, -5.9], [5.9, 6.9]]) { const d = ribbon(west, i * 2.4, i * 2.4 + 2.4, 2.4, n0, n1b, 0.03); if (i % 2) red += d; else white += d; }
    for (let i = 0; i < 40; i++) if (i % 2) { const a = (i * PI) / 20; paint += ringPart(22.3, 22.5, a, a + PI / 20, 0, 2); }
    let isle = path(ringPart(0, 14.3, 0, 2 * PI, 0.5), use("island"));
    return path(edge, use("sand")) + path(base, use("road")) + path(patch, use("patch"), ' opacity=".55"') + path(paint, use("paint"), ' opacity=".9"') + path(red, use("kerb")) + path(white, use("paint")) + isle + path(rim, use("paint"));
  }

  // ---- things that stand up. Each returns [distance, drawing].
  const solid = (pts, c, d) => path(shape(pts), css(fog(c, d)));
  function tree(x, y, size, kind) {
    const e = eye([x, y, 0]), d = e[2];
    if (d < 1.2) return null;
    const r = cam.r, sun = dot(r, KEY) > 0 ? 1 : -1, v = (a, z) => [x + r[0] * a * size, y + r[1] * a * size, z * size];
    let out = solid([v(-0.13, 0), v(0.13, 0), v(0.09, 1.6), v(-0.09, 1.6)], [0.25, 0.15, 0.13], d);
    const deep = [0.13, 0.2, 0.15], mid = [0.24, 0.3, 0.16], hot = [0.72, 0.47, 0.2], back = 0.35 + 0.65 * (1 - cam.warm);
    if (kind < 0.55) for (const [w, z0, z1] of [[1.7, 0.9, 3.4], [1.35, 2.3, 4.7], [0.95, 3.7, 6.2]]) {
      out += solid([v(-w, z0), v(0, z0 - 0.25), v(w, z0), v(0, z1)], deep, d) + solid([v(0, z0 - 0.25), v(sun * w, z0), v(0, z1)], mid, d) + solid([v(sun * w * 0.62, z0 + 0.05), v(sun * w, z0), v(0, z1)], mix(mid, hot, 0.3 + 0.4 * back), d);
    } else {
      const blob = (cx, cz, q) => Array.from({ length: 8 }, (_, i) => { const a = (i * PI) / 4 + 0.3; return v(cx + q * Math.cos(a) * (0.9 + 0.2 * rnd(i, x)), cz + q * Math.sin(a) * 0.85 * (0.9 + 0.2 * rnd(i, y))); });
      out += solid(blob(0, 3.3, 1.8), deep, d) + solid(blob(sun * 0.35, 3.7, 1.35), mid, d) + solid(blob(sun * 0.75, 4.1, 0.72), mix(mid, hot, 0.35 + 0.35 * back), d);
    }
    return [d, out];
  }
  function trees() {
    const out = [], cell = 15, R = 14, cx = Math.floor((cam.p[0] + cam.f[0] * 120) / cell), cy = Math.floor((cam.p[1] + cam.f[1] * 120) / cell);
    for (let i = cx - R; i <= cx + R; i++) for (let j = cy - R; j <= cy + R; j++) {
      if (rnd(i * 3.1, j * 1.7) > 0.42) continue;
      const x = (i + 0.2 + 0.6 * rnd(i, j + 11)) * cell, y = (j + 0.2 + 0.6 * rnd(i + 11, j)) * cell;
      if (onRoad(x, y, 7) || Math.hypot(x, y) < 46 || clearing.some(([a, b, q]) => Math.hypot(x - a, y - b) < q)) continue;
      const e = eye([x, y, 2]);
      if (e[2] < 2 || Math.abs(e[0]) > e[2] * 0.85 + 6) continue;
      const t = tree(x, y, 0.9 + 0.7 * rnd(i + 5, j + 5), rnd(i + 7, j)); if (t) out.push(t);
    }
    for (const [x, y, q] of [[-3, 2, 0.95], [3.5, 4.5, 0.8], [1, -4, 0.7], [-6, -3, 0.6], [6.5, -1, 0.62]]) { const t = tree(x, y, q, q > 0.75 ? 0.1 : 0.8); if (t) out.push(t); }
    return out;
  }
  let clearing = [];
  // Steel rail on posts, one short piece at a time so cars can pass in front of and behind it.
  function rail(road, a, b, n, gap = 4) {
    const out = [];
    for (let s = Math.floor(a / gap) * gap; s < b; s += gap) {
      const p = road.go(s, n), q = road.go(s + gap, n), m = [(p.x + q.x) / 2, (p.y + q.y) / 2, 0.6], d = depth(m);
      if (d < 0.6 || d > 260) continue;
      const nrm = [-Math.sin(p.h), Math.cos(p.h), 0], fs = dot(nrm, sub(cam.p, m)) > 0 ? 1 : -1, face = lit([0.62, 0.6, 0.64], nrm.map((v) => v * fs), m, "metal"), band = (z0, z1, k) => solid([[p.x, p.y, z0], [q.x, q.y, z0], [q.x, q.y, z1], [p.x, p.y, z1]], face.map((v) => v * k), d);
      const w = 0.07, post = solid([[p.x - Math.cos(p.h) * w, p.y - Math.sin(p.h) * w, 0], [p.x + Math.cos(p.h) * w, p.y + Math.sin(p.h) * w, 0], [p.x + Math.cos(p.h) * w, p.y + Math.sin(p.h) * w, 0.82], [p.x - Math.cos(p.h) * w, p.y - Math.sin(p.h) * w, 0.82]], [0.3, 0.27, 0.32], d);
      out.push([d, post + band(0.42, 0.56, 0.72) + band(0.56, 0.66, 0.5) + band(0.66, 0.8, 1)]);
    }
    return out;
  }
  function posts(road, a, b, n, gap = 12) {
    const out = [];
    for (let s = Math.floor(a / gap) * gap; s < b; s += gap) {
      const p = road.go(s, n), d = depth([p.x, p.y, 0.5]); if (d < 0.5 || d > 240) continue;
      const r = cam.r, v = (k, z) => [p.x + r[0] * k, p.y + r[1] * k, z];
      out.push([d, solid([v(-0.06, 0), v(0.06, 0), v(0.06, 1), v(-0.06, 1)], [0.93, 0.88, 0.84], d) + solid([v(-0.06, 0.72), v(0.06, 0.72), v(0.06, 0.88), v(-0.06, 0.88)], [0.95, 0.24, 0.12], d)]);
    }
    return out;
  }
  function lampPosts(road, a, b, n, gap = 42) {
    const out = [];
    for (let s = Math.floor(a / gap) * gap; s < b; s += gap) {
      const p = road.go(s, n), i = road.go(s, n - Math.sign(n) * 2.6), d = depth([p.x, p.y, 4]); if (d < 1 || d > 330) continue;
      const r = cam.r, v = (k, z) => [p.x + r[0] * k, p.y + r[1] * k, z], c = [0.3, 0.26, 0.36];
      let g = solid([v(-0.09, 0), v(0.09, 0), v(0.06, 8), v(-0.06, 8)], c, d) + solid([[p.x, p.y, 7.9], [i.x, i.y, 8.35], [i.x, i.y, 8.5], [p.x, p.y, 8.08]], c, d);
      const q = at([i.x, i.y, 8.35]); if (q) g += `<circle cx="${n1(q[0])}" cy="${n1(q[1])}" r="${n1(1.1 * q[3])}" fill="${use("lamp")}" opacity=".8"/>`;
      out.push([d, g]);
    }
    return out;
  }
  // Arrow boards, on the island and on the outside of the bend.
  function board(x, y, face, way, up = 0) {
    const d = depth([x, y, 1]); if (d < 0.8 || d > 260) return null;
    const n = [Math.cos(face), Math.sin(face), 0], l = [-n[1], n[0], 0], front = dot(n, sub(cam.p, [x, y, 1])) > 0, v = (a, z) => [x + l[0] * a, y + l[1] * a, z + up];
    let g = solid([v(-0.7, 0), v(-0.6, 0), v(-0.6, 0.8), v(-0.7, 0.8)], [0.25, 0.23, 0.28], d) + solid([v(0.6, 0), v(0.7, 0), v(0.7, 0.8), v(0.6, 0.8)], [0.25, 0.23, 0.28], d) + solid([v(-1.1, 0.6), v(1.1, 0.6), v(1.1, 1.75), v(-1.1, 1.75)], front ? [0.98, 0.78, 0.16] : [0.36, 0.33, 0.38], d);
    if (front) for (const o of [-0.5, 0.5]) { const w = way; g += solid([v(o + 0.28 * w, 0.7), v(o - 0.02 * w, 0.7), v(o - 0.32 * w, 1.175), v(o - 0.02 * w, 1.65), v(o + 0.28 * w, 1.65), v(o - 0.02 * w, 1.175)], [0.09, 0.08, 0.1], d); }
    return [d, g];
  }

  const islandBoards = () => [-1.95, -1.57, -1.19, -0.75, -0.2, 0.4, 1.0, 1.6, 2.2].map((a) => board(12.6 * Math.cos(a), 12.6 * Math.sin(a), a, -1, 0.5)).concat(islandWall());
  // The raised edge of the island, in red and white blocks.
  function islandWall() {
    const out = [], N = 40;
    for (let i = 0; i < N; i++) {
      const a = (i * 2 * PI) / N, b = ((i + 1) * 2 * PI) / N, m = (a + b) / 2, n = [Math.cos(m), Math.sin(m), 0], mid = [15.1 * n[0], 15.1 * n[1], 0.25], d = depth(mid);
      if (dot(n, sub(cam.p, mid)) <= 0 || d < 0.5) continue;
      const c = (t, z) => [15.1 * Math.cos(t), 15.1 * Math.sin(t), z];
      out.push([d + 1, solid([c(a, 0), c(b, 0), c(b, 0.5), c(a, 0.5)], lit(i % 2 ? [0.8, 0.12, 0.1] : [0.9, 0.86, 0.82], n, mid, "trim").map((v) => v * 1.25), d)]);
    }
    return out;
  }
  // The round blue sign that announces the circle.
  function sign(x, y, r = 1.25, high = 3.3) {
    const d = depth([x, y, high]); if (d < 1 || d > 260) return null;
    const v = (a, z) => [x + a, y, z], disc = (q, n = 30) => Array.from({ length: n }, (_, i) => v(q * Math.cos((i * 2 * PI) / n), high + q * Math.sin((i * 2 * PI) / n)));
    let g = solid([v(-0.08, 0), v(0.08, 0), v(0.08, high), v(-0.08, high)], [0.32, 0.28, 0.36], d) + solid(disc(r), [0.95, 0.93, 0.9], d) + solid(disc(r * 0.92), [0.1, 0.32, 0.72], d);
    for (let k = 0; k < 3; k++) {
      const a0 = (k * 2 * PI) / 3 + 0.3, a1 = a0 + 1.25, p = (q, t) => v(q * r * Math.cos(t), high + q * r * Math.sin(t)), n = 7;
      g += solid([...Array.from({ length: n }, (_, i) => p(0.68, lerp(a0, a1, i / (n - 1)))), p(0.82, a1), p(0.56, a1 + 0.5), p(0.3, a1), ...Array.from({ length: n }, (_, i) => p(0.44, lerp(a1, a0, i / (n - 1))))], [0.97, 0.96, 0.94], d);
    }
    return [d, g];
  }
  const bendBoards = () => [-80, -100, -118, -136, -154, -172].map((d) => { const a = (d * PI) / 180; return board(WEST + (BEND + 9.4) * Math.cos(a), BEND + (BEND + 9.4) * Math.sin(a), a + PI, -1); });

  // ---- smoke, tyre marks, sparks and streaks
  const WHEELS = [["back", 1], ["back", -1], ["front", 1], ["front", -1]];
  function touch(c, [w, s]) { const k = c.car.wheels; return c.put([k[w], s * (k.out - 0.14), 0], true); }
  const wheelsOf = (car) => (car.drive === "all" ? WHEELS : WHEELS.slice(0, 2));
  // state(t) places the car, power(t) says how hard its tyres slide
  function plan(car, state, power, from, to, { life = 1.7, rate = 15, size = 1 } = {}) {
    const puffs = [], marks = wheelsOf(car).map(() => []);
    for (let k = 0, t = from; t <= to; t = from + ++k / 60) { const c = state(t), p = power(t); wheelsOf(car).forEach((w, i) => marks[i].push([t, touch(c, w), p, [-c.l[0], -c.l[1]], c.l])); }
    for (let k = 0, t = from; t <= to; t = from + ++k / rate) {
      const p = power(t); if (p < 0.08) continue;
      const c = state(t), c2 = state(t + 0.02), v = [(c2.x - c.x) / 0.02, (c2.y - c.y) / 0.02];
      wheelsOf(car).forEach((w, i) => { const q = touch(c, w), a = rnd(k, i) * 2 * PI; puffs.push({ t, q, p, vx: v[0] * 0.16 + Math.cos(a) * 1.1, vy: v[1] * 0.16 + Math.sin(a) * 1.1, r: size * (0.75 + 0.6 * rnd(k, i + 4)), life: life * (0.75 + 0.5 * rnd(k, i + 8)), up: 0.35 + 0.5 * rnd(k, i + 12), turn: 360 * rnd(k, i + 16) }); });
    }
    return { puffs, marks };
  }
  function smoke(pl, t) {
    const out = [];
    for (const f of pl.puffs) {
      const age = t - f.t; if (age < 0 || age > f.life) continue;
      const k = age / f.life, slow = (1 - Math.exp(-2.2 * age)) / 2.2, r = f.r * (0.28 + 1.55 * Math.sqrt(age)), p = [f.q[0] + f.vx * slow, f.q[1] + f.vy * slow, r * 0.55 + f.up * age], q = at(p);
      if (!q || q[2] < 0.7) continue;
      const o = f.p * 0.62 * Math.min(1, age * 14) * (1 - k) ** 1.4 * clamp((q[2] - 0.7) / 2.5);
      if (o < 0.015) continue;
      out.push([q[2] - 0.2, `<use href="#${ID}-puff" transform="translate(${n1(q[0])} ${n1(q[1])}) rotate(${n1(f.turn + 40 * age)}) scale(${(Math.min(1100, r * q[3]) / 80).toFixed(3)})" opacity="${o.toFixed(3)}"/>`]);
    }
    return out;
  }
  function tyreMarks(pl, t) {
    let strong = "", weak = "";
    for (const m of pl.marks) for (let i = 1; i < m.length && m[i][0] <= t; i++) {
      const a = m[i - 1], b = m[i]; if (b[2] < 0.12) continue;
      const w = 0.13, d = shape([add(a[1], a[4], w), add(b[1], b[4], w), add(b[1], b[4], -w), add(a[1], a[4], -w)].map((p) => [p[0], p[1], 0.005]));
      if (b[2] > 0.5) strong += d; else weak += d;
    }
    return path(strong, "#120d18", ' opacity=".62"') + path(weak, "#120d18", ' opacity=".34"');
  }
  function sparks(list, t) { // list: [start, end, where(t), direction]
    const out = [];
    for (const [a, b, where, way, seed = 0] of list) for (let i = 0; i < (b - a) * 260; i++) {
      const born = a + i / 260, age = t - born, life = 0.22 + 0.4 * rnd(i, seed + 1); if (age < 0 || age > life) continue;
      const p = where(born), w = way(born), sp = 3 + 9 * rnd(i, seed + 2), v = [w[0] * sp + (rnd(i, seed + 3) - 0.5) * 5, w[1] * sp + (rnd(i, seed + 4) - 0.5) * 5, 1 + 4.5 * rnd(i, seed + 5)];
      const pos = (g) => [p[0] + v[0] * g, p[1] + v[1] * g, Math.max(0.02, p[2] + v[2] * g - 4.9 * g * g)], q = at(pos(age)), r = at(pos(Math.max(0, age - 0.035)));
      if (q && r) out.push([q[2] - 0.6, `<path d="M${n1(r[0])} ${n1(r[1])}L${n1(q[0])} ${n1(q[1])}" stroke="${rnd(i, 9) > 0.5 ? "#fff1b0" : "#ffae3b"}" stroke-width="${n1(clamp(0.045 * q[3], 2.4, 10))}" stroke-linecap="round" opacity="${(1 - age / life).toFixed(2)}"/>`]);
    }
    return out;
  }
  // Specks in the air, stretched by the speed of the camera.
  function streaks(amount) {
    const v = cam.v, sp = Math.hypot(...v); if (sp < 4 || amount <= 0) return "";
    let d = "";
    const cell = 7, R = 3, c = [0, 1].map((i) => Math.floor((cam.p[i] + cam.f[i] * 12) / cell));
    for (let i = c[0] - R; i <= c[0] + R; i++) for (let j = c[1] - R; j <= c[1] + R; j++) for (let k = 0; k < 3; k++) {
      const p = [(i + rnd(i + k * 31, j)) * cell, (j + rnd(j + k * 17, i)) * cell, 0.3 + 5 * rnd(i + j * 3, k)], a = eye(p), b = eye(add(p, v, 0.02));
      if (a[2] < 1.6 || b[2] < 1.6 || a[2] > 26) continue;
      const q = flat(a), r = flat(b); if (Math.hypot(q[0] - W / 2, q[1] - H / 2) < 260) continue;
      d += `M${n1(q[0])} ${n1(q[1])}L${n1(r[0])} ${n1(r[1])}`;
    }
    return d ? `<path d="${d}" stroke="#ffe6c4" stroke-width="2.4" stroke-linecap="round" fill="none" opacity="${(0.42 * amount * clamp(sp / 40)).toFixed(2)}"/>` : "";
  }

  // One soft cloud, painted once. Gradients stacked by the dozen would show a fine mesh.
  function cloud() {
    const N = 160, c = document.createElement("canvas"); c.width = c.height = N;
    const g = c.getContext("2d"), d = g.createImageData(N, N);
    const bump = (x, y, q) => { const i = Math.floor(x / q), j = Math.floor(y / q), u = ease(x / q - i), v = ease(y / q - j); return lerp(lerp(rnd(i + q, j), rnd(i + q + 1, j), u), lerp(rnd(i + q, j + 1), rnd(i + q + 1, j + 1), u), v); };
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const e = Math.hypot(x - N / 2 + 0.5, y - N / 2 + 0.5) / (N / 2), b = 0.6 * bump(x, y, 34) + 0.4 * bump(x, y, 15), a = clamp(1 - e) ** 1.25 * clamp(0.42 + 1.05 * b) * 1.15, k = (y * N + x) * 4, tone = mix([0.91, 0.81, 0.83], [1, 0.95, 0.91], clamp(0.25 + b));
      tone.forEach((v, i) => { d.data[k + i] = 255 * v; }); d.data[k + 3] = clamp(a) * 255 + rnd(x, y) - 0.5;
    }
    g.putImageData(d, 0, 0);
    return c.toDataURL("image/png");
  }

  // ---- one frame
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const radial = (id, stops) => `<radialGradient id="${ID}-${id}">${stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join("")}</radialGradient>`;
  svg.innerHTML = `<defs>${radial("halo", [[0, "#ffe9b0", 0.95], [0.12, "#ffcf85", 0.7], [0.4, "#ff9b5e", 0.3], [1, "#ff7a5c", 0]])}<image id="${ID}-puff" x="-80" y="-80" width="160" height="160" href="${cloud()}"/>${radial("red", [[0, "#ff5a48", 0.95], [0.25, "#ff2a1f", 0.5], [1, "#ff1a14", 0]])}${radial("lamp", [[0, "#fffdf2", 1], [0.16, "#fff2cc", 0.75], [0.45, "#ffe0a0", 0.22], [1, "#ffd890", 0]])}${radial("fire", [[0, "#fff2b0", 0.9], [0.35, "#ff9a35", 0.55], [1, "#ff5a1e", 0]])}<radialGradient id="${ID}-vig" cx=".5" cy=".48" r=".78"><stop offset=".55" stop-color="#160a22" stop-opacity="0"/><stop offset="1" stop-color="#160a22" stop-opacity=".62"/></radialGradient></defs><g id="${ID}-world"></g><rect width="${W}" height="${H}" fill="url(#${ID}-vig)"/>`;
  const world = svg.children[1]; // after the definitions
  function frame({ camera, cars = [], things = [], flat: under = "", rush = 0, front = "", beams = true }) {
    setCam(camera);
    const list = [...trees(), ...things.flatMap((f) => f()).filter(Boolean)];
    for (const c of cars) list.push([depth(c.pos), drawCar(c)]);
    list.sort((a, b) => b[0] - a[0]);
    const s = dir([SUN[0], SUN[1], 0.085]), q = s[2] > 0.1 ? flat(s) : null;
    const flare = q && q[0] > -300 && q[0] < W + 300 ? `<circle cx="${n1(q[0])}" cy="${n1(q[1])}" r="620" fill="${use("halo")}" opacity=".34"/>` : "";
    world.innerHTML = defs() + sky() + ground() + roads() + (typeof under === "function" ? under() : under) + (beams ? cars.map((c) => beam(c, 1 - 0.6 * cam.warm)).join("") : "") + cars.map(shadow).join("") + list.map((x) => x[1]).join("") + flare + streaks(rush) + (typeof front === "function" ? front() : front);
  }
  return { frame, place, plan, smoke, tyreMarks, sparks, rail, posts, lampPosts, islandBoards, bendBoards, sign, setCam, BLACK, RED, line1, south, west, north, east, keys, travel, step, ease, lerp, clamp, wave, rnd, clear: (list) => { clearing = list; }, at, shape, path, PI, W, H, BEND, WEST, n1 };
}
