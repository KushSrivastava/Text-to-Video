"""Turn one still picture into a moving shot by estimating depth (Depth Anything V2 Small, Apache-2.0).

The picture is split into the subject and the world behind it. For a ride the road and the hills then really
move past, while the rider stays in place. Everything is worked out on the processor of an ordinary laptop."""
import json
import pathlib
import subprocess
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import onnxruntime as ort

src, out, out_w, out_h, seconds, fps = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
# effects: rain, snow, fog, dust, rocks, slide, shake, ride (travel forward), lead (travel in front, looking back)
# move: push, pull, left, right, rise. enter and leave: distance of the cut as part of the picture, or "hit".
options = json.loads(sys.argv[7]) if len(sys.argv) > 7 else {}
effects, move, look = set(options.get("effects", [])), options.get("move", "push"), options.get("look", False)
enter, leave = options.get("enter", 0), options.get("leave", 0)
# frames: the exact number of pictures, so joined shots stay in step with the sound. marks: start time of an action-camera clock.
# master: the shot goes into the film as it is, so its size is limited here.
out_w, out_h, frames = int(out_w), int(out_h), options.get("frames") or max(2, round(seconds * fps))


def read(path):
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)  # fromfile copes with non-English paths
    if img is None:
        sys.exit(f"Could not read the picture {pathlib.Path(path).name}")
    return img


