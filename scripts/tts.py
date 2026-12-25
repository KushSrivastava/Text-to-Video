"""Narrate a list of jobs with Kokoro (Apache-2.0), on the CPU."""
import json
import pathlib
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

models = pathlib.Path(__file__).resolve().parent.parent / "models"
kokoro = Kokoro(str(models / "kokoro-v1.0.int8.onnx"), str(models / "voices-v1.0.bin"))

for job in json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")):
    samples, rate = kokoro.create(job["text"], voice=job["voice"], lang=job["lang"], speed=1.0)
    sf.write(job["out"], samples, rate)
    print(job["id"], round(len(samples) / rate, 2))
