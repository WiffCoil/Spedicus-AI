"""How a told story sounds: who speaks how, the way of each line, the music of the scenes, and the sounds of places and deeds."""
import json
import random
import tempfile
import types
import unittest
import wave
from pathlib import Path
from unittest import mock

from spedicus.agent import cartoon, shorts, sound, sound_worker, voice_worker, voices

try:
    import numpy as np
except ImportError:
    np = None

PEOPLE = [{"name": "Mara", "age": "adult", "sex": "woman", "size": ""}, {"name": "Tom", "age": "kid", "sex": "man", "size": "small"}, {"name": "Old Bo", "age": "old", "sex": "man", "size": "big"},
          {"name": "Ida", "age": "adult", "sex": "woman", "size": ""}, {"name": "Grum", "age": "adult", "sex": "man", "size": "giant"}, {"name": "Kit", "age": "teen", "sex": "", "size": ""}]
SHOT = {"place": "forest", "night": False, "who": "nobody", "does": "stands", "feels": "calm", "thing": "", "thing_does": "sits", "camera": "still", "when": "", "shout": ""}


def parts(*lasts):
    starts = [sum(lasts[:n]) for n in range(len(lasts))]
    return [{"start": a, "end": a + b, "words": []} for a, b in zip(starts, lasts)]


class CastTests(unittest.TestCase):
    def test_everybody_has_a_voice_of_their_own(self):
        got = voices.cast(PEOPLE, "af_heart")
        self.assertEqual(set(got), {p["name"] for p in PEOPLE})
        self.assertEqual(len({v for v, _ in got.values()} | {"heart"}), len(PEOPLE) + 1)
        self.assertTrue({v for v, _ in got.values()} <= set(shorts.VOICES))
        for _ in range(5):
            self.assertEqual(voices.cast(random.sample(PEOPLE, len(PEOPLE)), "heart"), got)
        self.assertTrue(got["Mara"][0] in voices.WOMEN and got["Ida"][0] in voices.WOMEN and got["Old Bo"][0] in voices.MEN and got["Grum"][0] in voices.MEN)
        self.assertGreater(got["Tom"][1], got["Mara"][1])
        self.assertLess(got["Grum"][1], 1)
        self.assertNotIn(got["Mara"][0], [voices.cast(PEOPLE, got["Mara"][0])[n][0] for n in got])  # Never the narrator's.

    def test_nobody_is_said_to_be_a_man_or_a_woman(self):
        two = [{"name": n, "age": "", "sex": "", "size": ""} for n in ("Pim", "Lu")]
        self.assertEqual(len({voice in voices.WOMEN for voice, _ in voices.cast(two, "heart").values()}), 2)
        self.assertEqual(set(voices.cast([{"name": "Pim"}, {"name": "Lu", "age": None, "sex": None, "size": None}], "puck")), {"Pim", "Lu"})
        self.assertEqual(voices.cast([], "heart"), {})

    def test_more_people_than_voices(self):
        got = voices.cast([{"name": f"P{n}", "age": ("kid", "adult", "old")[n % 3], "sex": "man", "size": ""} for n in range(45)], "heart")
        self.assertEqual(len(set(got.values())), 45)
        self.assertTrue(all(0.8 <= pitch <= 1.4 for _, pitch in got.values()))


class WayTests(unittest.TestCase):
    def way(self, say, who="Mara", feels="", mood="curious", last=None, **shot):
        return voices.way({"say": say, "who": who}, {**SHOT, "who": who, "feels": feels, "mood": mood, **shot}, last)

    def test_a_feeling_is_heard(self):
        plain, sad, scared = (self.way("The boat is gone.", feels=f) for f in ("", "sad", "scared"))
        self.assertEqual(plain, {"speed": 1, "gain": 1, "before": 0, "after": 0})
        self.assertTrue(sad["speed"] < 0.95 < 1.05 < scared["speed"] and sad["gain"] < 0.9 and sad["before"] > 0)
        self.assertLess(self.way("The boat is gone.", "narrator", "angry", "sad")["speed"], 1)  # The narrator goes by the scene, not by the face in the picture.
        self.assertEqual(voices.way({"say": "Oh.", "who": "Tom"}, {**SHOT, "who": "Mara", "feels": "angry"}), plain)
        self.assertEqual(voices.way({"say": "Oh.", "who": "Tom"}, {}), plain)

    def test_a_talk_has_room_to_breathe(self):
        lines = [{"say": "Where is it?", "who": "Mara"}, {"say": "I do not know.", "who": "Tom"}, {"say": "I looked.", "who": "Tom"}, {"say": "Run!", "who": "Mara"}]
        got = voices.ways(lines, [{**SHOT, "mood": "curious"}] * 3 + [{**SHOT, "mood": "tense", "big": True}])
        self.assertTrue(got[0]["after"] > 0.1 < got[1]["before"] and got[2]["before"] == 0 and got[3]["before"] > 0.3)


