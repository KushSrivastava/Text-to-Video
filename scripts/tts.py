"""Narrate a list of jobs on the CPU: Kokoro (Apache-2.0), or Supertonic 3 (OpenRAIL-M).

Each job names its engine. A model is loaded only when a job needs it, and once for the whole list."""
import json
import pathlib
import re
import sys
import unicodedata

import numpy as np
import soundfile as sf

models = pathlib.Path(__file__).resolve().parent.parent / "models"


class Speaker:
    """Kokoro."""

    def __init__(self):
        from kokoro_onnx import Kokoro
        self.model = Kokoro(str(models / "kokoro-v1.0.int8.onnx"), str(models / "voices-v1.0.bin"))

    def say(self, job):
        return self.model.create(job["text"], voice=job["voice"], lang=job["lang"], speed=1.0)


class Supertonic:
    RATE, STEPS, home = 44100, 12, models / "supertonic3"

    def __init__(self):
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        load = lambda name: ort.InferenceSession(str(self.home / "onnx" / f"{name}.onnx"), options, providers=["CPUExecutionProvider"])
        self.length, self.reader, self.painter, self.speaker = map(load, ["duration_predictor", "text_encoder", "vector_estimator", "vocoder"])
        self.codes = json.loads((self.home / "onnx" / "unicode_indexer.json").read_text("utf8"))
        self.styles = {}

    def style(self, name):
        if name not in self.styles:
            d = json.loads((self.home / "voice_styles" / f"{name}.json").read_text("utf8"))
            self.styles[name] = [np.array(d[k]["data"], np.float32).reshape(d[k]["dims"]) for k in ("style_ttl", "style_dp")]
        return self.styles[name]

    def sentence(self, text, voice, lang):
        style, pace = self.style(voice)
        text = unicodedata.normalize("NFKD", text).strip()
        text += "" if text[-1] in ".!?…।,;:" else "."
        # Signs the voice has never learned, such as an emoji, are left out. The language marks stay as they are.
        known = "".join(c for c in text if ord(c) < len(self.codes) and self.codes[ord(c)] >= 0)
        ids = np.array([[self.codes[ord(c)] for c in f"<{lang}>{known}</{lang}>"]], np.int64)
        mask = np.ones((1, 1, ids.shape[1]), np.float32)
        seconds = float(self.length.run(None, {"text_ids": ids, "style_dp": pace, "text_mask": mask})[0].reshape(-1)[0])
        meaning = self.reader.run(None, {"text_ids": ids, "style_ttl": style, "text_mask": mask})[0]
        n = int(np.ceil(seconds * self.RATE / 3072))
        x = np.random.default_rng(1).standard_normal((1, 144, n)).astype(np.float32)
        for i in range(self.STEPS):
            x = self.painter.run(None, {"noisy_latent": x, "text_emb": meaning, "style_ttl": style, "latent_mask": np.ones((1, 1, n), np.float32), "text_mask": mask,
                                        "current_step": np.array([i], np.float32), "total_step": np.array([self.STEPS], np.float32)})[0]
        return self.speaker.run(None, {"latent": x})[0].reshape(-1)[: int(seconds * self.RATE)]

    def say(self, job):
        gap, parts = np.zeros(int(0.22 * self.RATE), np.float32), []
        for text in filter(str.strip, re.split(r"(?<=[.!?।])\s+", job["text"].strip())):
            parts += [self.sentence(text, job["voice"], job["lang"]), gap]
        x = np.concatenate(parts[:-1])
        return 0.89 * x / max(1e-6, np.abs(x).max()), self.RATE


engines, ready = {"kokoro": Speaker, "supertonic": Supertonic}, {}
for job in json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")):
    name = job.get("engine", "kokoro")
    if name not in ready:
        ready.clear()  # one voice model in memory at a time
        ready[name] = engines[name]()
    samples, rate = ready[name].say(job)
    sf.write(job["out"], samples, rate)
    print(job["id"], name, round(len(samples) / rate, 2))
