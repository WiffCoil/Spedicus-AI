"""Make the sound of a video: python sound_worker.py ADDON_FOLDER JOB_FILE OUT_FOLDER

Everything is worked out here from sine waves and noise, so there are no recordings and
nothing to license. The job is JSON: {"length", "seed", "mood" (or "" for no music), "own"
(a stereo WAV of the user's own music, or ""), "voice": [[file, from]], "cues": [[kind, from,
lasts, number]], "places": [[place, from, to]], "score": [[mood, from, to]] and "lead": true for a film without words}, with times in seconds. A story that
is told has "story": {"scenes": [[mood, from, to]], "big": [seconds], "last": seconds} instead of a score; see sound.story(). Writes mix.wav, and
prints how loud each part is while someone speaks, in decibels.
"""
import json
import sys
import wave
import zlib
from pathlib import Path

RATE = 48000
# beats a minute, notes of the scale, chords (steps of the scale, two beats of four each), what plays
MOODS = {
    "calm": (70, (0, 2, 4, 5, 7, 9, 11), ((0, 5, 3, 4), (0, 2, 3, 0), (3, 0, 4, 5)), "pad bells"),
    "curious": (96, (0, 2, 3, 5, 7, 9, 10), ((0, 3, 0, 4), (0, 2, 3, 6), (0, 6, 3, 0)), "pad pluck bass shaker kick"),
    "upbeat": (116, (0, 2, 4, 5, 7, 9, 11), ((0, 4, 5, 3), (0, 3, 5, 4), (3, 4, 0, 5)), "pad pluck bass kick clap shaker"),
    "sad": (66, (0, 2, 3, 5, 7, 8, 10), ((0, 5, 3, 4), (0, 3, 5, 4)), "pad"),
    "tense": (84, (0, 2, 3, 5, 7, 8, 10), ((0, 0, 5, 4), (0, 5, 0, 6), (0, 3, 5, 4)), "pad bass pulse"),
}
# How far below the voice each part is while someone speaks, in decibels.
BELOW = {"music": 19, "effects": 17, "places": 33}
# What plays the melody of a story in each mood, how loud, and how much higher than the chords. No whistling here: it would talk over the voices.
LEADS = {"calm": ("bell", 0.26, 12), "curious": ("pluck", 0.32, 12), "upbeat": ("pluck", 0.36, 12), "sad": ("bell", 0.30, 12), "tense": ("bell", 0.24, 0)}
# Places that only a told story has; see Studio.scenery.
OUTSIDE = ("sea", "ship", "street", "wind", "train", "market", "cave", "forest night")
HUSH = 0.7  # Seconds without music before the big moment.