class TimingTests(unittest.TestCase):
    def test_quiet_around_a_line_has_no_words_in_it(self):
        line = "He came, and left."
        plain = shorts.word_times(line, 5, 2, [(0.6, 0.8)])
        moved = shorts.word_times(line, 5, 2.7, [[0, 0.3], [0.9, 1.1], [2.3, 3.7]])
        for (word, a, b), (same, c, d) in zip(plain, moved, strict=True):
            self.assertEqual(word, same)
            self.assertAlmostEqual(a + 0.3, c), self.assertAlmostEqual(b + 0.3, d)
        self.assertEqual(shorts.word_times(line, 5, 2.71, [[0, 0.3], [0.9, 1.1], [2.3, 3.7]]), moved)  # Rounded to whole pictures, as film() does it.

    @unittest.skipUnless(np, "numpy is not here")
    def test_the_worker_tells_the_time_exactly(self):
        rate, asked = 24000, []

        def create(line, voice, speed, lang):
            asked.append((voice, round(speed, 4)))
            t = np.arange(round(rate / speed)) / rate
            return np.concatenate([np.zeros(2400), 0.4 * np.sin(2 * np.pi * 200 * t), np.zeros(4800), 0.4 * np.sin(2 * np.pi * 200 * t), np.zeros(2400)]), rate
        kokoro = types.SimpleNamespace(create=create, get_voices=lambda: ["af_bella", "am_puck"])
        job = {"voice": "bella", "speed": 1.0, "cast": [["bella", 1], ["puck", 1.25]], "lines": ["One, two.", "Three, four."]}
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(voice_worker, "load", lambda addon: kokoro), mock.patch("builtins.print") as told:
            def run(**more):
                (Path(temp) / "job.json").write_text(json.dumps({**job, **more}), encoding="utf-8")
                voice_worker.main("", Path(temp) / "job.json", temp)
                sounds = []
                for number in range(2):
                    with wave.open(str(Path(temp) / f"{number}.wav")) as file:
                        sounds.append(np.frombuffer(file.readframes(file.getnframes()), "<i2") / 32768)
                return json.loads(told.call_args[0][0]), sounds
            before, plain = run()
            self.assertEqual(run(ways=[{}, None])[0], before)
            after, heard = run(ways=[{"speed": 0.8, "gain": 0.5, "before": 0.25, "after": 0.4}, {"speed": 1, "gain": 9, "before": 0, "after": 0}])
        self.assertEqual(asked[-2:], [("af_bella", 0.8), ("am_puck", 0.8)])
        for one, wav in zip(after, heard):
            self.assertAlmostEqual(one["lasts"], len(wav) / rate, 4)
        self.assertEqual(np.abs(heard[0][:round(0.25 * rate)]).max(), 0)
        self.assertEqual(np.abs(heard[0][-round(0.4 * rate):]).max(), 0)
        self.assertAlmostEqual(np.abs(heard[0]).max(), np.abs(plain[0]).max() / 2, 2)
        self.assertLess(np.abs(heard[1]).max(), 0.98)  # As loud as it goes, and not broken.
        lead, comma, tail = after[0]["pauses"]
        self.assertEqual((lead, tail[0]), ([0, 0.25], after[0]["lasts"] - 0.4))
        self.assertEqual(np.abs(heard[0][round((comma[0] + 0.02) * rate):round((comma[1] - 0.02) * rate)]).max(), 0)
        words = shorts.word_times("One, two.", 0, after[0]["lasts"], after[0]["pauses"])
        self.assertAlmostEqual(words[0][1], 0.25), self.assertAlmostEqual(words[0][2], comma[0], 1), self.assertAlmostEqual(words[1][2], tail[0])

    @unittest.skipUnless(np, "numpy is not here")
    def test_a_line_with_nothing_to_say_is_silence_and_no_end_of_the_film(self):
        asked = []

        def create(line, voice, speed, lang):
            asked.append(speed)
            if not any(c.isalnum() for c in line):
                raise ValueError("Nothing to synthesize")  # As kokoro-onnx has it.
            return np.full(24000, {"quiet": 0.004, "dead": 0}.get(line, 0.4)), 24000
        kokoro = types.SimpleNamespace(create=create, get_voices=lambda: ["am_puck"])

        def run(lines, **more):
            (Path(temp) / "job.json").write_text(json.dumps({"voice": "puck", "speed": 0.95, "lines": lines, **more}), encoding="utf-8")
            voice_worker.main("", Path(temp) / "job.json", temp)
            return [one["lasts"] for one in json.loads(told.call_args[0][0])]
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(voice_worker, "load", lambda addon: kokoro), mock.patch("builtins.print") as told:
            self.assertEqual(run(["Hi.", "...", "", "dead", "quiet"]), [1, 0.5, 0.5, 0.5, 1])
            self.assertEqual(run(["?!", "Hi."], cast=[["puck", 1.2]] * 2, ways=[{"gain": 1.2, "before": 0.25}, {}])[0], 0.75)
            run(["Hi."], cast=[["puck", 9]])
            with self.assertRaisesRegex(SystemExit, "Nothing could be spoken"):
                run(["...", "?!"])
        self.assertTrue(all(0.5 <= speed <= 2 for speed in asked))


