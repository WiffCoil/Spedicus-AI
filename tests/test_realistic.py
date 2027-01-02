import base64
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

from spedicus.agent import addons, cartoon, folk, puppets, realistic, shorts
from tests.test_agent import Base

STAGE = Path(cartoon.__file__).with_name("stage")


class RealisticTests(Base):
    def film(self, seen, paints=True):
        """A cartoon whose picture model paints a file that says how often it was asked."""
        def make(box, name, says, to, back=None, look=None):
            self.painted.append(says)
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(b"picture %d" % len(self.painted))
            look.write_bytes(b"look")
            return True
        self.painted, temp = [], self.root / "temp"
        temp.mkdir(exist_ok=True)
        patch = mock.patch.object(realistic, "make", make)
        patch.start()
        self.addCleanup(patch.stop)
        film = cartoon.Cartoon(self.box, lambda *a, **k: {"yes": False, "a_says": ""}, lambda data, question, shape: {"a_parts": "", "b_name": seen, "b_choice": "none of them"}, temp)
        film.book, film.drawn, film.can_paint = cartoon.Sketchbook(self.box.home), {}, paints
        film.draw_sheets = lambda drawings: [b"picture"] * len(drawings)
        return film

    def test_everything_that_can_be_drawn_has_a_realistic_picture(self):
        for file in ("things.json", "sketchbook.json"):
            names = json.loads((STAGE / file).read_text(encoding="utf-8"))
            self.assertEqual([n for n in names if not realistic.find(n, loose=False)], [], file)
        for picture in realistic.READY.glob("*.webp"):
            self.assertEqual((picture.read_bytes()[:4], picture.read_bytes()[8:12]), (b"RIFF", b"WEBP"), picture.name)
            self.assertLess(picture.stat().st_size, 200_000, picture.name)

    def test_names_lead_to_pictures(self):
        self.assertEqual(realistic.find("Phones").stem, "mobile_phone")
        self.assertEqual(realistic.find("hungry otter").stem, "otter")
        self.assertIsNone(realistic.find("hungry otter", loose=False))
        self.assertIsNone(realistic.find("quillfeather"))
        self.assertIsNone(realistic.find(""))
        self.assertTrue(realistic.art(realistic.find("otter"))["art"].startswith("data:image/webp;base64,"))

    def test_the_main_things_are_painted_anew_and_the_others_are_ready(self):
        film = self.film("otter")
        art, known = film.draw_thing("otter", "with a red hat", True)
        self.assertEqual((art["real"], known, len(self.painted)), (True, True, 1))
        self.assertIn("red hat", self.painted[0])
        self.assertNotEqual(art, realistic.art(realistic.find("otter")))
        self.assertIsNone(realistic.chosen("otter", self.box.home))  # For this film only: the next one gets another otter.
        self.assertFalse(realistic.kept("otter", self.box.home).exists())
        film.fresh = 0
        self.assertEqual(film.draw_thing("octopus", "", True)[0], realistic.art(realistic.find("octopus")))
        self.assertEqual(len(self.painted), 1)

    def test_the_look_that_the_user_chose_is_never_painted_over(self):
        film, mine = self.film("otter"), self.root / "mine.webp"
        mine.write_bytes(b"my otter")
        realistic.keep("otter", self.box.home, mine, "one blue otter", wished=True)
        self.assertEqual(film.draw_thing("otter", "with a red hat", True), (realistic.art(realistic.chosen("otter", self.box.home)), True))
        self.assertEqual(self.painted, [])

    def test_nothing_is_to_look_like_a_photo(self):
        self.assertIn("not photorealistic", realistic.PROMPT)
        self.assertEqual(realistic.REAL.sub("", "one photorealistic loaf of bread"), "one loaf of bread")

    def test_a_teddy_bear_is_a_toy_and_no_animal(self):
        self.assertEqual({realistic.find(n).stem for n in ("teddy bear", "teddy", "stuffed animal")}, {"teddy_bear"})
        self.assertEqual(realistic.find("grizzly").stem, "bear")

    def test_things_have_thick_lines_only_beside_people_with_thick_lines(self):
        file = realistic.find("bread")
        self.assertEqual((realistic.art(file)["real"], realistic.art(file, lines=True)["real"]), (True, False))

    def test_what_is_not_there_is_painted_once(self):
        film = self.film("aardvark")
        art, known = film.draw_thing("aardvark", "grey, long ears", True)
        self.assertTrue(known)
        self.assertEqual(base64.b64decode(art["art"].split(",")[1]), b"picture 1")
        self.assertEqual(self.painted, ["one aardvark (grey, long ears), its whole body, looking at the camera"])
        self.assertEqual(film.draw_thing("aardvark", "", True), (art, True))
        self.assertEqual(len(self.painted), 1)

    def test_a_picture_that_nobody_can_name_is_not_kept(self):
        film = self.film("suitcase")
        art, known = film.draw_thing("aardvark", "", True)
        self.assertEqual((art["real"], known, len(self.painted)), (True, False, cartoon.TRIES))
        self.assertFalse(realistic.kept("aardvark", self.box.home).exists())

    def test_without_the_picture_model_the_plain_thing_is_shown(self):
        self.assertEqual(self.film("", paints=False).draw_thing("hungry otter", "", True), (realistic.art(realistic.find("otter")), True))
        with mock.patch.object(addons, "get", side_effect=addons.AddonError("not installed")):
            self.assertFalse(realistic.can_paint(self.box))

    def test_the_background_is_taken_away(self):
        tools = next(iter((Path.home() / ".spedicus" / "addons").glob("scenes-*")), None)
        if tools and str(tools) not in sys.path:
            sys.path.append(str(tools))
            self.addCleanup(sys.path.remove, str(tools))
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed.")
        from spedicus.agent import picture_worker
        for back, color in (("blue", (20, 40, 220)), ("green", (30, 200, 40))):
            picture = Image.new("RGB", (400, 400), color)
            picture.paste((150, 100, 60), (100, 50, 300, 350))
            picture.save(self.root / "in.png")
            job = {"file": str(self.root / "in.png"), "to": str(self.root / "out.webp"), "back": back, "look": str(self.root / "look.jpg")}
            self.assertAlmostEqual(picture_worker.cutting(job)["left"], 0.375, delta=0.03)
            made = Image.open(self.root / "out.webp").convert("RGBA")
            self.assertEqual(made.size, (200, 300))
            self.assertGreater(made.getpixel((100, 150))[3], 250)
        Image.new("RGB", (400, 400), (90, 90, 90)).save(self.root / "in.png")  # No plain background at all.
        self.assertEqual(picture_worker.cutting(job)["left"], 1)

