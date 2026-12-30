"""Speak lines of text: python voice_worker.py ADDON_FOLDER JOB_FILE OUT_FOLDER

The job is JSON: {"voice": ..., "speed": ..., "lines": [...]}, and "cast" if not every line has
the same voice: a [voice, pitch] for each line, where 1.2 sounds smaller and 0.9 bigger. "ways", if there is one, says for each line how it is spoken:
{"speed", "gain", "before", "after"}, the last two in seconds of quiet that are put around it.
Writes 0.wav, 1.wav and so on, without other silence at the ends, and prints for each how many
seconds it lasts, all quiet included, and where the pauses in it are. The quiet around it is told as
a pause from 0, and as one that reaches past the end; shorts.word_times keeps the words out of both.

With "along" in place of "lines", the lines come while it runs, each as {"say", "voice", "way"} in a file of its own:
0.say, 1.say and so on, and "null" after the last one. What is printed about a line is then in 0.json as soon as it can be heard.
"""
import json
import os
import sys
import time
import wave
from pathlib import Path

LANGUAGES = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "i": "it", "p": "pt-br"}


def pauses(sound, rate, np):
    """[(from, to)] in seconds, of every quiet stretch of at least 0.07 seconds."""
    step = rate // 100
    quiet = [bool(np.abs(sound[i:i + step]).max() < 0.02) for i in range(0, len(sound) - step, step)]
    found, start = [], None
    for number, silent in enumerate(quiet + [False]):
        if silent and start is None:
            start = number
        elif not silent and start is not None:
            if number - start >= 7 and start:
                found.append((start / 100, number / 100))
            start = None
    return found


def load(addon):
    addon = str(Path(addon).resolve())
    sys.path.insert(0, addon)
    import espeakng_loader
    from kokoro_onnx import Kokoro
    from phonemizer.backend.espeak.api import EspeakAPI
    # On Windows, espeak-ng cannot read a path with an accent in it, such as the folder of somebody called José.
    # So the work happens inside the folder with its data, and it is told to look right here.
    os.chdir(Path(espeakng_loader.get_data_path()).parent)
    EspeakAPI._data_path_argument = staticmethod(lambda *_: b".")
    return Kokoro(str(Path(addon) / "kokoro-v1.0.int8.onnx"), str(Path(addon) / "voices-v1.0.bin"))


def save(file, sound, rate, np):
    with wave.open(str(file), "wb") as out:
        out.setnchannels(1), out.setsampwidth(2), out.setframerate(rate)
        out.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())


def coming(out):
    """The lines that are written by another program at the same time. After half an hour without one, that program is gone."""
    number = 0
    while True:
        file, late = out / f"{number}.say", time.monotonic() + 1800
        while not file.exists():
            if time.monotonic() > late:
                sys.exit("No more lines came.")
            time.sleep(0.03)
        if (line := json.loads(file.read_text(encoding="utf-8"))) is None:
            return
        yield line["say"], line["voice"], line["way"]
        number += 1


def main(addon, job, out):
    job, out = (Path(p).resolve() for p in (job, out))
    kokoro = load(addon)
    import numpy as np
    job = json.loads(job.read_text(encoding="utf-8"))
    voices = [v for v in kokoro.get_voices() if v[0] in LANGUAGES]

    def known(name):
        voice = next((v for v in voices if name.lower() in (v, v[3:])), None)
        if not voice:
            sys.exit(f"There is no voice called {name}. Choose from: {', '.join(v[3:] for v in voices)}")
        return voice
    along, lines, done = job.get("along"), job.get("lines", []), []
    cast = [(known(name), pitch) for name, pitch in job.get("cast") or [(job["voice"], 1)] * len(lines)]
    for number, (line, (voice, pitch), way) in enumerate(coming(out) if along else zip(lines, cast, job.get("ways") or [{}] * len(lines))):
        voice, way = known(voice) if along else voice, way or {}
        sound, rate = kokoro.create(line, voice=voice, speed=job["speed"] / pitch * way.get("speed", 1), lang=LANGUAGES[voice[0]])
        if pitch != 1:  # Played faster it is higher; it was spoken slower to make up for that.
            sound = np.interp(np.arange(0, len(sound) - 1, pitch), np.arange(len(sound)), sound)
        loud = np.flatnonzero(np.abs(sound) > 0.01)
        if not len(loud):
            sys.exit(f"Nothing could be spoken for: {line}")
        sound = sound[max(0, loud[0] - rate // 50):loud[-1] + rate // 20]
        quiet = pauses(sound, rate, np)
        if way:
            before, after = (round(way.get(side, 0) * rate) for side in ("before", "after"))
            ends = (before + len(sound)) / rate
            quiet = [*([(0, before / rate)] if before else []), *((a + before / rate, b + before / rate) for a, b in quiet), *([(ends, ends + after / rate + 1)] if after else [])]
            sound = np.pad(sound * min(way.get("gain", 1), 0.97 / np.abs(sound).max()), (before, after))
        save(out / f"{number}.wav", sound, rate, np)
        done.append({"lasts": len(sound) / rate, "pauses": quiet})
        if along:  # Under another name first, so that nobody reads half of it.
            (out / f"{number}.part").write_text(json.dumps(done[-1]), encoding="utf-8")
            (out / f"{number}.part").replace(out / f"{number}.json")
    print(json.dumps(done))


if __name__ == "__main__":
    main(*sys.argv[1:])