picture = read(src)
# A small painting gains nothing from full-size work, so it is moved at two thirds of the size and enlarged at the end.
part = 2 / 3 if max(out_w / picture.shape[1], out_h / picture.shape[0]) > 1.4 else 1
w, h = round(out_w * part / 2) * 2, round(out_h * part / 2) * 2
if options.get("match"):  # lean towards the colours of the first shot, so the shots look like one film
    lab, goal = (cv2.cvtColor(i, cv2.COLOR_BGR2LAB).astype(np.float32) for i in (picture, read(options["match"])))
    a, b = lab.reshape(-1, 3), goal.reshape(-1, 3)
    level = (lab - a.mean(0)) * np.clip(b.std(0) / (a.std(0) + 1e-3), 0.8, 1.25) + b.mean(0)
    keep = np.array([0.85, 0.6, 0.6], np.float32)
    picture = cv2.cvtColor(np.clip(lab * keep + level * (1 - keep), 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def fit(img, cover):
    scale = (max if cover else min)(w / img.shape[1], h / img.shape[0])
    size = (max(1, round(img.shape[1] * scale)), max(1, round(img.shape[0] * scale)))
    return cv2.resize(img, size, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)


full = fit(picture, True)
y, x = (full.shape[0] - h) // 2, (full.shape[1] - w) // 2
frame = full[y:y + h, x:x + w]
ratio = (picture.shape[1] / picture.shape[0]) / (w / h)
if not 0.6 < ratio < 1.67:  # cropping would lose too much, so show it whole over a soft backdrop
    whole = fit(picture, False)
    frame = (cv2.GaussianBlur(frame, (0, 0), 40) * 0.6).astype(np.uint8)
    y, x = (h - whole.shape[0]) // 2, (w - whole.shape[1]) // 2
    frame[y:y + whole.shape[0], x:x + whole.shape[1]] = whole

model = pathlib.Path(__file__).resolve().parent.parent / "models" / "depth-small.onnx"
net = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
small = cv2.resize(frame, (518, 518))[:, :, ::-1].astype(np.float32) / 255
small = (small - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
near = net.run(None, {net.get_inputs()[0].name: small.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
near = cv2.resize((near - near.min()) / max(1e-6, float(np.ptp(near))), (w, h)).astype(np.float32)  # 0 far, 1 near

size, rng = min(w, h) / 1080, np.random.default_rng(5)
gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
if look:  # bright lights glow a little, as they do through a lens
    tiny = cv2.resize(cv2.subtract(frame, (175, 175, 175, 0)), (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    frame = cv2.addWeighted(frame, 1, cv2.resize(cv2.GaussianBlur(tiny, (0, 0), 5), (w, h)), 0.8, 0)


def soft(value, low, high):
    t = np.clip((value - low) / (high - low), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def take(img, mx, my):
    return cv2.remap(img, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def find_ground():
    """On flat ground nearness grows evenly down the picture, so the line through it reaches zero at the horizon."""
    rows, edge = np.arange(int(h * 0.82), h), np.r_[0:int(w * 0.22), int(w * 0.78):w]
    slope, start = np.polyfit(rows, np.median(near[rows][:, edge], 1), 1)
    line = -start / slope if slope * h > 0.3 else h * 0.55
    return float(np.clip(line, 0.25 * h, 0.8 * h)), np.clip(slope * np.arange(h) + start, 0, 1).astype(np.float32)[:, None]


def find_subject(ground):
    """The thing that stands up from the ground in the middle of the picture, as a soft mask. None if there is none."""
    up = near - ground
    middle = (np.clip(up[int(h * 0.25):int(h * 0.95), int(w * 0.3):int(w * 0.7)], 0, 1) * 255).astype(np.uint8)
    strong = max(0.1, cv2.threshold(middle, 0, 255, cv2.THRESH_OTSU)[0] / 255)
    _, areas = cv2.connectedComponents((up > strong * 0.6).astype(np.uint8))
    core = np.bincount(areas[int(h * 0.3):, int(w * 0.35):int(w * 0.65)][up[int(h * 0.3):, int(w * 0.35):int(w * 0.65)] > strong], minlength=areas.max() + 1)
    core[0] = 0
    mask = (areas == core.argmax()).astype(np.uint8)
    if not core.any() or not 0.02 < mask.mean() < 0.5:
        return None
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.6 * w / 720)


travel = effects & {"ride", "lead"}
horizon, ground = find_ground()
subject = find_subject(ground) if travel else None
plate, far = frame, near
if subject is not None:  # paint over the subject, so the world can move behind it
    k = 432 / w
    hole = cv2.dilate((cv2.resize(subject, None, fx=k, fy=k) > 0.02).astype(np.uint8), np.ones((9, 9)))
    fill = cv2.inpaint(cv2.resize(frame, (hole.shape[1], hole.shape[0]), interpolation=cv2.INTER_AREA), hole, 4, cv2.INPAINT_TELEA)
    a = cv2.GaussianBlur(cv2.resize(hole.astype(np.float32), (w, h)), (0, 0), 2)
    plate = cv2.blendLinear(cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC), frame, a, 1 - a)
    far = cv2.inpaint((cv2.resize(near, (hole.shape[1], hole.shape[0])) * 255).astype(np.uint8), hole, 4, cv2.INPAINT_TELEA)
    far = cv2.resize(far, (w, h)).astype(np.float32) / 255
# A soft depth edge stretches the picture instead of tearing it.
depth = cv2.GaussianBlur(cv2.dilate(far, np.ones((9, 9))), (0, 0), 9).astype(np.float32) - 0.5

# How far each point of the world travels in one cycle. Two copies half a cycle apart fade into each other for ever.
flow, pace, middle = None, 1.5, w / 2
if travel:
    band = cv2.GaussianBlur(far, (0, 0), 25)[int(horizon) - int(0.04 * h):int(horizon) + 1, int(w * 0.25):int(w * 0.75)].mean(0)
    middle = w * 0.25 + float(band.argmin())
    middle = 0.5 * middle + 0.25 * w  # the vanishing point is seldom far from the centre
    pull = cv2.GaussianBlur(far, (0, 0), 6) + 0.05
    flow = np.stack([(gx - middle) * pull, (gy - horizon) * pull], 2) * 0.62
    top = 0.11 * h
    flow *= (top / (top + np.linalg.norm(flow, axis=2)))[:, :, None] * (-1 if "lead" in effects else 1)
if "slide" in effects:  # the lower slopes give way and run down towards the middle
    loose = soft(gy + 0.05 * h * np.sin(gx / w * 9), 0.5 * h, 0.66 * h) * soft(near, 0.08, 0.25)
    flow, pace = np.stack([-(gx - middle) / w * 0.05 * h * loose, 0.06 * h * loose], 2), 1.3
if flow is not None:
    flow = flow.astype(np.float32)
    offset = cv2.resize(rng.random((7, 5), np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * (0.45 if "slide" in effects else 0.35)
    trail = 0.5 if travel else 0.07  # blur along the way, as a camera sees fast things
    steps = np.linspace(-trail / 2, trail / 2, 7)
    plate = (sum(take(plate, gx + flow[..., 0] * s, gy + flow[..., 1] * s).astype(np.float32) for s in steps) / 7).astype(np.uint8)

road = None
if travel:  # grit on the road, laid flat in true perspective, that runs past without ever repeating a jump
    deep = 0.16 * h / np.maximum(gy - horizon, 1)
    grit = rng.standard_normal((512, 512)).astype(np.float32)
    grit = cv2.GaussianBlur(np.tile(grit, (3, 3)), (0, 0), sigmaX=1.1, sigmaY=5)[512:1024, 512:1024]
    grit = np.clip(128 + 30 * grit / grit.std(), 0, 255).astype(np.uint8)
    flat = soft(gy, horizon + 0.05 * h, horizon + 0.16 * h) * (1 - soft(np.abs(far - ground), 0.1, 0.3))
    road = ((gx - middle) * deep / w * 620, deep * 300, cv2.GaussianBlur(flat, (0, 0), 8))


def streaks(count, length, slant, blur):
    """Rain or snow as a tile that wraps at every edge, so it can fall for ever."""
    tile = np.zeros((h, w), np.float32)
    tile[rng.integers(0, h, count), rng.integers(0, w, count)] = rng.uniform(0.4, 1, count)
    if length > 1:
        kernel = np.zeros((length, length), np.float32)
        cv2.line(kernel, (int(length / 2 + slant * length / 2), 0), (int(length / 2 - slant * length / 2), length - 1), 1.0, 1)
        tile = cv2.filter2D(np.tile(tile, (3, 3)), -1, kernel)[h:2 * h, w:2 * w]
    tile = cv2.GaussianBlur(np.tile(tile, (3, 3)), (0, 0), blur)[h:2 * h, w:2 * w]
    return tile / tile.max()


def cloud(cells):
    """Smoke or mist, twice as wide as the picture so it can drift."""
    total = sum(cv2.resize(rng.random((cells * k, 2 * cells * k), np.float32), (2 * w, h), interpolation=cv2.INTER_CUBIC) / k for k in (1, 2, 4))
    return np.clip((total - total.min()) / np.ptp(total), 0, 1)


falling = []  # tile, speed down in pixels a frame, slant, strength
if "rain" in effects:
    falling = [(streaks(1450, int(38 * size), 0.18, 0.8 * size), 95 * size, 0.18, 70), (streaks(165, int(120 * size), 0.18, 1.5 * size), 210 * size, 0.18, 105)]
if "snow" in effects:
    falling = [(streaks(700, 1, 0, 2.2 * size), 6 * size, 0.3, 190), (streaks(110, 1, 0, 6 * size), 13 * size, 0.3, 200)]
# Ready to add as whole numbers, which is many times faster than decimals.
falling = [(cv2.merge([np.uint8(tile * strength)] * 3), speed, slant) for tile, speed, slant, strength in falling]
mist = cloud(3) if effects & {"fog", "dust"} else None
haze = np.full((h, w, 3), [112, 132, 148] if "dust" in effects else [205, 200, 195], np.uint8) if mist is not None else None
wobble = [(rng.uniform(0.7, 1.3) * f, rng.uniform(0, 6.28)) for f in (1.1, 2.3, 4.7, 1.4, 2.9, 5.3)]
edges = 1 - 0.42 * soft(np.hypot((gx / w - 0.5) * 1.05, (gy / h - 0.5) * 1.05), 0.36, 0.86)
edges = cv2.merge([np.uint8(edges * 255)] * 3) if look else None

# Boulders: when each one starts, its side and height, size, spin, outline and the piece of ground it is cut from.
boulders = [(rng.uniform(-0.3, 0.9), rng.choice([-1, 1]), rng.uniform(0.5, 0.72), rng.uniform(0.25, 1) ** 2, rng.uniform(-7, 7), rng.uniform(0.7, 1.15, 11), rng.random(2)) for _ in range(46)] if "rocks" in effects else []


def tumble(img, p):
    """Rocks bounce down both slopes towards the road and grow as they come closer."""
    t = p * seconds
    for start, side, high, big, spin, outline, (u, v) in sorted(boulders, key=lambda b: b[3]):
        age = (t - start * seconds) / 1.1
        if not 0 < age < 1:
            continue
        x = (0.5 + side * (0.62 - 0.5 * age) * (0.7 + 0.5 * v)) * w
        y = (high + (1.12 - high) * age**1.5 - 0.05 * abs(np.sin(age * 8 + 6 * u)) * (1 - age)) * h
        radius = (10 + 78 * big * (0.25 + 0.75 * age)) * size
        turn = np.linspace(0, 2 * np.pi, len(outline), endpoint=False) + spin * age
        shape = np.stack([x + np.cos(turn) * radius * outline, y + np.sin(turn) * radius * outline * 0.85], 1)
        left, top = np.maximum(shape.min(0) - radius * 0.6, 0).astype(int)
        right, bottom = np.minimum(shape.max(0) + radius * 0.6, [w, h]).astype(int)
        high_px, wide_px = bottom - top, right - left
        if wide_px < 4 or high_px < 4:
            continue
        patch, local = img[top:bottom, left:right], shape - [left, top]
        # The surface comes from the ground in the picture, so colour and light always match.
        gy0, gx0 = int(h * 0.74 + v * max(1, h * 0.25 - high_px)), int(u * max(1, w - wide_px))
        rock = frame[max(0, min(gy0, h - high_px)):][:high_px, gx0:gx0 + wide_px].astype(np.float32)
        shade = np.linspace(1.25, 0.35, high_px, dtype=np.float32)[:, None, None]  # lit from the sky
        rock = np.clip(rock * 0.6 * shade + 14 * shade, 0, 255).astype(np.uint8)
        mask = np.zeros((high_px, wide_px), np.float32)
        cv2.fillPoly(mask, [local.astype(np.int32)], 1.0, cv2.LINE_AA)
        smear = max(3, int(radius * 0.35)) | 1
        rock, mask = cv2.blur(rock, (max(1, smear // 4), smear)), cv2.blur(mask, (max(1, smear // 3), smear))
        img[top:bottom, left:right] = cv2.blendLinear(rock, patch.copy(), mask, 1 - mask)
    return img


def sway(t, k):
    return float(sum(np.sin(2 * np.pi * f * t + a) / (n + 1) for n, (f, a) in enumerate(wobble[k:k + 3])))


def weather(img, i, p):
    if boulders:
        img = tumble(img, p)
    if mist is not None:
        x = int(i * 2.2 * size) % w
        dusty = "dust" in effects
        rise = np.clip(gy / h * 1.3 - 0.75 + 1.1 * p, 0, 1) if dusty else 0.4 + 0.6 * gy / h
        a = (mist[:, x:x + w] * rise * (0.62 if dusty else 0.55)).astype(np.float32)
        img = cv2.blendLinear(img, haze, 1 - a, a)
    for tile, speed, slant in falling:
        drop = int(i * speed)
        img = cv2.add(img, np.roll(tile, (drop, -int(drop * slant)), (0, 1)))
    return img


def world(mx, my, t):
    """The world behind the subject at one moment."""
    if flow is None:
        return take(plate, mx, my)
    a = np.mod(t * pace + offset, 1).astype(np.float32)
    b = np.mod(a + 0.5, 1)
    first = take(plate, mx - flow[..., 0] * (a - 0.5), my - flow[..., 1] * (a - 0.5))
    second = take(plate, mx - flow[..., 0] * (b - 0.5), my - flow[..., 1] * (b - 0.5))
    weight = 1 - np.abs(2 * a - 1)
    img = cv2.blendLinear(first, second, weight, 1 - weight)
    if road:
        along = road[1] + t * 340 * (-1 if "lead" in effects else 1)
        marks = cv2.remap(grit, np.mod(road[0], 511).astype(np.float32), np.mod(along, 511).astype(np.float32), cv2.INTER_LINEAR)
        light = np.uint8(np.clip(128 + (marks.astype(np.float32) - 128) * road[2], 0, 255))
        img = cv2.multiply(img, cv2.merge([light] * 3), scale=1 / 128)
    return img


# Where the camera looks at the start and at the end: sideways, up, zoom.
paths = {"push": (-1, 0, 1.07, 1.0, 0, 1.14), "pull": (0.6, 0, 1.16, -0.6, 0, 1.07), "left": (1.7, 0, 1.11, -1.7, 0, 1.11),
         "right": (-1.7, 0, 1.11, 1.7, 0, 1.11), "rise": (0, 1.9, 1.12, 0, -1.9, 1.09)}
x0, y0, z0, x1, y1, z1 = paths[move]
cx, cy, reach = w / 2, h / 2, 0.022 * w
if subject is not None:
    columns, rows = np.flatnonzero(subject.max(0) > 0.5), np.flatnonzero(subject.max(1) > 0.5)
    foot_x, foot_y = float(columns.mean()), float(rows.max())


def camera_marks(start):
    """Recording marks of an action camera: corners and a battery, a blinking light, REC and a running clock."""
    u, tall, white = min(out_w, out_h) / 1080, out_h > out_w, (255, 255, 255, 215)
    marks, light = np.zeros((out_h, out_w, 4), np.uint8), np.zeros((out_h, out_w, 4), np.uint8)
    px = lambda v: max(1, round(v * u))
    top, low, line = out_h * (0.09 if tall else 0.07), out_h * (0.86 if tall else 0.93), out_h * (0.106 if tall else 0.105)
    for x, dx in ((out_w * 0.06, 1), (out_w * 0.94, -1)):
        for y, dy in ((top, 1), (low, -1)):
            x, y = int(x), int(y)
            cv2.rectangle(marks, (x, y), (x + dx * px(64), y + dy * px(5)), white, -1)
            cv2.rectangle(marks, (x, y), (x + dx * px(5), y + dy * px(64)), white, -1)
    right, y = int(out_w * 0.9), int(line + 3 * u)
    cv2.rectangle(marks, (right - px(62), y), (right, y + px(30)), (255, 255, 255, 255), px(4))
    cv2.rectangle(marks, (right - px(54), y + px(8)), (right - px(24), y + px(22)), (255, 255, 255, 255), -1)
    cv2.circle(light, (int(out_w * 0.1) + px(12), y + px(15)), px(12), (45, 45, 255, 255), -1, cv2.LINE_AA)
    files = [f"{out}.marks.png", f"{out}.light.png"]
    for file, img in zip(files, (marks, light)):
        cv2.imencode(".png", img)[1].tofile(file)
    font = r"fontfile='C\:/Windows/Fonts/segoeuib.ttf'" if sys.platform == "win32" else "font=Sans"
    word = f"drawtext={font}:fontsize={px(36)}:fontcolor=white:shadowcolor=black@0.5:shadowx=2:shadowy=2:y={y + px(2)}"
    now = f"(t+{start:.4f}+0.001)"
    part = lambda value: rf"%{{eif\:trunc({value})\:d\:2}}"
    clock = r"\:".join([part(f"{now}/60"), part(f"mod({now},60)"), part(f"mod({now},1)*{int(fps)}")])
    return files, f"[0:v]{filters}[v];[v][1:v]overlay[m];[m][2:v]overlay=enable='lt(mod(t,1),0.5)'[r];[r]{word}:x={int(out_w * 0.1) + px(38)}:text=REC,{word}:x={right - px(98)}-text_w:text='{clock}'[o]"


# The colours are written, and labelled, the way every player expects them in a large picture.
filters = f"scale={out_w}:{out_h}:flags=lanczos:out_color_matrix=bt709:out_range=tv" + (",noise=alls=3:allf=t" if look else "")
extra, drawing = camera_marks(options["marks"]) if options.get("marks") is not None else ([], f"[0:v]{filters}[o]")
size_limit = ["-crf", "18", "-maxrate", "14M", "-bufsize", "14M"] if options.get("master") else ["-crf", "17"]
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", *[a for f in extra for a in ("-i", f)],
                       "-filter_complex", drawing, "-map", "[o]", "-c:v", "libx264", "-preset", "veryfast", "-threads", "4", *size_limit, "-g", str(int(fps)), "-pix_fmt", "yuv420p",
                       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
# Single numbers are plain Python floats here. One NumPy number would turn every array into 64 bits and halve the speed.
def picture_at(i):
    p, t = i / (frames - 1), i / fps
    ease = p * p * (3 - 2 * p)
    zoom = (z0 + (z1 - z0) * ease) * (1 + 0.05 * ease * depth)
    side, up, punch, slip = x0 + (x1 - x0) * ease, y0 + (y1 - y0) * ease, 0.0, 0.0
    if enter == "hit":  # the event lands like a blow
        punch = float(np.exp(-6 * t))
        zoom = zoom * (1 + 0.12 * punch)
    # A cut in the middle of a movement joins two shots: one leaves fast, the next arrives fast and settles.
    elif enter:
        slip += enter * max(0, 1 - t / 0.42) ** 4
    if leave:
        slip -= leave * max(0, 1 - (seconds - t - 1 / fps) / 0.3) ** 4
    # Near things bend only a little, or they would stretch. The whole picture slides for the rest of the way.
    bend_x, bend_y = min(0.7, max(-0.7, side)), min(0.7, max(-0.7, up))
    mx = (gx - cx) / zoom + cx + reach * (depth * bend_x + 1.3 * (side - bend_x)) - slip * w
    my = (gy - cy) / zoom + cy + reach * (depth * (float(0.25 * np.sin(np.pi * p)) + bend_y) + 1.3 * (up - bend_y))
    jolt_x = jolt_y = 0.0
    if effects & {"shake", "ride", "lead", "dust", "rocks"}:  # a hand-held or helmet camera
        shake = (0.011 if "dust" in effects else 0.0045) * min(w, h) * (1 + 2.5 * punch)
        jolt_x, jolt_y = shake * sway(t, 0), shake * sway(t, 3)
    shot = world(mx + jolt_x, my + jolt_y, t)
    if subject is not None:  # the rider leans and trembles a little, apart from the road
        lean, buzz = float(0.011 * np.sin(2 * np.pi * 0.42 * t + 1)), float(1.3 * size * np.sin(2 * np.pi * 8.3 * t) * (0.6 + 0.4 * np.sin(5 * t)))
        zoomed = float(z0 + (z1 - z0) * ease) * (1 + 0.12 * punch)
        ux = (gx - cx) / zoomed + cx + jolt_x * 0.5 - slip * w
        uy = (gy - cy) / zoomed + cy + jolt_y * 0.5 + buzz
        rx, ry = ux - foot_x, uy - foot_y
        ux, uy = foot_x + rx + lean * ry, foot_y + ry - lean * rx
        a = take(subject, ux, uy)
        shot = cv2.blendLinear(take(frame, ux, uy), shot, a, 1 - a)
    shot = weather(shot, i, p)
    speed = abs(slip) * w * 0.55
    if speed > 3:
        shot = cv2.blur(shot, (int(speed) | 1, 1))
    if edges is not None:
        shot = cv2.multiply(shot, edges, scale=1 / 255)
    return shot.tobytes()


# Four pictures are worked out side by side and written in order. A short queue keeps the memory small.
with ThreadPoolExecutor(4) as pool:
    queue = deque()
    for i in range(frames):
        queue.append(pool.submit(picture_at, i))
        if len(queue) > 5:
            ff.stdin.write(queue.popleft().result())
    while queue:
        ff.stdin.write(queue.popleft().result())
ff.stdin.close()
code = ff.wait()
for file in extra:
    pathlib.Path(file).unlink(missing_ok=True)
sys.exit(code)