class SceneTests(unittest.TestCase):
    def test_scenes_and_the_big_moment(self):
        shots = [{**SHOT, "mood": m} for m in ("calm", "calm", "tense", "tense", "upbeat", "")]
        starts = [0, 3, 6, 9, 12, 15]
        self.assertEqual(sound.story(shots, starts, 18), {"scenes": [["calm", 0, 6], ["tense", 6, 12], ["upbeat", 12, 18]], "big": [12], "last": 15})
        shots[3]["big"] = True  # In the middle of a scene: the music begins anew there.
        self.assertEqual(sound.story(shots, starts, 18)["scenes"][1:3], [["tense", 6, 9], ["tense", 9, 12]])
        self.assertEqual(sound.story([SHOT] * 3, [0, 1, 2], 3), {})
        self.assertEqual([m for m, *_ in sound.story([{"mood": "calm"}, {"mood": "sad"}, {"mood": "calm"}], [0, 4, 5], 9)["scenes"]], ["calm"])  # One second is no scene.

    def test_places_and_deeds(self):
        self.assertEqual([sound.around({"place": p, "night": n}) for p, n in (("forest", False), ("forest", True), ("old village", False), ("library", False), ("snowy mountain", True), ("nowhere", False))],
                         ["nature", "forest night", "nature", "", "wind", ""])
        self.assertTrue({*sound.AROUND.values(), *sound.AT_NIGHT.values()} - {"nature", "night", "fire", "space", "body"} <= {*sound_worker.OUTSIDE})
        self.assertEqual([k for k, _ in sound.walks({"place": "kitchen", "enters": "who", "leaves": ""}, 0, 4)], ["door", "steps"])
        self.assertEqual([k for k, _ in sound.walks({"place": "beach", "enters": "", "leaves": "both"}, 0, 4)], ["many steps"])
        self.assertEqual(sound.walks({"place": "beach", "enters": "", "leaves": ""}, 0, 4), [])

    def heard(self, shots, mood):
        jobs, me = [], types.SimpleNamespace(sounds=cartoon.SOUNDS, topic="The boat", temp=Path("x"), box=types.SimpleNamespace(tell=lambda text: None))
        me.sounds_job, timeline = jobs.append, parts(*[3] * len(shots))
        cues = cartoon.Cartoon.moments(me, shots, timeline)
        cartoon.Cartoon.mix(me, [], cues, [t["start"] for t in timeline], timeline[-1]["end"], mood)
        return jobs[0]

    def test_the_job_of_a_film(self):
        old = self.heard([SHOT, {**SHOT, "does": "falls"}], "upbeat")
        self.assertEqual({k: v for k, v in old.items() if k != "voice"}, {"length": 6, "seed": "The boat", "mood": "upbeat", "own": "", "places": [], "cues": [["cut", 3, 1, 0], ["thud", 4.05, 1, 1]]})
        shots = [{**SHOT, "mood": "calm"}, {**SHOT, "mood": "calm", "does": "walks"}, {**SHOT, "mood": "sad", "place": "sea"}]
        new = self.heard(shots, "auto")
        self.assertEqual((new["mood"], [s[0] for s in new["story"]["scenes"]], [p[0] for p in new["places"]]), ("", ["calm", "sad"], ["nature", "sea"]))
        self.assertEqual([c[0] for c in new["cues"]], ["soft steps", "cut"])  # No cut is heard where the place stays.
        self.assertNotIn("story", self.heard(shots, "tense"))  # What the user asked for.
        self.assertEqual(self.heard(shots, "")["mood"], "")


