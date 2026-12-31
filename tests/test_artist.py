import itertools
import json
import random
import re
import shutil
import unittest
from pathlib import Path
from unittest import mock

from spedicus.agent import artist, materials, styles
from spedicus.agent.loop import Agent
from tests.test_agent import Base, FakeModel

GOOD = {"a_choice": "", "b_idea": "a lighthouse knitted from wet wool with copper seams", "a_made_of": "wet wool, copper wire", "b_colors": ["dark navy", "petrol", "copper", "pale mustard", "cream"], "c_edges": "thick seams", "d_light": "soft glow of a lamp",
        "a_mark": "threads", "b_line": "seams", "c_light": "a halo of light", "d_surface": "linen", "e_form": "round shapes", "a_seen": "wool", "b_choice": "left", "a_hard": "nothing", "b_change": "stronger colors",
        "a_titles": ["Neon", "Pixar Wool", "Copper Lighthouse", "Wet Wool"], "b_note": "wet wool with copper seams in the light of a lamp"}


def answers(shape, words):
    """What a model says that fills in every form with these words."""
    return {k: words.get(k) or (v.get("enum") or [""])[0] for k, v in shape["properties"].items()}


class Paper:
    """A stage without a browser. Its pictures are the designs themselves."""

    def __init__(self, folder, breaks=0, sheets=True):
        self.folder, self.seen, self.breaks = Path(folder), [], breaks
        self.folder.mkdir(exist_ok=True)
        if sheets:
            self.sheet = self._sheet

    def __call__(self, designs):
        self.seen.append(designs)
        if self.breaks and len(self.seen) >= self.breaks:
            raise RuntimeError("no browser")
        out = []
        for d in designs:
            out.append([])
            for n in range(3):
                file = self.folder / f"{len(self.seen)}-{len(out)}-{n}.jpg"
                file.write_text(json.dumps([n, d]))
                out[-1].append(file)
        return out

    def _sheet(self, files, target, across=3, wide=300):
        Path(target).write_text(json.dumps([Path(f).read_text() for f in files]))
        return target


def look(pictures):
    """Measures the design in the picture as artist.guess does."""
    d = json.loads(Path(pictures["styled"][0]).read_text())[1]
    assert json.loads(Path(pictures["plain"][0]).read_text())[1] is None
    return artist.guess(d)