def easy(size):
    """A slightly larger size that is quick to work with: few digits, then only halves."""
    step = 1 << max(0, size.bit_length() - 5)
    return -(-size // step) * step


class Studio:
    def __init__(self, np, job):
        self.np, self.job, self.dice = np, job, np.random.default_rng(zlib.crc32(job["seed"].encode()))
        self.size = round(job["length"] * RATE)

    # Tools

    def time(self, seconds):
        return self.np.arange(max(1, round(seconds * RATE))) / RATE

    def track(self):
        return self.np.zeros((self.size, 2))

    def put(self, track, at, sound, gain=1.0, side=0.0):
        """Add a sound at a time. `side` goes from -1, left, to 1, right."""
        start = round(at * RATE)
        if start < 0:
            sound, start = sound[-start:], 0
        sound = sound[:max(0, self.size - start)]
        if not len(sound):
            return
        if sound.ndim == 1:
            turn = (side + 1) * self.np.pi / 4
            sound = sound[:, None] * self.np.array([self.np.cos(turn), self.np.sin(turn)]) * 2 ** 0.5
        track[start:start + len(sound)] += sound * gain

    def shape(self, n, rise, fall):
        """Louder within `rise` seconds, then dying away; it ends without a click."""
        np = self.np
        t = np.arange(n) / RATE
        return np.minimum(1, t / rise) * np.exp(-np.maximum(0, t - rise) / fall) * np.minimum(1, (n - np.arange(n)) / (0.008 * RATE))

    def only(self, sound, low, high):
        """Keep the pitches between low and high, with soft edges."""
        np = self.np
        many = easy(len(sound) + RATE // 10)
        spectrum, hertz = np.fft.rfft(sound, many, axis=0), np.fft.rfftfreq(many, 1 / RATE)
        keep = 1 / (1 + (low / np.maximum(hertz, 1)) ** 4) / (1 + (hertz / high) ** 4)
        return np.fft.irfft(spectrum * (keep if sound.ndim == 1 else keep[:, None]), many, axis=0)[:len(sound)]

    def smooth(self, line):
        """The same line with its steps rounded off over a quarter of a second. Done with a Fourier
        transform, since np.convolve takes many minutes for a video of a minute."""
        np = self.np
        soft = np.hanning(round(0.25 * RATE))
        many = easy(len(line) + len(soft))
        full = np.fft.irfft(np.fft.rfft(line, many) * np.fft.rfft(soft / soft.sum(), many), many)
        return full[(len(soft) - 1) // 2:][:len(line)]

    def hiss(self, seconds, low, high):
        sound = self.only(self.dice.standard_normal(len(self.time(seconds))), low, high)
        return sound / (self.np.abs(sound).max() or 1)

    def slide(self, seconds, start, end, bend=1.0):
        """A tone that goes from one pitch to another."""
        np = self.np
        t = self.time(seconds)
        return np.sin(2 * np.pi * np.cumsum(start * (end / start) ** ((t / seconds) ** bend)) / RATE)

    def room(self, track, seconds, wet):
        """The echo of a room."""
        np = self.np
        t = self.time(seconds)
        tail = self.dice.standard_normal((len(t), 2)) * np.exp(-6 * t / seconds)[:, None]
        tail = self.only(tail, 200, 5000)
        tail /= np.sqrt((tail ** 2).sum(axis=0))
        many = easy(len(track) + len(tail))
        echo = np.fft.irfft(np.fft.rfft(track, many, axis=0) * np.fft.rfft(tail, many, axis=0), many, axis=0)
        return track + wet * echo[:len(track)]

    # Instruments

    def note(self, kind, pitch, seconds):
        np = self.np
        hertz, t = 440 * 2 ** ((pitch - 69) / 12), self.time(seconds)
        turn = 2 * np.pi * hertz * t
        if kind == "pad":
            both = [sum(np.sin(turn * k * (1 + side * 0.0012) + k * side) / k ** 1.9 for k in range(1, 7)) for side in (-1, 1)]
            swell = np.minimum(1, t / 0.35) * np.minimum(1, (seconds - t) / 0.45)
            return np.stack(both, axis=1) * swell[:, None]
        if kind == "pluck":  # Like a marimba.
            return (np.sin(turn) + 0.3 * np.sin(4 * turn) * np.exp(-t / 0.05)) * self.shape(len(t), 0.003, 0.22)
        if kind == "whistle":  # Somebody who whistles while they walk.
            shake = 0.35 * np.sin(2 * np.pi * 5.3 * t) * np.minimum(1, t / 0.25)
            return (np.sin(turn + shake) + 0.12 * np.sin(2 * turn)) * np.minimum(1, t / 0.03) * np.minimum(1, (seconds - t) / 0.06)
        if kind == "bell":  # Like a soft electric piano.
            return np.sin(turn + 1.1 * np.exp(-t / 0.35) * np.sin(2 * turn)) * self.shape(len(t), 0.006, 0.8)
        return np.tanh(1.4 * (np.sin(turn) + 0.35 * np.sin(2 * turn) + 0.15 * np.sin(3 * turn))) * self.shape(len(t), 0.01, 0.5)

    def drum(self, kind):
        if kind == "kick":
            return self.slide(0.24, 130, 46, 0.4) * self.shape(len(self.time(0.24)), 0.002, 0.08)
        low, high, seconds, fall = {"clap": (900, 3800, 0.2, 0.05), "shaker": (6000, 12000, 0.07, 0.018), "tick": (2500, 6000, 0.03, 0.006)}[kind]
        return self.hiss(seconds, low, high) * self.shape(len(self.time(seconds)), 0.002, fall)

    def tune(self):
        """The melody of a film without words: two bars that ask and two that answer. (half beat, step of the scale, half beats) for each of its notes."""
        dice, step, notes = self.dice, int(self.dice.choice([0, 2, 4])), []
        rhythm = [(0, 2), (2, 1), (3, 1), (4, 3)] if dice.random() < 0.5 else [(0, 3), (3, 1), (4, 2), (6, 1)]
        for bar in range(4):
            for number, (at, lasts) in enumerate(rhythm):
                if bar in (1, 3) and number == len(rhythm) - 1:  # A question ends in the air, an answer at home.
                    step, lasts = (4 if bar == 1 else 0), 4
                notes.append((bar * 8 + at, step, lasts))
                step += int(dice.choice([-2, -1, 1, 1, 2]))
                step = step - 3 if step > 7 else step + 3 if step < -1 else step
        return notes

    def score(self):
        """Music that tells the story by itself: one melody from beginning to end, slow and in minor where it is sad, with drums where it goes well."""
        np, whole = self.np, self.track()
        tune, root, size = self.tune(), 57 + int(self.dice.integers(0, 5)), self.size
        for mood, start, end in self.job["score"]:
            self.size = round((end - start + 0.5) * RATE)
            part = self.music(mood, end - start, root, tune)
            self.size = size
            t = np.arange(len(part)) / RATE
            self.put(whole, start, part * (np.minimum(1, t / 0.08) * np.minimum(1, np.maximum(0, (end - start + 0.5 - t) / 0.5)))[:, None])
        return whole

    def story(self):
        """Music under a story that is told: one key and one melody from beginning to end, and every scene plays them in its own mood. A scene is given as many
        whole beats as fit in it, a little faster or slower, so that every change is on a beat and exactly at the cut."""
        np, told, title = self.np, self.job["story"], self.job["seed"]
        luck = lambda what: np.random.default_rng(zlib.crc32(f"{what} {title}".encode()))
        self.dice, whole, size = luck("melody"), self.track(), self.size
        tune, root, pace, end = self.tune(), 57 + int(self.dice.integers(0, 5)), self.dice.uniform(0.96, 1.04), told["scenes"][-1][2]
        home = max(told["last"], end - 3.5) if end - told["scenes"][-1][1] > 2 else end  # The last chord comes with the last picture, and dies away on it.
        for mood, start, stop in told["scenes"]:
            stop, beat = min(stop, home), 60 / (MOODS[mood][0] * pace)
            if stop - start < 0.2:
                continue
            many = max(1, round((stop - start) / beat))
            if (bars := round(many / 4) * 4) and abs(bars * beat / (stop - start) - 1) < 0.07:  # Whole bars, if they nearly fit anyway.
                many = bars
            beat, self.dice = (stop - start) / many, luck(mood)  # A mood that comes back brings its own figure along.
            self.size = round((stop - start + 0.5) * RATE)
            until = many - 2 if stop == home < end and many > 2 else many + 1  # The beats before the last chord belong to the one that leads home.
            part, t = self.music(mood, stop - start, root, tune, beat, LEADS[mood], until), np.arange(self.size) / RATE
            self.size = size
            self.put(whole, start, part * (np.minimum(1, t / 0.03) * np.clip((stop - start + 0.5 - t) / 0.5, 0, 1))[:, None])
        if home < end:
            self.put(whole, 0, self.close(mood, root, beat, home, end, home - told["scenes"][-1][1] > 2 * beat))
        for at in told["big"]:  # Silence says that something is about to happen.
            whole *= np.interp(np.arange(size) / RATE, [at - HUSH - 0.1, at - HUSH, at - 0.03, at], [1, 0, 0, 1])[:, None]
        return whole

    def close(self, mood, root, beat, home, end, leads=True):
        """The end of a story: two beats that want to go home, if the scene has room for them, and then the chord at home, which rings until it is quiet."""
        np, scale, out = self.np, MOODS[mood][1], self.track()
        kind, loud, up = LEADS[mood]
        for step, high, at, lasts in ((4, 1, home - 2 * beat, 2 * beat), (0, 0, home, end - home))[0 if leads else 1:]:
            for tone in sorted(root + (scale[(step + k) % 7] - 7) % 12 - 5 for k in (0, 2, 4)):
                self.put(out, at, self.note("pad", tone, lasts + 0.2 if high else lasts), 0.10)
            self.put(out, at, self.note("bass", root - 12 + scale[step] - (12 if scale[step] > 6 else 0), lasts), 0.20)
            self.put(out, at, self.note(kind, root + up + scale[high], max(1.8, lasts)), loud)
        for number, step in enumerate((0, 2, 4)):  # The last chord is spread out, from low to high.
            self.put(out, home + 0.09 * (number + 1), self.note("bell", root + 12 + scale[step], max(1.8, end - home)), 0.13, 0.4 * (number - 1))
        out = self.room(out, 1.6, 0.35)
        return out * np.clip((end - 0.1 - np.arange(len(out)) / RATE) / max(0.3, (end - home) * 0.6), 0, 1)[:, None]

    def music(self, mood="", length=0, key=0, tune=(), beat=0, lead=(), until=10 ** 9):
        """A chord every two beats of four, and a short figure that repeats and changes with the chords. With a tune it only plays along.
        A story says how long a beat is, who has the melody, and after how many beats nothing new begins."""
        np, dice = self.np, self.dice
        speed, scale, orders, band = MOODS[mood or self.job["mood"]]
        beat, root, order = beat or 60 / (speed * dice.uniform(0.95, 1.05)), key or 55 + int(dice.integers(0, 8)), orders[dice.integers(len(orders))]
        song, dry, bar = self.track(), self.track(), 4 * beat
        # Eight half beats for each of two bars: which note of the chord, or none.
        steps = [[int(dice.integers(0, 5)) if dice.random() < (0.45 if s % 2 else 0.8) else None for s in range(8)] for _ in range(2)]
        steps[0][0], kick, shaker, clap, tick = 0, *(self.drum(k) for k in ("kick", "shaker", "clap", "tick"))
        for number in range(int((length or self.job["length"]) / bar) + 1):
            start, step = number * bar, order[number % len(order)]
            chord = [scale[(step + k) % 7] for k in (0, 2, 4, 6)]
            # Close to the notes before, instead of jumping with the chord.
            tones = sorted(root + (c - 7) % 12 - 5 for c in chord[:3 if number % 4 else 4])
            if number * 4 >= until:
                break
            for tone in tones:
                self.put(song, start, self.note("pad", tone, min(4, until - number * 4) * beat + 0.4), 0.10)
            full = "kick" in band and number > 0
            for place, pick in enumerate(steps[number % 2]):
                at = start + place * beat / 2
                if number * 4 + place / 2 >= until:
                    break
                if pick is not None:
                    tone = tones[pick % len(tones)] + 12 * (1 + pick // len(tones))
                    if "pluck" in band:
                        self.put(song, at, self.note("pluck", tone, 0.7), (0.10 if tune else 0.22) * dice.uniform(0.75, 1), 0.35 * np.sin(place))
                    elif "bells" in band and place % 2 == 0:
                        self.put(song, at, self.note("bell", tone, 1.8), 0.13 * dice.uniform(0.7, 1), 0.4 * np.sin(place))
                if "shaker" in band and full:
                    self.put(dry, at, shaker, 0.05 if place % 2 else 0.03, 0.3)
                if "pulse" in band:
                    self.put(dry, at, tick, 0.10 if place % 4 == 0 else 0.04, -0.2)
                    self.put(song, at, self.note("bass", root - 12 + scale[step], 0.25), 0.10)
            if "bass" in band and "pulse" not in band:
                low = root - 12 + (scale[step] if scale[step] < 7 else scale[step] - 12)
                for place, long in ((0, 1.4), (1.5, 0.5), (2.5, 1.2)):
                    if number * 4 + place < until:
                        self.put(song, start + place * beat, self.note("bass", low, long * beat), 0.20)
            if full:
                for place in (0, 2) if "clap" not in band else (0, 1, 2, 3):
                    if number * 4 + place < until:
                        self.put(dry, start + place * beat, kick, 0.34)
                if "clap" in band:
                    for place in (1, 3):
                        if number * 4 + place < until:
                            self.put(dry, start + place * beat, clap, 0.10)
        slow = mood in ("sad", "calm")
        for again in range(int((length or self.job["length"]) / bar / 4) + 1 if tune else 0):
            for at, step, lasts in tune:
                if lead and again % 2 or again * 16 + at / 2 >= until:  # In a story the melody comes back, but it is not always there.
                    continue
                if at % 4 == 0:  # On the strong beats it sings a note of the chord. Between them it may wander.
                    chord = [(order[(again * 4 + at // 8) % len(order)] + k) % 7 for k in (0, 2, 4)]
                    step = min(range(-1, 9), key=lambda s: (s % 7 not in chord, abs(s - step)))
                if lead:
                    self.put(song, (again * 32 + at) * beat / 2, self.note(lead[0], root + lead[2] + scale[step % 7] + 12 * (step // 7), max(0.7, lasts * beat * 0.8)), lead[1])
                    continue
                pitch = root + 12 + scale[step % 7] + 12 * (step // 7)
                self.put(song, (again * 32 + at) * beat / 2, self.note("bell" if slow else "whistle", pitch, max(0.3, lasts * beat / 2 * (1.6 if slow else 0.95))), 0.30 if slow else 0.17)
        return self.room(song, 1.6, 0.35) + dry

    # Sounds of what happens

    def effect(self, kind, lasts, number):
        """[(seconds from the moment, sound)]"""
        np = self.np
        if kind == "pop":  # Each one a little higher than the last.
            up = 2 ** (number * 3 / 12)
            sound = self.slide(0.11, 330 * up, 800 * up, 0.8)
            return [(0, sound * self.shape(len(sound), 0.004, 0.035) * 0.8)]
        if kind == "beat":  # Low, and with a knock that small speakers can play.
            sounds = []
            for at, high, loud in ((0.12 / 1.15, 74, 1), (0.34 / 1.15, 92, 0.65)):
                sound = self.slide(0.2, high * 1.5, high, 0.4)
                knock = self.slide(0.2, high * 4, high * 2.6, 0.4) * self.shape(len(sound), 0.003, 0.03)
                sounds.append((at - 0.015, (sound * self.shape(len(sound), 0.006, 0.055) + 0.5 * knock) * loud * 0.9))
            return sounds
        if kind == "stop":  # Like something that is switched off.
            sound = self.slide(0.7, 420, 70, 0.7)
            return [(0, (sound + 0.3 * self.slide(0.7, 840, 140, 0.7)) * self.shape(len(sound), 0.01, 0.28) * 0.55)]
        if kind == "fall":  # It lands after 0.6 seconds.
            sound, thud = self.slide(0.55, 1500, 420, 1.4), self.slide(0.3, 170, 48, 0.4)
            return [(0, sound * np.linspace(0.05, 0.22, len(sound)) * self.shape(len(sound), 0.05, 9)),
                    (0.58, thud * self.shape(len(thud), 0.002, 0.09)),
                    (0.58, self.hiss(0.15, 200, 1800) * self.shape(len(self.time(0.15)), 0.002, 0.03) * 0.4)]
        if kind == "thud":
            low, knock = self.slide(0.35, 190, 45, 0.4), self.hiss(0.12, 150, 2200)
            return [(0, low * self.shape(len(low), 0.002, 0.09)), (0, knock * self.shape(len(knock), 0.002, 0.03) * 0.5)]
        if kind == "boom":
            low, blast = self.slide(1.1, 120, 32, 0.5), self.hiss(1.2, 60, 1600)
            return [(0, low * self.shape(len(low), 0.004, 0.3)), (0, blast * self.shape(len(blast), 0.004, 0.24) * 0.9)]
        if kind == "snap":
            return [(late, (s := self.hiss(0.07, 1200, 7000)) * self.shape(len(s), 0.001, 0.012) * loud)
                    for late, loud in ((0, 0.8), (0.05, 0.45), (0.12, 0.3), (0.2, 0.18))]
        if kind == "ding":
            t = self.time(1.0)
            return [(0, sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1318, 0.5), (2637, 0.22), (3951, 0.1))) * self.shape(len(t), 0.003, 0.24) * 0.7)]
        if kind in ("steps", "soft steps", "many steps"):  # Heel and toe, on a floor or on grass, sand and snow. No step is quite like the one before.
            sounds, soft = [], kind == "soft steps"
            for walker, pace in ((0, 0.46), (1, 0.41))[:2 if kind == "many steps" else 1]:
                for step in range(int(max(1.4, lasts) / pace)):
                    for late, loud in ((0, 0.42), (0.09, 0.2)):
                        rub = self.hiss(0.09 if soft else 0.05, *((400, 3000) if soft else (180, 1500)))
                        body = self.slide(0.09, 150 - 25 * walker, 70, 0.5) * self.shape(len(self.time(0.09)), 0.002, 0.02) * (0.3 if soft else 0.8)
                        sounds += [(walker * 0.2 + step * pace + late, rub * self.shape(len(rub), 0.012 if soft else 0.002, 0.025 if soft else 0.012) * loud * self.dice.uniform(0.75, 1)),
                                   (walker * 0.2 + step * pace + late, body * loud * self.dice.uniform(0.8, 1))]
            return sounds
        if kind in ("door", "knock"):
            wood = lambda hertz, loud: (self.slide(0.16, hertz * 1.3, hertz, 0.4) * self.shape(len(self.time(0.16)), 0.002, 0.035)
                                        + 0.4 * (s := self.hiss(0.16, 300, 2600)) * self.shape(len(s), 0.001, 0.012)) * loud
            if kind == "knock":
                return [(0.19 * n, wood(230 - 8 * (n % 2), loud)) for n, loud in enumerate((0.7, 0.55, 0.75))]
            t = self.time(0.55)  # A handle, hinges that need oil, and the door that falls shut.
            hinge = np.sign(np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.3, 0.55], [38, 62, 44])) / RATE)) * 0.6 + self.hiss(0.55, 300, 1200)
            return [(0, self.hiss(0.05, 1500, 6000) * self.shape(len(self.time(0.05)), 0.001, 0.008) * 0.35), (0.08, self.only(hinge, 450, 1500) * np.sin(np.pi * t / 0.55) ** 2 * 0.16), (0.72, wood(105, 0.75))]
        low, high, seconds, peak, loud = {
            "whoosh": (300, 3400, 0.45, 0.2, 0.6), "creak": (260, 900, 0.6, 0.3, 0.6),
            "cut": (500, 5000, 0.5, 0.25, 0.4), "swim": (180, 1100, 0.9, 0.35, 0.6), "zoom": (250, 2600, 1.2, 0.95, 0.3),
            "shake": (40, 320, 0.8, 0.15, 0.8), "spin": (500, 2400, 0.8, 0.2, 0.4)}[kind]
        t = self.time(seconds)
        # Swells to its peak and away again, from dull to bright.
        swell = np.where(t < peak, (t / peak) ** 2, np.exp(-(t - peak) / (0.22 * seconds))) * np.minimum(1, (seconds - t) / 0.05)
        sound = self.hiss(seconds, low, high) * (1 - swell * 0.5) + self.hiss(seconds, high * 0.5, high * 1.6) * swell * 0.5
        if kind in ("shake", "spin", "creak"):
            sound = sound * (0.6 + 0.4 * np.sin(2 * np.pi * {"shake": 31, "spin": 7, "creak": 19}[kind] * t))
        return [(-peak if kind == "cut" else 0, sound * swell * loud)]

    def around(self, place, seconds):
        """What a place sounds like, quietly."""
        np, dice = self.np, self.dice
        t, still = self.time(seconds), {"plain": 0}
        if place in still:
            return np.zeros((len(t), 2))
        if place in OUTSIDE:
            return self.scenery(place, seconds)
        low, high = {"ocean": (50, 380), "body": (40, 170), "space": (45, 210), "city": (60, 420), "fire": (80, 700),
                     "night": (90, 300)}.get(place, (250, 1100))
        sound = np.stack([self.hiss(seconds, low, high) for _ in range(2)], axis=1)
        sound *= (0.7 + 0.3 * np.sin(2 * np.pi * 0.23 * t + dice.uniform(0, 6)))[:, None]
        often, make = {
            "ocean": (2.2, lambda: self.slide(0.07, (f := dice.uniform(380, 900)), f * 1.9) * self.shape(len(self.time(0.07)), 0.01, 0.02) * 0.5),
            "fire": (9, lambda: self.hiss(0.02, 1500, 7000) * self.shape(len(self.time(0.02)), 0.001, 0.004) * dice.uniform(0.3, 1)),
            "nature": (0.9, lambda: self.slide(0.13, (f := dice.uniform(2600, 3800)), f * dice.uniform(0.75, 1.3)) * self.shape(len(self.time(0.13)), 0.02, 0.05) * 0.35),
            "night": (2.5, lambda: self.slide(0.3, 4300, 4300) * (np.sin(2 * np.pi * 27 * self.time(0.3)) > 0) * self.shape(len(self.time(0.3)), 0.05, 0.2) * 0.12),
        }.get(place, (0, None))
        for _ in range(int(often * seconds)):
            small, at = make(), int(dice.uniform(0, max(1, len(t) - RATE // 3)))
            small = small[:len(t) - at]
            sound[at:at + len(small)] += small[:, None] * np.array([1, dice.uniform(0.4, 1)])
        return sound * np.minimum(1, np.minimum(t, seconds - t) / min(0.3, seconds / 2))[:, None]

    def scenery(self, place, seconds):
        """The places of a told story, each as loud as the others on average."""
        np, dice = self.np, self.dice
        t, sound = self.time(seconds), np.zeros((len(self.time(seconds)), 2))
        # A line that wanders slowly between two values, about so many times a second.
        drift = lambda often, low, high: np.interp(t, np.linspace(0, seconds, (many := int(seconds * often) + 3)), dice.uniform(low, high, many))
        both = lambda low, high: np.stack([self.hiss(seconds, low, high) for _ in range(2)], axis=1)

        def now_and_then(every, make, first=0.3):
            """Something short, about every so many seconds."""
            at = dice.uniform(first, first + every)
            while at < seconds - 0.4:
                small, start = make(), round(at * RATE)
                small = small[:len(t) - start]
                sound[start:start + len(small)] += small[:, None] * np.array([1, dice.uniform(0.4, 1)])[::dice.choice([-1, 1])]
                at += every * dice.uniform(0.6, 1.4)
        if place in ("sea", "ship"):  # Waves come in quickly and run out slowly, and never all at once.
            for size, long in ((1, 7.3), (0.7, 4.9)):
                wave_ = ((t / long + dice.uniform()) % 1)
                swell = np.where(wave_ < 0.35, np.sin(np.pi / 2 * wave_ / 0.35) ** 2, np.cos(np.pi / 2 * (wave_ - 0.35) / 0.65) ** 2)
                sound += both(120, 900) * (0.12 + size * swell)[:, None] + both(900, 4500) * (0.45 * size * swell ** 3)[:, None]
            if place == "ship":
                now_and_then(4.5, lambda: self.only(np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(26, 48, round(0.7 * RATE))) / RATE)), 200, 900) * np.hanning(round(0.7 * RATE)) * 0.5)
        elif place == "street":  # Cars that pass, far away.
            sound += both(60, 500) * drift(0.3, 0.4, 0.7)[:, None]
            now_and_then(5, lambda: self.hiss(3.2, 120, 1100) * np.hanning(len(self.time(3.2))) ** 2 * dice.uniform(0.5, 1), 0)
        elif place == "wind":
            gust = drift(0.5, 0.15, 1)
            sound += both(120, 700) * gust[:, None] + both(500, 900) * (0.5 * gust ** 2)[:, None]
            howl = np.sin(2 * np.pi * np.cumsum(330 + 130 * gust + drift(3, -6, 6)) / RATE)
            sound += (howl * gust ** 3 * 0.10)[:, None]
        elif place == "train":  # Wheels over the gaps between the rails, two and two.
            sound += both(50, 420) * 0.7
            clack = lambda loud: self.hiss(0.09, 250, 1900) * self.shape(len(self.time(0.09)), 0.002, 0.018) * loud
            for beat in np.arange(0.1, seconds - 0.5, 0.78):
                for late, loud in ((0, 0.8), (0.13, 0.6)):
                    self.lay(sound, beat + late, clack(loud))
        elif place == "market":  # Many people talk, too far away to make out a word.
            for _ in range(9):
                pitch, talks = dice.uniform(105, 235) * drift(2.5, 0.85, 1.2), np.clip(drift(dice.uniform(6, 9), -0.7, 1), 0, 1) * np.clip(drift(0.5, -0.4, 1.4), 0, 1)
                turn = 2 * np.pi * np.cumsum(pitch) / RATE
                words_ = sum(np.sin(k * turn) / k ** 0.8 for k in range(2, 9)) * talks
                sound += words_[:, None] * np.array([1, dice.uniform(0.3, 1)])[::dice.choice([-1, 1])] * 0.12
            sound = self.only(sound, 260, 1300) + both(150, 700) * 0.12
        elif place == "cave":  # A drop falls, and the walls answer.
            sound += both(50, 260) * 0.25

            def drop():
                high = dice.uniform(900, 1900)
                one = self.slide(0.1, high, high * 1.5, 0.6) * self.shape(len(self.time(0.1)), 0.002, 0.02)
                out = np.zeros(round(1.3 * RATE))
                for again in range(5):
                    out[(start := round(0.23 * again * RATE)):start + len(one)] += one * 0.5 ** again
                return out * dice.uniform(0.5, 1)
            now_and_then(1.9, drop)
        else:  # The forest at night: leaves, crickets, and now and then an owl.
            sound += both(250, 1400) * drift(0.4, 0.1, 0.3)[:, None]
            chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0.2) * np.clip(np.sin(2 * np.pi * 0.9 * t) * 4, 0, 1)
            sound += self.only(chirp, 3000, 6000)[:, None] * np.array([0.06, 0.03])

            def owl():
                calls = [self.slide(long, 400, 340, 2) * np.hanning(len(self.time(long))) for long in (0.35, 0.7)]
                return np.concatenate([calls[0], np.zeros(round(0.25 * RATE)), calls[1]]) * 0.35
            now_and_then(8, owl, 1)
        sound *= 0.05 / (np.sqrt((self.only(sound, 150, 9000) ** 2).mean()) + 1e-9)
        return sound * np.minimum(1, np.minimum(t, seconds - t) / min(0.3, seconds / 2))[:, None]

    def lay(self, sound, at, small):
        """Add something short to a stretch that is not as long as the film."""
        start = round(at * RATE)
        small = small[:len(sound) - start]
        sound[start:start + len(small)] += small[:, None]

    # The mix

    def read(self, file):
        np = self.np
        with wave.open(file, "rb") as got:
            rate, sides = got.getframerate(), got.getnchannels()
            sound = np.frombuffer(got.readframes(got.getnframes()), "<i2").reshape(-1, sides) / 32768
        if rate == RATE:
            return sound
        size = easy(len(sound))
        many = round(size * RATE / rate)
        return np.fft.irfft(np.fft.rfft(sound, size, axis=0), many, axis=0)[:round(len(sound) * RATE / rate)] * (many / size)

    def loud(self, sound, where):
        """How loud it is, as people hear it, more or less: low rumbling counts little."""
        heard = self.only(sound, 150, 9000)[where]
        return 10 * self.np.log10((heard ** 2).mean() + 1e-12)

    def talk(self, speaking):
        """The same line, with the gaps between the lines of a conversation closed."""
        np = self.np
        line, change = speaking.copy(), np.flatnonzero(np.diff(speaking))
        for end, start in zip(change, change[1:]):
            if speaking[end] and start - end < 1.1 * RATE:
                line[end:start + 1] = 1
        return line

    def mix(self):
        np, job = self.np, self.job
        voice, speaking = self.track(), np.zeros(self.size)
        for file, start in job["voice"]:
            sound = self.read(file)
            self.put(voice, start, np.repeat(sound[:, :1], 2, axis=1))
            speaking[round(start * RATE):round(start * RATE) + len(sound)] = 1
        said, told = speaking > 0, job.get("story")
        level, parts = self.loud(voice, said), {}
        # The music makes room for the voice, and holds its breath when something stops.
        room = 1 - 0.35 * self.smooth(speaking)
        for kind, start, lasts, _ in job["cues"]:
            if kind == "stop":
                hold = np.zeros(self.size)
                hold[round(start * RATE):round((start + 0.8) * RATE)] = 1
                room *= 1 - 0.8 * self.smooth(hold)
        if job["own"]:
            own = self.read(job["own"])
            parts["music"] = np.tile(own, (self.size // len(own) + 1, 1))[:self.size]
        elif job.get("score"):
            parts["music"] = self.score()
        elif told:
            parts["music"] = self.story()
        elif job["mood"]:
            parts["music"] = self.music()
        if job.get("lead"):  # A film without words. The music is what is heard, and it only steps back for the voice at the end.
            room = 1 - 0.75 * self.smooth(speaking)
        if told:  # Between two lines that follow each other it stays down. Up and down with every line would be restless.
            room = 1 - 0.6 * self.smooth(self.talk(speaking))
        if "music" in parts:
            parts["music"] = parts["music"] * room[:, None]
        parts["effects"], parts["places"] = self.track(), self.track()
        for kind, start, lasts, number in job["cues"]:
            for later, sound in self.effect(kind, lasts, number):
                self.put(parts["effects"], start + later, sound, 1, 0.25 * np.sin(number * 2.4))
        for place, start, end in job["places"]:
            near = self.around(place, end - start)
            if told and np.abs(near).max():  # Every place as loud as the next one, however it is made.
                near = near * 0.05 / np.sqrt((self.only(near, 150, 9000) ** 2).mean())
            self.put(parts["places"], start, near)
        # Less of everything where a voice is clearest, while there is one.
        clear = self.smooth(speaking)[:, None] * 0.65
        for name, part in parts.items():
            parts[name] = part - clear * self.only(part, 900, 3800)
        total, levels = voice, {"voice": round(level, 1)}
        for name, part in parts.items():
            if not np.abs(part).max():
                continue
            if name == "music" and job.get("lead"):
                gain = 10 ** ((level - 3 - self.loud(part, ~said)) / 20)
            elif name == "effects" and job.get("lead"):
                gain = 10 ** ((level + 7) / 20) / np.abs(self.only(part, 150, 9000)).max()
            elif name == "effects" and told:  # In a story there may be nothing but footsteps, and they are to stay footsteps.
                gain = 10 ** ((level + 20 - BELOW[name]) / 20) / max(0.6, np.abs(self.only(part, 150, 9000)).max())
            elif told and name == "places":  # Not all of the film has a sound of its own, and somebody may be silent just where it has.
                gain = 10 ** ((level - 29 - self.loud(part, np.abs(part).max(axis=1) > 0)) / 20)
            elif name == "effects":  # Short ones, so what counts is how loud they are at their loudest.
                gain = 10 ** ((level + 20 - BELOW[name]) / 20) / np.abs(self.only(part, 150, 9000)).max()
            else:
                gain = 10 ** ((level - BELOW[name] - self.loud(part, said)) / 20)
            part = part * gain
            levels[name] = round(self.loud(part, said), 1)
            total = total + part
        ends = np.minimum(1, (self.size - np.arange(self.size)) / (0.35 * RATE))
        total = total * ends[:, None]
        return total * min(1, 0.95 / np.abs(total).max()), levels


def main(addon, job, out):
    sys.path.insert(0, addon)
    import numpy as np
    sound, levels = Studio(np, json.loads(Path(job).read_text(encoding="utf-8"))).mix()
    with wave.open(str(Path(out) / "mix.wav"), "wb") as file:
        file.setnchannels(2), file.setsampwidth(2), file.setframerate(RATE)
        file.writeframes((sound * 32767).astype("<i2").tobytes())
    print(json.dumps(levels))


if __name__ == "__main__":
    main(*sys.argv[1:])