class FolkTests(Base):
    MADE = {"a_name": "The Dentist", "age": "adult", "build": "slim", "cut": "bob", "wear": "coat", "hat": "none", "extra": "mask", "extra_too": "none",
            "skin": "brown", "hair": "black", "top": "white", "second_color": "teal", "legs": "blue", "shoes": "white"}
    LINES = [{"say": "You visit the dentist.", "who": "narrator"}, {"say": "A pirate waits there too.", "who": "narrator"}]

    def film(self, *answers):
        answers = list(answers)
        film = cartoon.Cartoon(self.box, lambda role, text, shape, **k: {"a_clothes": "a white coat."} if "a_clothes" in shape["properties"] else answers.pop(0), lambda *a: {}, self.root)
        film.folk = folk.Folk(self.box.home)
        return film

    def test_a_new_person_is_put_together_and_stays_the_same(self):
        self.assertEqual(folk.cast(self.film({"people": [self.MADE, {**self.MADE, "a_name": "Judge"}]}), self.LINES, cartoon.PEOPLE), ["pirate", "dentist"])  # No judge in the story.
        look = folk.Folk(self.box.home).own["dentist"]
        self.assertEqual((look["wear"], look["extras"], look["skin"], "hat" in look), ("coat", ["mask"], folk.SKINS["brown"], False))
        folk.cast(self.film({"people": [{**self.MADE, "wear": "suit"}]}), self.LINES, cartoon.PEOPLE)
        self.assertEqual(folk.Folk(self.box.home).own["dentist"], look)

    def test_what_was_chosen_can_be_read_back(self):
        made = {k: v for k, v in self.MADE.items() if k != "a_name"}
        self.assertEqual(folk.named(folk.look_of(made)), made)
        self.assertEqual({k: folk.named(puppets.looks()["mom"])[k] for k in ("cut", "wear", "extra")}, {"cut": "long", "wear": "dress", "extra": "lash"})

    def test_a_new_person_is_painted_once_and_kept(self):
        film, made = self.film(), []
        film.folk.keep("dentist", folk.look_of(self.MADE))

        def make(box, name, look, to, tell=None, raw=None, critic=None):
            made.append(name)
            to.mkdir()
            (to / "puppet.json").write_text("{}"), (to / "body.webp").write_bytes(b"x")
            return True
        shots = [{"who": "dentist"}, {"who": "nobody"}, {"who": "dentist"}]
        with mock.patch.object(puppets, "make", make), mock.patch.object(realistic, "can_paint", lambda box: True):
            self.assertEqual(list(film.puppets(shots)["dentist"]["pictures"]), ["body"])
            film.puppets(shots)
        self.assertEqual(made, ["dentist"])
        film.toon = True
        self.assertEqual(film.puppets(shots), {})

    def test_a_look_can_be_changed(self):
        film = self.film({**self.MADE, "hair": "pink"})
        folk.change(film, "mom", "pink hair")
        self.assertEqual(folk.Folk(self.box.home).own["mom"]["hair"], folk.HAIRS["pink"])

    def test_the_words_are_the_same_on_both_sides(self):
        said = (STAGE / "people.js").read_text(encoding="utf-8").split("const WHO")[0]
        for word in [w for words in folk.WORDS.values() for w in words if w != "none"] + folk.EXTRAS[1:]:
            self.assertRegex(said, rf"\b{word}\b")
        self.assertLessEqual({"you", "mom", "dad", "grandma", "kid", "friend", "boss", "farmer", "worker", "scientist", "cook", "king"}, set(folk.ready()))

    def test_a_bad_try_leads_to_better_words_which_are_remembered(self):
        words, seen = [], ["suitcase", "aardvark"]
        def make(box, name, says, to, back=None, look=None):
            words.append(says)
            to.write_bytes(b"picture"), look.write_bytes(b"look")
            return True
        film = self.film({"yes": False}, {"a_says": "a fat brown aardvark with two long white tusks."})
        film.name_it = lambda picture: seen.pop(0)
        with mock.patch.object(realistic, "make", make):
            self.assertEqual(film.paint_thing("aardvark", "one aardvark"), realistic.kept("aardvark", self.box.home))
        self.assertEqual(words, ["one aardvark", "a fat brown aardvark with two long white tusks"])
        self.assertEqual(realistic.noted("aardvark", self.box.home), words[1])

    def test_a_changed_thing_is_found_under_all_its_names(self):
        realistic.keep("mobile phone", self.box.home, self.picture(), "a pink phone")
        for name in ("phone", "phones", "mobile phone"):
            self.assertEqual(realistic.find(name, self.box.home), realistic.kept("mobile phone", self.box.home), name)
        realistic.keep("otter", self.box.home, self.picture(), "a fluffy otter")
        self.assertEqual(realistic.find("hungry otter", self.box.home), realistic.kept("otter", self.box.home))

    def picture(self):
        file = self.root / "picture.webp"
        file.write_bytes(b"picture")
        return file

    def test_one_change_leaves_the_skin_as_it_is(self):
        self.assertEqual(folk.named(puppets.looks()["dad"])["skin"], "light")

    def test_nothing_of_this_can_ruin_a_film(self):
        film = self.film({"people": [{"age": "old"}]})
        film.people = list(cartoon.PEOPLE)
        film.gather(self.LINES)  # An answer without a name.
        self.assertEqual(film.people, list(cartoon.PEOPLE))
        for error in (OSError("full"), ValueError("no answer"), addons.AddonError("broken")):
            with mock.patch.object(realistic, "make", side_effect=error):
                self.assertIsNone(film.paint_thing("aardvark", "one aardvark"))
        with mock.patch.object(addons, "get", side_effect=FileNotFoundError("sd-cli.exe")):
            self.assertFalse(realistic.can_paint(self.box))
        (self.box.home / "real").mkdir(parents=True, exist_ok=True)
        (self.box.home / "real" / "notes.json").write_text("[]")
        self.assertEqual(realistic.noted("aardvark", self.box.home), "")

    def test_a_half_saved_person_is_painted_again(self):
        film, own = self.film(), self.box.home / "folk" / "dentist"
        film.folk.keep("dentist", folk.look_of(self.MADE))
        own.mkdir(parents=True)
        (own / "body.webp").write_bytes(b"old")

        def make(box, name, look, to, tell=None, raw=None, critic=None):
            to.mkdir()
            (to / "puppet.json").write_text("{}")
            return True
        with mock.patch.object(puppets, "make", make), mock.patch.object(realistic, "can_paint", lambda box: True):
            self.assertEqual(film.puppet("dentist"), own)
        self.assertEqual([p.name for p in own.iterdir()], ["puppet.json"])

    def test_he_learns_from_looking_at_his_people(self):
        film = self.film()
        said, asked = {"clothes": "a red jacket", "head": "black hair"}, []
        film.judge = lambda picture, question, shape: asked.append(question) or next(looks)
        looks = iter([{"a_color_of_the_top": "blue"}, {"a_color_of_the_top": "red"}, {}])
        look_at = folk.critic(film, "pirate")
        self.assertEqual(look_at("body", b"picture", said), {"clothes": "color of the top: red. a red jacket"})
        self.assertNotIn("pirate", asked[0])  # Whoever looks is not told what it should be.
        self.assertIsNone(look_at("body", b"picture", said))
        self.assertIsNone(look_at("body", b"picture", said))  # A model without eyes.
        self.assertEqual(folk.lessons(self.box.home), ["Say plainly and early what the color of the top is like. The painter got it wrong on the pirate."])
        self.assertIn("color of the top", folk.advice(film))  # It helps with the next person.
        folk.learn(self.box.home, "say plainly and early what the color of the top is like. The painter got it wrong on the pirate.")
        for n in range(20):
            folk.learn(self.box.home, f"Lesson {n}")
        self.assertEqual((len(folk.lessons(self.box.home)), folk.lessons(self.box.home)[-1]), (folk.LEARNED, "Lesson 19"))
        (self.box.home / "folk" / "lessons.json").write_text("broken")
        self.assertEqual(folk.lessons(self.box.home), [])

    def test_only_what_the_wish_is_about_changes(self):
        self.assertEqual([folk.concerns(w) for w in ("give her pink hair", "a red jacket", "make him older", "a green hat and green shoes")], [{"head"}, {"body"}, {"head", "body"}, {"head", "body"}])
        mom, film = puppets.looks()["mom"], self.film({k: v for k, v in {**self.MADE, "hair": "pink"}.items() if k != "a_name"})
        film.folk = folk.Folk(self.box.home)
        self.assertEqual(folk.change(film, "mom", "give her pink hair"), {"head"})
        look = film.folk.own["mom"]
        self.assertEqual(look["hair"], folk.HAIRS["pink"])
        self.assertEqual({k: look.get(k) for k in ("wear", "top", "legs", "shoe", "skin", "age")}, {k: mom.get(k) for k in ("wear", "top", "legs", "shoe", "skin", "age")})
        self.assertNotIn("clothes", look)
        self.assertEqual([realistic.heard(say) for say in ("A giant mushroom grows out of the smoke.", "So you hand the otter a train ticket.", "You watch it ring.")], [["mushroom"], ["otter"], []])
        self.assertEqual([realistic.heard(say) for say in ("She runs through the snow with a lantern.", "He blows the dust off the harp.")], [["lantern"], ["harp"]])
        film = self.film({k: v for k, v in self.MADE.items() if k != "a_name"})
        film.folk = folk.Folk(self.box.home)
        self.assertEqual(folk.change(film, "dad", "give him a red leather jacket"), {"body"})
        self.assertEqual(film.folk.own["dad"]["clothes"], "a red leather jacket. a white coat")

    def test_a_look_that_fails_leaves_the_old_one(self):
        film = self.film({k: v for k, v in self.MADE.items() if k != "a_name"})
        with mock.patch.object(puppets, "before", return_value=("there", {})), mock.patch.object(realistic, "can_paint", return_value=True), mock.patch.object(film, "puppet", return_value=None):
            with self.assertRaises(shorts.ShortError):
                film.change_look("mom", "pink hair")
        self.assertEqual(folk.Folk(self.box.home).own, {})

    def test_an_animal_does_not_become_a_person(self):
        made = lambda name: {**self.MADE, "a_name": name}
        film = self.film({"people": [made("the otter"), made("sneaky otter"), made("blob"), made("dentist")]})
        film.folk, film.drawn = folk.Folk(self.box.home), {"giant blob": []}
        lines = [{"say": "The sneaky otter and the blob bite the dentist.", "who": "narrator"}]
        self.assertEqual(folk.cast(film, lines, ["you", "nobody"]), ["dentist"])
        self.assertEqual(list(film.folk.own), ["dentist"])

    def test_stuff_does_not_become_a_person(self):
        for name, said, stuff in (("starch", "Starch holds the water tight.\nNow it grabs its neighbor.", True), ("starch", "The starch molecules hold hands.", True), ("yeast", "The dough is full of yeast.", True),
                                  ("baker", "A tired baker opens the oven.\nThe baker sighs.", False), ("pirate", "A pirate waits there too.", False), ("napoleon", "Then Napoleon marched home.", False),
                                  ("grandma", "Grandma calls you.", False), ("king", "Everybody fears king Henry.", False), ("security guard", "Your grumpy security guard sleeps.", False)):
            self.assertEqual(folk.matter(name, said), stuff, name)
        film = self.film({"people": [{**self.MADE, "a_name": "the starch"}, self.MADE]})
        lines = [{"say": "Starch holds the water, says the dentist.", "who": "narrator"}]
        self.assertEqual(folk.cast(film, lines, ["you", "nobody"]), ["dentist"])
        self.assertEqual(list(film.folk.own), ["dentist"])

    def test_he_reads_what_a_head_should_look_like(self):
        self.assertEqual(folk.noted("A black baseball cap worn backwards, long wet black hair, a short dark beard and no glasses", "head"),
                         {"hat": True, "kind of hat": "cap", "peak of the hat": "at the back", "hair color": "black", "hair length": "long", "beard": True, "glasses": False})
        self.assertEqual(folk.noted("bald, with a white mustache", "head"), {"hair color": "bald", "hair length": "bald", "mustache": True})
        self.assertEqual(folk.noted("a red jacket over blue jeans", "clothes"), {"color of the top": "red", "color of the lower part": "blue", "lower part": "trousers"})
        self.assertTrue(folk.differs("peak of the hat", "at the back", "in front"))
        self.assertFalse(folk.differs("hair color", "black", "dark gray"))
        self.assertFalse(folk.differs("beard", None, True))

    def test_a_new_person_can_be_asked_for(self):
        film = self.film({"yes": True}, {k: v for k, v in self.MADE.items() if k != "a_name"})
        with mock.patch.object(film, "stage"), mock.patch.object(film, "puppets", return_value={"dentist": {}}):
            self.assertIn("dentist looks like this", film.change_look("the dentist", "a friendly one")[0])
        self.assertEqual(folk.Folk(self.box.home).own["dentist"]["clothes"], "a white coat")

    def test_a_private_chat_leaves_nothing(self):
        film = self.film({"people": [self.MADE]})
        film.box.private, film.people = True, list(cartoon.PEOPLE)
        self.addCleanup(setattr, film.box, "private", False)
        film.temp = self.root / "gone"
        film.temp.mkdir()
        film.gather(self.LINES)
        self.assertIn("dentist", film.people)
        self.assertFalse((self.box.home / "people.json").exists())


if __name__ == "__main__":
    unittest.main()
