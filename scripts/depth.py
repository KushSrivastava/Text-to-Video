"""Turn one still picture into a moving shot by estimating depth (Depth Anything V2 Small, Apache-2.0)."""
import pathlib
import subprocess
import sys

import cv2
import numpy as np
import onnxruntime as ort

src, out, w, h, seconds, fps = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
w, h, frames = int(w), int(h), max(2, round(seconds * fps))
picture = cv2.imdecode(np.fromfile(src, np.uint8), cv2.IMREAD_COLOR)  # fromfile copes with non-English paths
if picture is None:
    sys.exit(f"Could not read the picture {pathlib.Path(src).name}")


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
depth = net.run(None, {net.get_inputs()[0].name: small.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
depth = (depth - depth.min()) / max(1e-6, float(np.ptp(depth)))
# A soft depth edge stretches the picture instead of tearing it.
depth = cv2.GaussianBlur(cv2.dilate(cv2.resize(depth, (w, h)), np.ones((9, 9))), (0, 0), 9).astype(np.float32) - 0.5

gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
cx, cy, reach = w / 2, h / 2, 0.022 * w
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-g", str(int(fps)), "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for i in range(frames):
    p = i / (frames - 1)
    ease = p * p * (3 - 2 * p)
    zoom = (1.07 + 0.05 * ease) * (1 + 0.05 * ease * depth)
    mx = (gx - cx) / zoom + cx + depth * reach * (2 * ease - 1)
    my = (gy - cy) / zoom + cy + depth * reach * 0.25 * np.sin(np.pi * p)
    ff.stdin.write(cv2.remap(frame, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).tobytes())
ff.stdin.close()
sys.exit(ff.wait())