class ArtistTests(Base):
    def invent(self, ask=None, judge=None, wish="", about="", seed=1, look=look, **stage):
        self.told, self.stage = [], Paper(self.root / f"stage{seed}", **stage)
        self.box.tell = self.told.append
        return artist.invent(self.box, ask, judge, wish, about, self.stage, random.Random(seed), look)

    def page(self, entry):
        return (artist.sketchbook(self.box, entry) / "how-i-made-it.txt").read_text(encoding="utf-8")

    # Designs

    def test_any_design_becomes_a_whole_one(self):
        dice = random.Random(3)
        junk = [None, True, -4, 9.5, float("nan"), float("inf"), "", "flat", "wood", "#fff", "#12345", "#AABBCC", "red", [], ["#111111"], ["#fff", 7, None, "#000", "#f00", "#0f0", "#00f", "#ff0", "#0ff", "#f0f", "#888"], {}, "'; discard;", 1e300]
        for _ in range(600):
            d = artist.defaults({k: dice.choice(junk) for k in [*artist.DEFAULT, "more"] if dice.random() < .8})
            self.whole(d)
            self.whole(artist.readable(d))
            self.assertEqual(artist.defaults(d), d)
        for junk in (None, [], "x", 5):
            self.assertEqual(artist.defaults(junk), artist.DEFAULT)

    def whole(self, d):
        self.assertEqual(list(d), list(artist.DEFAULT))
        for key, value in d.items():
            if key in artist.CHOICES:
                self.assertIn(value, artist.CHOICES[key])
            elif key == "palette":
                self.assertTrue(3 <= len(value) <= 7 and len(set(value)) == len(value), value)
                self.assertEqual(value, sorted(value, key=lambda c: (artist.lab(c)[0], c)))
                self.assertTrue(all(re.fullmatch("#[0-9a-f]{6}", c) for c in value))
            elif isinstance(artist.DEFAULT[key], str):
                self.assertRegex(value, "^#[0-9a-f]{6}$")
            else:
                self.assertTrue(isinstance(value, float) and 0 <= value <= 1, (key, value))

    def test_the_dice_give_designs_that_differ_and_can_be_read(self):
        dice, seen = random.Random(5), []
        for _ in range(300):
            d = artist.mix(dice)
            self.whole(d)
            self.assertGreater(artist.lab(d["palette"][-1])[0] - artist.lab(d["palette"][0])[0], .4)
            self.assertGreater(abs(artist.lab(d["line_color"])[0] - artist.lab(d["ground"])[0]), .3)
            near = artist.mix(dice, d)
            self.whole(near)
            seen.append((artist.apart(d, near), artist.apart(d, artist.mix(dice))))
        self.assertLess(sum(a for a, _ in seen), .75 * sum(b for _, b in seen))  # A relative is nearer than a stranger.
        for key in artist.CHOICES:
            self.assertEqual({artist.mix(dice)[key] for _ in range(200)}, set(artist.CHOICES[key]), key)

    def test_the_known_styles_are_told_apart(self):
        self.assertEqual([*artist.KNOWN], [s["id"] for s in styles.ALL])  # Whoever adds a style says here what it looks like.
        for a, b in itertools.combinations(map(artist.defaults, artist.KNOWN.values()), 2):
            self.assertGreater(artist.apart(a, b), .2)
            self.assertAlmostEqual(artist.apart(a, b), artist.apart(b, a))
            self.assertLessEqual(artist.apart(a, b), 1)
            self.assertEqual(artist.apart(a, a), 0)

    def test_colors_have_numbers_and_names(self):
        for name, tone in materials.COLORS.items():
            self.assertRegex(tone, "^#[0-9a-f]{6}$")
            self.assertLess(artist.gap(tone, artist.color(*artist.polar(tone))), .02, name)
        self.assertEqual(artist.tones("mustard, a reddish one and #a1b2c3"), [materials.COLORS["mustard"], materials.COLORS["red"], "#a1b2c3"])
        self.assertGreater(artist.lab(artist.tones("pale blue")[0])[0], artist.lab(artist.tones("dark blue")[0])[0] + .2)

    # Words

    def drawn(self, text):
        return artist.drawn_from([(text, 3.)], random.Random(1))[0]

    def test_words_become_fields_that_fit(self):
        d = self.drawn("torn velvet with gold thread")
        self.assertEqual((d["surface"], d["line"], d["change"], d["border"], d["line_color"]), ("linen", "gold", "tear", "deckle", materials.COLORS["gold"]))
        self.assertTrue(any(artist.gap(c, materials.COLORS["gold"]) < .05 for c in d["palette"]))
        d = self.drawn("old bus tickets")
        self.assertEqual((d["surface"], d["change"], d["line"]), ("paper", "tear", "ink"))
        self.assertGreater(d["wear"], .4)
        d = self.drawn("a neon harbor at midnight")
        self.assertLess(artist.lab(d["ground"])[0], .4)
        self.assertEqual(self.drawn("teacup")["ground"], materials.COLORS["snow"])
        self.assertNotEqual(self.drawn("gorblax"), self.drawn("snizzle"))  # Words that nobody taught him give something as well,
        self.assertEqual(self.drawn("gorblax"), self.drawn("gorblax"))  # and the same each time.

    def test_the_table_knows_all_that_the_dice_can_say(self):
        for said in (*materials.STUFF, *materials.CRAFTS, *materials.WHERE, *materials.WHEN, *materials.MOODS):
            self.assertTrue(materials.hits(said), said)
            self.whole(self.drawn(said))
        for _, _, does in materials.ENTRIES:
            for key, value in does.items():
                if key in artist.CHOICES:
                    self.assertIn(value, artist.CHOICES[key])
                elif key == "font":
                    self.assertTrue(any(s["id"] == value and "font" in s for s in styles.ALL), value)
                elif key in ("ground", "line_color"):
                    self.assertIn(value, materials.COLORS)
                else:
                    self.assertIn(key, [*artist.NUMBERS, "night", "day"])

    def test_the_wish_is_found_in_what_the_user_says(self):
        for said, wish, about in (("Make a new art style", "", ""), ("invent a style like old bus tickets", "old bus tickets", ""), ("Can you come up with your own art style, something with rust and moss?", "rust and moss", ""), ("old bus tickets", "old bus tickets", ""),
                                  ("make a new art style for a story about a fox who steals a clock", "", "a fox who steals a clock"), ("make a video about bees in a new art style of your own", "", "bees"), ("a frozen lake style", "frozen lake", ""),
                                  ("make a cartoon about a dog with a new art style like wool", "wool", "a dog"), ("Invent an art style and make a video about volcanoes in it", "", "volcanoes"), ("create your own style please, something cozy", "cozy", ""), ("surprise me", "", "")):
            self.assertEqual(artist.wish_of(said), (wish, about), said)

    def test_he_copies_nobody(self):
        for said, left in (("a style in the style of Pablo Picasso", "a style"), ("a style like Studio Ghibli", "a style"), ("Make a new style inspired by Van Gogh and wool", "Make a new style like wool"), ("a style by Jane Somebody", "a style")):
            self.assertEqual(artist.without_names(said), (left, True))
        for said in ("a style like Old Maps", "a frozen lake", "a potter's workshop", "like an apple orchard"):
            self.assertEqual(artist.without_names(said), (said, False))
        entry = self.invent(wish="a style like Disney")
        self.assertNotIn("isney", json.dumps(entry) + self.page(entry))
        self.assertIn("I do not copy that", self.page(entry))

    def test_titles_are_checked(self):
        for bad in ("Neon", "neon style", "Disney Magic", "The way the light falls on it", "Mary's Coat", "12", "", None, "paper", "Untitled", "a <b>", "x" * 40, "Van Gogh Night"):
            self.assertEqual(artist.good_title(bad, ["neon", "neon sign"]), "", bad)
        for said, title in (("\"tin and tide\"", "Tin and Tide"), ("Moonlit Velvet Style", "Moonlit Velvet"), ("RUSTY HARBOR", "Rusty Harbor"), ("Baker's Moon", "Baker's Moon")):
            self.assertEqual(artist.good_title(said), title)

    # The whole way

    def check(self, entry):
        self.whole(entry["design"])
        self.assertRegex(entry["id"], "^own-[0-9a-f]{6}$")
        self.assertTrue(1 <= len(entry["title"].split()) <= 4 and entry["note"] and entry["own"] and entry["tool"] == "make_short")
        self.assertTrue((styles.FONTS / entry["font"]).is_file())
        self.assertGreater(artist.lab(entry["fill"])[0] - artist.lab(entry["line"])[0], .4)
        self.assertGreaterEqual(min(artist.apart(entry["design"], artist.defaults(k)) for k in artist.KNOWN.values()), artist.NEAR * .75)
        self.assertNotIn(entry["title"].lower(), {n for s in styles.ALL for n in styles.names(s)})

    def test_a_model_that_answers_well_is_heard(self):
        asked = []
        entry = self.invent(lambda role, request, shape, **more: asked.append(request) or answers(shape, GOOD), lambda picture, question, shape: asked.append(question) or answers(shape, GOOD))
        self.check(entry)
        self.assertEqual((entry["title"], entry["note"], entry["idea"]), ("Copper Lighthouse", GOOD["b_note"], GOOD["b_idea"]))  # Neon is taken, and the other one a brand.
        self.assertTrue(any(artist.gap(c, materials.COLORS["copper"]) < .12 for c in entry["design"]["palette"]))
        self.assertGreaterEqual(entry["tries"], 5)
        page = self.page(entry)
        for said in ("My idea: a lighthouse", "Four rough tries:", "Round 1", "What I wish: stronger colors", "How it is painted now"):
            self.assertIn(said, page)
        self.assertTrue((artist.sketchbook(self.box, entry) / "1-rough-tries.jpg").is_file())
        self.assertTrue(artist.Shelf(self.box.home).picture(entry).is_file())
        self.assertTrue((artist.sketchbook(self.box, entry) / "final.jpg").is_file())
        self.assertEqual(artist.Shelf(self.box.home).all(), [entry])
        self.assertTrue(all(re.match(r"[1-4]\. ", t) for t in self.told))
        self.assertLessEqual(len(asked), 21)  # Each look takes a small computer many seconds.

    def test_the_four_rough_tries_differ_strongly(self):
        for seed, wish in enumerate(("old bus tickets", "torn velvet with gold thread", "moth wings", "gorblax", "")):
            self.invent(wish=wish, seed=seed)
            first = self.stage.seen[0][1:]
            self.assertEqual((self.stage.seen[0][0], len(first)), (None, 4))
            for a, b in itertools.combinations(first, 2):
                self.assertGreater(artist.apart(a, b), artist.NEAR * .9)
            self.assertGreaterEqual(len({d["mark"] for d in first}), 3)

    def test_it_only_gets_better(self):
        for seed in range(12):
            entry = self.invent(seed=seed)
            tried = [d for round_ in self.stage.seen for d in round_ if d]
            self.assertIn(entry["design"], tried)
            self.assertGreaterEqual(artist.score(artist.guess(entry["design"])), artist.score(artist.guess(self.stage.seen[0][1])) - .15)
            self.check(entry)

    def test_a_model_that_answers_badly_or_not_at_all_does_not_stop_him(self):
        def breaks(*args, **more):
            raise RuntimeError("The model did not give a usable answer.")
        bad = {"a_choice": 7, "b_idea": "in the style of Walt Disney", "a_made_of": None, "b_colors": "red", "c_edges": [], "d_light": {}, "a_mark": "laser", "a_titles": [None, "", "Lego", {}], "b_note": "I am a note.\nReally! <script>", "b_choice": "both", "a_hard": 3, "b_change": "x"}
        for seed, (ask, judge) in enumerate([(None, None), (breaks, breaks), (lambda *a, **m: bad, lambda *a: bad), (lambda *a, **m: "x", lambda *a: {"yes": True}), (lambda *a, **m: {}, lambda *a: None)]):
            entry = self.invent(ask, judge, about="a baker and a dragon", seed=seed)
            self.check(entry)
            self.assertNotIn("isney", json.dumps(entry))
            self.assertNotIn("script", json.dumps(entry))
        self.assertEqual(len(artist.Shelf(self.box.home).all()), 5)

    def test_a_model_that_is_gone_is_not_asked_forever_and_blind_eyes_only_once(self):
        asked, seen = [], []

        def gone(*args, **more):
            asked.append(1)
            raise RuntimeError("gone")
        self.invent(gone, lambda *a: seen.append(1) or {"yes": True})
        self.assertEqual((len(asked), len(seen)), (3, 1))  # Twice, and once more for the title.

    def test_without_a_stage_that_works_there_is_a_style_all_the_same(self):
        for breaks in (1, 2):
            entry = self.invent(breaks=breaks, seed=breaks)
            self.check(entry)
            self.assertIn("The drawing did not work: no browser", self.page(entry))
            self.assertEqual(entry["tries"], 4 * (breaks - 1))
        self.check(self.invent(sheets=False, seed=3))
        self.check(self.invent(look=mock.Mock(side_effect=ValueError), seed=4))

    def test_stop_works_everywhere_and_leaves_nothing_behind(self):
        for at in range(1, 13):
            self.box.stopping.clear()
            count = itertools.count(1)

            def step(value):
                if next(count) == at:
                    self.box.stopping.set()
                return value
            with self.assertRaisesRegex(RuntimeError, "Stopped by the user"):
                self.invent(lambda role, request, shape, **more: step(answers(shape, GOOD)), lambda picture, question, shape: step(answers(shape, GOOD)), look=lambda p: step(look(p)), seed=at)
            self.assertEqual(artist.Shelf(self.box.home).all(), [])
            self.assertFalse((self.box.folder / "own styles").exists())

    def test_he_stops_trying_when_it_takes_too_long(self):
        with mock.patch.object(artist, "PATIENCE", 0):
            entry = self.invent()
        self.check(entry)
        self.assertIn("long enough", self.page(entry))
        self.assertEqual(entry["tries"], 4)

    def test_a_change_that_makes_it_worse_is_taken_back(self):
        first = []

        def harsh(pictures):  # Everything after the rough tries is worse.
            first.append(1)
            return {"legible": .8 if len(first) <= 4 else .2, "color": .5, "calm": .5, "like": [], "faults": ["The people are hard to see."]}
        entry = self.invent(look=harsh)
        self.assertIn(entry["design"], self.stage.seen[0])
        self.assertIn("I took it back", self.page(entry))

    def test_the_faults_of_the_critic_are_understood(self):
        for said, kind in (("The people are hard to see in front of the place.", "actors"), ("It is too dark.", "dark"), ("clash: Too many loud colors fight with each other.", "clash"), ("text: The words of the film can hardly be read on it.", "text"), ("The eyes can hardly be seen.", "face"), ("The picture is restless.", "busy"), ("The colors are dull.", "dull"), ("It looks too much like Neon sign.", "copy"), ("It looks washed out.", "pale")):
            self.assertEqual(artist.faults({"faults": [said], "legible": .9, "color": .9, "calm": .9}), [kind], said)
        self.assertEqual(artist.faults({"legible": float("nan"), "color": None, "like": "x", "faults": None}), [])
        base = artist.defaults({})
        for kind, cures in artist.CURES.items():
            for words, change in cures:
                self.whole(artist.readable({**base, **change(base)}))

    def test_the_agent_can_ask_with_its_own_forms(self):
        model = FakeModel([{"content": json.dumps(GOOD)}])
        agent = Agent(model, self.box)
        entry = self.invent(agent._fill_in, agent._judge)
        self.check(entry)
        self.assertEqual(entry["title"], "Copper Lighthouse")

    def test_private_work_is_not_put_on_the_shelf(self):
        self.box.start_private()
        entry = self.invent()
        self.check(entry)
        self.assertFalse((self.box.home / "own-styles.json").exists() or (self.box.home / "own-styles").exists())
        self.box.end_private()

    # The shelf

    def test_the_shelf_keeps_finds_rates_and_removes(self):
        shelf, one, two = artist.Shelf(self.box.home), self.invent(seed=1), self.invent(seed=2)
        self.assertGreaterEqual(artist.apart(one["design"], two["design"]), artist.NEAR * .75)
        self.assertEqual([e["title"] for e in shelf.all()], [one["title"], two["title"]])
        self.assertEqual(shelf.find(one["title"].upper()), one)
        self.assertIsNone(shelf.find("nothing"))
        self.assertIs(shelf.rate(one["title"], True)["liked"], True)
        self.assertIs(shelf.find(one["title"])["liked"], True)
        with self.assertRaises(ValueError):
            shelf.save({**one, "id": "own-000000"})
        with self.assertRaises(ValueError):
            shelf.save({"title": "x"})
        keep = shelf.picture(two)
        self.assertEqual(shelf.remove(one["title"])["id"], one["id"])
        self.assertFalse(shelf.picture(one).exists())
        self.assertTrue(keep.exists())
        shutil.rmtree(keep.parent)
        self.assertEqual(shelf.remove(two["title"])["id"], two["id"])  # A picture that is missing is no error.
        self.assertIsNone(shelf.remove(two["title"]))
        self.assertEqual(shelf.all(), [])

    def test_a_damaged_shelf_is_put_aside_and_not_lost(self):
        shelf = artist.Shelf(self.box.home)
        for text in ("{", "5", "[1, null, {\"id\": \"own-1\"}]", "[" * 90000):
            shelf.file.write_text(text)
            self.assertEqual(shelf.all(), [])
        entry = self.invent()
        self.assertEqual(shelf.all(), [entry])
        self.assertTrue(shelf.file.with_name("own-styles.broken.json").is_file())
        shelf.file.write_text(json.dumps([entry, entry, {**entry, "id": "../../x"}, {**entry, "id": "own-abcdef", "title": "Other", "font": "../evil.ttf", "design": {"mark": "x"}, "liked": "yes", "fill": "red"}]))
        self.assertEqual([e["title"] for e in shelf.all()], [entry["title"], "Other"])
        self.assertTrue((styles.FONTS / shelf.find("Other")["font"]).is_file())

    def test_he_learns_the_taste_of_the_owner_but_keeps_surprising(self):
        shelf, entry = artist.Shelf(self.box.home), self.invent()
        self.assertEqual(shelf.taste(), {})
        liked = {**entry["design"], "mark": "rings"}
        for n in range(6):
            shelf.save({**entry, "id": f"own-00000{n}", "title": f"Ring {'abcdef'[n]}", "design": liked, "liked": True})
            shelf.save({**entry, "id": f"own-10000{n}", "title": f"Brick {'abcdef'[n]}", "design": {**liked, "mark": "bricks", "line": "glow"}, "liked": False})
        dice, taste = random.Random(1), shelf.taste()
        thrown = [artist.mix(dice, None, taste)["mark"] for _ in range(1200)]
        self.assertGreater(thrown.count("rings"), 1.7 * thrown.count("tiles"))
        self.assertLess(thrown.count("bricks"), .8 * thrown.count("tiles"))
        self.assertEqual(set(thrown), set(artist.CHOICES["mark"]))
        self.assertLess(thrown.count("rings"), 400)

    # The stage

    def test_the_stage_gets_a_job_in_which_all_tries_are_drawn_alike(self):
        stage, d = artist.Stage(self.box, self.root, "addon", "ffmpeg"), artist.defaults({})
        jobs = []

        def work(addon, name, file, program, out, **more):
            jobs.append(json.loads(Path(file).read_text()))
            for n in jobs[-1]["stills"]:
                (Path(out) / f"still-{n}.jpg").write_bytes(b"x")
        with mock.patch.object(artist.addons, "work", work):
            plain, one = stage([None, d])
            self.assertEqual(stage([d, None, d]), [one, plain, one])
        self.assertEqual(len(jobs), 2)  # Nothing is drawn twice.
        self.assertEqual([{**s, "look": 0} for s in jobs[0]["shots"]], [{**s, "look": 0} for s in jobs[1]["shots"]])  # The same people at the same time, so that nothing but the style is different.
        self.assertEqual([[s.get("look") for s in j["shots"]] for j in jobs], [[None] * 3, ["own-000000"] * 3])
        self.assertEqual([j["own"] for j in jobs], [{}, {"own-000000": d}])
        self.assertEqual([p.name for p in one], [f"still-{n}.jpg" for n in jobs[1]["stills"]])
        self.assertNotEqual(plain[0], one[0])

    def test_he_borrows_from_his_other_tries_what_the_idea_leaves_open(self):
        one = artist.defaults({"mark": "scales", "light": "flat", "line": "seam", "border": "none", "surface": "stone", "palette": ["#101820", "#7a1fa2", "#18c0a0", "#ffd0e8"], "ground": "#d8f0c0"})  # Like nothing that he knows.
        two = artist.defaults({**one, "mark": "dots", "light": "relief", "depth": .8, "border": "arch", "line": "none"})
        him = artist.Artist(self.box, None, None, None, random.Random(1), None)
        him.others, him.fixed = [(3, (two, None, {"legible": .8, "color": .8, "calm": .8, "faults": []}))], {"mark"}
        found = him.loans(one, [])
        self.assertEqual({w for w, _ in found}, {"borrowed the light of try 3", "borrowed the frame of try 3"})  # The marks are what the idea is about, and that there is no line is nothing to borrow.
        lit = dict(found)["borrowed the light of try 3"]
        self.assertEqual((lit["light"], lit["mark"], lit["line"]), ("relief", "scales", "seam"))
        self.assertEqual([w for w, _ in him.loans(one, ["borrowed the light of try 3"])], ["borrowed the frame of try 3"])
        him.others[0][1][2]["faults"] = ["busy: Too much is going on."]
        self.assertEqual(him.loans(one, []), [])


if __name__ == "__main__":
    unittest.main()
