import json
import re
import unittest
import wave
from pathlib import Path
from unittest import mock

from spedicus.agent import cartoon, places, realistic, shorts, silent, sound_worker, styles
from tests.test_agent import Base

STAGE = Path(cartoon.__file__).with_name("stage")
CAST = {"star": "octopus", "place": "beach", "friend": "mouse", "wish": "cookie", "next": "birthday cake", "thrown": "teddy bear", "step": "balloon", "ride": "rocket", "treat": "banana", "toy": "guitar", "baby": "duck",
        "monster": "ghost", "gift": "umbrella", "hiding": "pumpkin", "scare": "snail", "hat": "top hat", "shade": "umbrella", "radio": "radio", "noise": "drum", "weight": "rock"}


class SilentTests(Base):
    def film(self, answer=None):
        self.asked = []

        def ask(role, request, shape, **more):
            self.asked.append(request)
            made = {k: v["enum"][0] if "enum" in v else ["a", "b", "c"] if v["type"] == "array" else "Who gets the cookie?" for k, v in shape["properties"].items()}
            return {**made, **{k: v for k, v in (answer or {}).items() if k in made}}
        temp = self.root / "temp"
        temp.mkdir(exist_ok=True)
        self.box.tell = lambda text: None
        return silent.Film(self.box, ask, None, temp)

    def test_it_is_known_when_no_words_are_wanted(self):
        for said in ("make a video without words", "a story with no talking please", "an animation story, not really any words, just some music", "make a silent film about a goat", "a wordless cartoon", "just music, no voice"):
            self.assertTrue(silent.ASKED.search(said), said)
        for said in ("make a video about why music makes us cry", "how are words made", "a cartoon about a silent night", "a video in other words about bees"):
            self.assertFalse(silent.ASKED.search(said), said)
        self.assertEqual(silent.bare("make me a video without words about a goat"), "about a goat")

    def test_every_story_hangs_together(self):
        for name, (shape, _) in silent.SHAPES.items():
            c = {**CAST, "shape": name, **({"wish": "guitar"} if name == "the rivals" else {})}
            beats = self.film().beats(c, 45)
            lasts = sum(silent.ACTS[b["does"]][0] for b in beats)
            self.assertTrue(30 < lasts < 58, (name, lasts))
            self.assertGreaterEqual(sum(b["who"] == "octopus" for b in beats) / len(beats), .4, name)
            acts = [(b["who"], b["does"], b["what"], b["to"]) for b in beats]
            self.assertEqual(len(acts), len(set(acts)) + (name in ("the strange egg", "the melting friend", "the big race")), name)  # Nothing happens twice. Only the baby may cry again, the snowman has to be built again, and the fast one comes along twice.
            self.assertIn("upbeat", [b["tune"] for b in beats[-3:]], name)
            for b in beats:
                for thing in filter(None, (b["who"], b["what"], b["to"], b["perch"])):
                    self.assertTrue(realistic.find(thing, loose=False), thing)
        beats = silent.kind_one(CAST)  # What fell on its head is what the friend has been crying for.
        does = {b["does"]: b for b in beats}
        self.assertEqual({does["throws"]["what"], does["gives"]["what"]}, {"teddy bear"})
        self.assertEqual(does["gets it with"]["what"], does["jumps for"]["what"])

    def test_every_story_can_be_built_with_every_choice_and_every_length(self):
        said = {"the long swap": "a goat swaps things", "the noisy neighbour": "a goat with a loud neighbour", "the clumsy helper": "a clumsy friend"}
        for shape, _ in silent.SHAPES.items():
            if shape in said:
                self.assertEqual(self.film().outline(said[shape])["shape"], shape)
            film = self.film({"b_shape": shape})
            film.box.private = True
            for turn in range(7):  # Every place of every menu.
                ask, big = film.ask, []

                def chosen(role, request, form, **more):
                    made = ask(role, request, form, **more)
                    big.extend(form["properties"].get("a_friend", {}).get("enum", []))
                    return {k: v["enum"][turn % len(v["enum"])] if k != "b_shape" and "enum" in (v := form["properties"][k]) else made[k] for k in made}
                with mock.patch.object(silent, "SHAPES", {shape: silent.SHAPES[shape]}), mock.patch.object(film, "ask", chosen):
                    c = film.outline("")
                cast = [v for k, v in c.items() if k not in ("radio", "wish", "shape", "place", "shade") and v]
                self.assertEqual(len(cast), len(set(cast)), c)
                if shape == "the clumsy helper":
                    self.assertLessEqual(set(big), set(silent.LARGE))
                for seconds in range(25, 71):
                    beats = film.beats(c, seconds)
                    self.assertGreater(len(beats), 9)
                    self.assertTrue(all(b["does"] in silent.ACTS and b["who"] for b in beats), c)
                    self.assertEqual(len(film.telling(beats)), len(beats))
                    self.assertEqual(beats[-1], silent.SHAPES[shape][0](c)[-1])  # Whatever is left out, it has its end.
                    if shape in said:
                        self.assertLessEqual(sum(silent.ACTS[b["does"]][0] for b in beats), max(seconds + 6, 44.5))
            film.box.private = False

    def test_what_failed_comes_back_as_the_answer(self):
        swap, noise, help_ = (silent.SHAPES[name][0](CAST) for name in ("the long swap", "the noisy neighbour", "the clumsy helper"))
        self.assertEqual([(b["who"], b["what"], b["to"]) for b in swap if b["does"] == "gives"], [("octopus", "teddy bear", "mouse"), ("octopus", "teddy bear", "duck"), ("duck", "umbrella", "octopus"), ("octopus", "umbrella", "mouse")])
        self.assertEqual([b["who"] for b in noise if b["what"] == "drum" and b["does"] in ("steals", "gives")], ["octopus", "octopus"])  # It takes the noise away, and brings it back itself.
        self.assertEqual([(b["who"], b["what"], b["happens"]) for b in help_ if b["does"] == "pushes"], [("mouse", "castle", "breaks"), ("octopus", "rock", ""), ("mouse", "rock", "rolls")])
        self.assertIn("The mouse dances around a drum.", " ".join(self.film().telling([silent.Beat("mouse", "sleeps"), silent.Beat("mouse", "dances", "drum")])))

    def test_all_that_can_be_chosen_can_be_shown(self):
        for names in (silent.BABIES, silent.SCARY, silent.TREATS, silent.GIFTS, silent.STEPS, silent.RIDES, silent.WEIGHTS, silent.NOISY, ["bed"], silent.HIDING, silent.TINY_SCARE, silent.GROUNDS.values()):
            for name in names:
                self.assertTrue((realistic.READY / f"{name.replace(' ', '_')}.webp").is_file(), name)
        for who in (*silent.ACTORS, *silent.SCARY, *silent.BABIES):  # Everybody who acts has eyes to do it with.
            self.assertTrue(1 <= len(silent.EYES.get(who, ())) <= 2, who)
            self.assertTrue(all(0 <= x <= 1 and 0 <= y <= .65 and .005 < r < .2 for x, y, r in silent.EYES[who]), who)
        self.assertLessEqual(set(silent.GROUNDS), set(places.PLACES))
        code = (STAGE / "tale.js").read_text(encoding="utf-8")
        shown = {a or b for a, b in re.findall(r"^    (?:'([\w ]+)'|(\w+))\(t, A", code, re.M)}
        self.assertEqual(shown, set(silent.ACTS))
        for made in (silent.STEPS, silent.RIDES, silent.WEIGHTS, silent.BREAKS):
            self.assertLessEqual(set(made.values()), set(cartoon.MOVES) | {"rolls", "slides", "cracks open"})

    def test_he_casts_the_story_and_nobody_twice(self):
        c = self.film().outline("")
        chosen = [v for k, v in c.items() if k not in ("radio", "wish")]
        self.assertEqual(len(chosen), len(set(chosen)))
        kept = json.loads((self.box.home / "silent-stories.json").read_text(encoding="utf-8"))
        self.assertIn(c["star"], kept)
        again = self.film().outline("")
        self.assertNotEqual(again["shape"], c["shape"])
        self.assertNotEqual(again["star"], c["star"])  # The menu leaves out who played lately.

    def test_who_the_user_names_plays_it(self):
        film = self.film({"b_shape": "the kind one"})
        c = film.outline("an octopus that wants a cookie and meets a mouse")
        self.assertEqual((c["star"], c["friend"], c["wish"]), ("octopus", "mouse", "cookie"))
        self.assertEqual(self.film().outline("a goat finds an egg")["shape"], "the strange egg")
        self.assertEqual(self.film().outline("a pig meets a lonely ghost")["monster"], "ghost")

    def test_it_is_filmed_without_a_word_before_the_end(self):
        film = self.film()
        film.style, film._addon, jobs = styles.find("travel poster"), lambda name: self.root, []
        film.outline = lambda idea: {**CAST, "shape": "the kind one"}
        said = []

        def works(addon, worker, job, *more, **other):
            made = json.loads(Path(job).read_text(encoding="utf-8"))
            jobs.append((worker, made))
            if "lines" in made:
                said.extend(made["lines"])
                return json.dumps([{"lasts": 3.0, "pauses": []}])
        with mock.patch("spedicus.agent.addons.work", works), mock.patch.object(film, "_ffmpeg"), mock.patch.object(film, "_program", lambda: "ffmpeg"), mock.patch.object(film, "inspect"), mock.patch.object(film, "pack", lambda script, video, credits: self.root):
            _, script, length = film.make("", 45)
        self.assertEqual(said, [film.ending])
        stage, noise = (next(j for w, j in jobs if key in j) for key in ("tale", "score"))
        self.assertEqual(stage["tale"]["star"], "octopus")
        self.assertEqual([s["beat"]["does"] for s in stage["shots"][:3]], ["walks in", "sees up high", "wants"])
        self.assertTrue(all(not part["words"] for part in stage["timeline"][:-1]))
        self.assertLessEqual({s["beat"]["what"] for s in stage["shots"][:-1]} - {""}, set(stage["book"]))
        self.assertEqual((noise["score"][0][1], round(noise["score"][-1][2], 3)), (0, round(length, 3)))
        self.assertIn("sad", [mood for mood, *_ in noise["score"]])
        self.assertTrue(noise["lead"])
        self.assertEqual(script["lines"][0]["say"], "An octopus walks along.")

    def test_the_tools_know_it(self):
        made = mock.Mock(notes=[], style=styles.find("travel poster"))

        def make(*args, **more):
            made.style = made.style or styles.find("travel poster")
            return self.root, {"title": "T", "lines": [{"say": "A goat walks along."}]}, 40.0
        made.make = make
        for tool, given, asked in (("make_short", {"topic": "a goat"}, "make a video with no words about a goat"), ("make_cartoon", {"idea": "a goat", "words": False}, "a goat please")):
            self.box.asked = asked
            with mock.patch("spedicus.agent.silent.Film", return_value=made):
                ok, text = self.box.run(tool, given)
            self.assertTrue(ok, text)
            self.assertIn("story without words", text)

    def test_the_styles_that_can_tell_it(self):
        can = [s for s in styles.ALL if styles.tells(s)]
        self.assertGreaterEqual(len(can), 9)
        for style in can:
            code = (STAGE / f"scheme_{style['id']}.js").read_text(encoding="utf-8")
            scene = re.search(r"tale: \{scene: '(\w+)'", code)[1]
            self.assertRegex(code, rf"(?m)^\s+'?{scene}'?\(q, t")
        self.assertIn(styles.next_one(self.box.home, tales=True), can)

    def test_the_melody_follows_the_story(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy is not here")
        voice = self.root / "v.wav"
        with wave.open(str(voice), "wb") as file:
            file.setnchannels(1), file.setsampwidth(2), file.setframerate(24000)
            file.writeframes((np.sin(np.arange(24000) / 24000 * 2 * np.pi * 300) * 9000).astype("<i2").tobytes())
        job = {"length": 9.0, "seed": "octopus", "mood": "", "own": "", "places": [], "lead": True, "score": [["curious", 0, 3.5], ["sad", 3.5, 6], ["upbeat", 6, 9]], "voice": [[str(voice), 7.5]], "cues": [["ding", 2, 1, 0]]}
        studio = sound_worker.Studio(np, job)
        self.assertEqual(sorted({bar for at, *_ in studio.tune() for bar in [at // 8]}), [0, 1, 2, 3])
        sound, levels = sound_worker.Studio(np, job).mix()
        self.assertEqual(sound.shape, (9 * 48000, 2))
        loud = [np.sqrt((sound[a * 48000:b * 48000] ** 2).mean()) for a, b in ((0, 3), (4, 6), (6, 7))]
        self.assertTrue(all(part > .02 for part in loud), loud)
        self.assertGreater(levels["voice"] - levels["music"], 5)  # The voice at the end is understood.


if __name__ == "__main__":
    unittest.main()