@unittest.skipUnless(np, "numpy is not here")
class MusicTests(unittest.TestCase):
    def job(self, **more):
        return {"length": 24.0, "seed": "The boat", "mood": "", "own": "", "voice": [], "cues": [], "places": [], "story": {"scenes": [["calm", 0, 8], ["tense", 8, 15], ["upbeat", 15, 24]], "big": [15], "last": 21.0}, **more}

    def test_the_music_of_a_story(self):
        music = sound_worker.Studio(np, self.job()).story()
        loud = lambda a, b: np.sqrt((music[round(a * 48000):round(b * 48000)] ** 2).mean())
        self.assertTrue(all(loud(n, n + 2) > 0.05 for n in (0, 4, 9, 12, 16, 19)))
        self.assertEqual(loud(14.35, 14.95), 0)
        self.assertGreater(loud(15, 15.5), 0.05)
        self.assertTrue(loud(21, 22) > 5 * loud(23.4, 23.9) and loud(23.92, 24) < 1e-9)  # It dies away on the last picture.
        def click(sound, cut):  # A click is the only thing here that has such high pitches.
            return np.abs(sound_worker.Studio(np, self.job()).only(sound, 15000, 10 ** 6))[round(cut * 48000) - 2400:round(cut * 48000) + 2400].max()
        self.assertTrue(all(click(music, cut) < 0.01 for cut in (8, 14.3, 15, 21)))
        broken = music.copy()
        broken[8 * 48000:] = np.roll(music, 7000, axis=0)[8 * 48000:]
        self.assertGreater(click(broken, 8), 0.05)
        self.assertTrue(np.array_equal(music, sound_worker.Studio(np, self.job()).story()))

    def test_one_key_happy_or_sad(self):
        for mood, third, other in (("upbeat", 4, 3), ("sad", 3, 4)):
            studio, keys = sound_worker.Studio(np, self.job(length=20.0, story={"scenes": [[mood, 0, 20]], "big": [], "last": 20})), []
            real = studio.music
            studio.music = lambda *args: keys.append(args[2]) or real(*args)
            sound = studio.story()[:, 0]
            power, hertz = np.abs(np.fft.rfft(sound)) ** 2, np.fft.rfftfreq(len(sound), 1 / 48000)
            near = (hertz > 90) & (hertz < 900)
            notes = np.bincount((np.round(69 + 12 * np.log2(hertz[near] / 440)).astype(int) - keys[0]) % 12, power[near], 12) / power[near].sum()
            self.assertGreater(notes[list(sound_worker.MOODS[mood][1])].sum(), 0.95)
            self.assertGreater(notes[third], 5 * notes[other])

    def test_the_whole_mix(self):
        with tempfile.TemporaryDirectory() as temp:
            file = str(Path(temp) / "v.wav")
            t = np.arange(48000) / 24000
            voice_worker.save(file, 0.3 * np.sin(2 * np.pi * 300 * t) + 0.1 * np.sin(2 * np.pi * 1200 * t), 24000, np)
            places = [[kind, 2.5 * n, 2.5 * n + 2.5] for n, kind in enumerate(sound_worker.OUTSIDE)]
            cues = [[kind, 1 + 3 * n, 1, n] for n, kind in enumerate(("steps", "soft steps", "many steps", "door", "knock"))]
            job = self.job(voice=[[file, 3.0], [file, 5.4], [file, 17.0]], places=places, cues=cues)
            studio = sound_worker.Studio(np, job)
            mixed, levels = studio.mix()
        self.assertEqual(mixed.shape, (24 * 48000, 2))
        self.assertTrue(np.isfinite(mixed).all() and np.abs(mixed).max() <= 0.95)
        self.assertGreater(levels["voice"] - levels["music"], 15)
        self.assertGreater(levels["voice"] - levels["places"], 20)
        speaking = np.zeros(studio.size)
        speaking[3 * 48000:5 * 48000] = speaking[round(5.4 * 48000):round(7.4 * 48000)] = 1
        self.assertTrue(studio.talk(speaking)[5 * 48000:round(5.4 * 48000)].all())  # The music stays down between two lines of a talk.

    def test_every_place_is_as_loud_as_the_next(self):
        studio = sound_worker.Studio(np, self.job())
        for kind in sound_worker.OUTSIDE:
            sound = studio.around(kind, 6)
            self.assertEqual(sound.shape, (6 * 48000, 2))
            self.assertAlmostEqual(20 * np.log10(np.sqrt((studio.only(sound, 150, 9000) ** 2).mean())), -26, delta=1.5, msg=kind)
            self.assertEqual(len(studio.around(kind, 0.3)), 14400)


if __name__ == "__main__":
    unittest.main()
