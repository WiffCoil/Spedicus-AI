"""The animals and creatures that stage/wild.js, wild_more.js and wild_rare.js paint: a picture, eyes and a name for each, and the stage shows the picture and not the solid animal."""
import json
import re
import unittest
from pathlib import Path

from spedicus.agent import art, explain, realistic, schemes, silent

STAGE = Path(silent.__file__).with_name("stage")

FROM_THE_SIDE = {"fish", "goldfish", "tropical fish", "shark", "whale", "dolphin", "piranha", "anglerfish", "chameleon", "orca", "narwhal", "beluga", "swordfish", "salmon", "clownfish", "nautilus"}  # One eye is seen.


class Wild(unittest.TestCase):
    def setUp(self):
        self.eyes = json.loads((STAGE / "wild_eyes.json").read_text(encoding="utf-8"))
        self.code = "\n".join((STAGE / file).read_text(encoding="utf-8") for file in ("wild.js", "wild_more.js", "wild_rare.js"))

    def test_every_animal_that_is_painted_has_its_picture_and_its_eyes(self):
        painted = {name.replace("_", " ") for name in re.findall(r"^    (\w+)\(\) \{", self.code, re.M)}
        self.assertEqual(painted, set(self.eyes))
        self.assertGreater(len(painted), 130)
        for name in painted:
            self.assertTrue((STAGE / "real" / f"{name.replace(' ', '_')}.webp").is_file(), name)
            self.assertEqual(realistic.find(name, loose=False).stem, name.replace(" ", "_"))

    def test_the_living_eyes_are_where_the_painter_put_them(self):
        for name, both in self.eyes.items():
            self.assertEqual(silent.EYES[name], both, name)
            self.assertEqual(len(both), 1 if name in FROM_THE_SIDE else 2, name)
            self.assertEqual(both, sorted(both), name)  # The left one comes first.
            self.assertTrue(all(0 < x < 1 and 0 < y < .65 and .02 < r < .16 for x, y, r in both), name)

    def test_they_look_to_the_right(self):
        self.assertFalse({*self.eyes} & {*silent.LEFT})

    def test_an_art_style_shows_the_painted_animal(self):
        code = (STAGE / "scheme.js").read_text(encoding="utf-8")
        self.assertIn("SCHEME.painted.add(name)", code)
        self.assertIn("beast: true", code)

    def test_a_creature_that_no_solid_animal_is_like_counts_as_alive(self):
        """A dragon once got the legs of a man, because the stage took it for a thing."""
        self.assertIn('job["alive"]', (STAGE.parent / "stage_worker.py").read_text(encoding="utf-8"))
        self.assertIn("(job.alive || []).includes(name)", (STAGE / "scheme.js").read_text(encoding="utf-8"))
        self.assertLessEqual({"dragon", "griffin", "monster", "ghost", "unicorn"}, {*silent.EYES})

    def test_words_for_them_find_their_own_picture(self):
        for said, name in {"gorilla": "gorilla", "donkey": "donkey", "hippo": "hippopotamus", "ladybug": "lady_beetle", "bee": "honeybee", "clownfish": "clownfish", "alligator": "crocodile"}.items():
            self.assertEqual(realistic.find(said, loose=False).stem, name)

    def test_a_line_that_names_a_rare_animal_shows_it(self):
        """Most of them have no emoji, which told him until then what is an animal."""
        for said, name in {"A cheetah runs faster than any cat.": "cheetah", "The hyena laughs at night.": "hyena", "A gecko walks up the wall.": "lizard", "Ravens remember your face.": "crow", "The tooth fairy takes it.": "fairy", "Killer whales hunt in groups.": "orca", "The T. rex had tiny arms.": "dinosaur", "Newts grow back a leg.": "salamander", "Pigeons find their way home.": "pigeon", "The guinea pig squeaks.": "guinea pig"}.items():
            self.assertEqual(explain.built(said), name, said)
            self.assertTrue(explain.alive(name), name)
        self.assertEqual(explain.built("A tarantula is not very dangerous."), "spider")
        for said in ("It is only a fairy tale.", "You find it at a flea market.", "You get crow's feet.", "You have a mole on your skin.", "Robin Hood shoots.", "You write a Python program.", "You swallow your food.", "The cardinal rule is simple.", "It is a bull market."):
            self.assertEqual(explain.built(said), "", said)
        self.assertLessEqual(explain.RARE, {*self.eyes})

    def test_animals_move_in_every_art_style(self):
        code = (STAGE / "scheme.js").read_text(encoding="utf-8")
        for needed in ("S.bend = ", "S.bent = ", "S.move = ", "S.mood"):
            self.assertIn(needed, code)
        code = (STAGE / "solid.js").read_text(encoding="utf-8")  # How they move stands where the 3D stage finds it too.
        self.assertIn('job["eyes"]', (STAGE.parent / "stage_worker.py").read_text(encoding="utf-8"))  # Where they blink.
        way = {kind: re.search(kind + r" = /\\b\(([^)]*)\)\\b/", code)[1].split("|") for kind in ("AIR", "HOVER", "WATER", "CRAWL")}
        every = sum(way.values(), [])
        self.assertEqual(len(every), len({*every}))  # Nobody flaps and swims at once.
        self.assertIn("fish", way["WATER"])
        self.assertFalse({"pigeon", "swan", "owl", "griffin"} & {*way["AIR"]})  # Seen from the side: with wings at the edges, the head would flap.

    def test_on_the_3d_stage_animals_are_the_painted_ones_and_move(self):
        self.assertEqual(explain.WILD, {*self.eyes})
        self.assertTrue({"frog", "crab", "bat", "griffin"} <= explain.WILD & {*explain.BUILT})  # There are solid ones of these too.
        for name in explain.WILD:
            self.assertIsNotNone(realistic.find(name, loose=False), name)
        self.assertIn("name in WILD", Path(explain.__file__).read_text(encoding="utf-8"))
        self.assertIn('job["wild"]', (STAGE.parent / "stage_worker.py").read_text(encoding="utf-8"))
        self.assertIn("job.wild", (STAGE / "act.js").read_text(encoding="utf-8"))
        self.assertIn("ALIVE.way(name, T, going)", (STAGE / "solid.js").read_text(encoding="utf-8"))

    def test_every_painted_thing_has_its_picture_and_is_found_in_a_line(self):
        things = [n.replace("_", " ") for n in re.findall(r"^    (\w+)\(\) \{", (STAGE / "wild_things.js").read_text(encoding="utf-8"), re.M)]
        self.assertGreater(len(things), 200)
        for name in things:
            self.assertEqual(realistic.find(name, loose=False).stem, name.replace(" ", "_"))
        self.assertLessEqual({*explain.PAINTED}, {*things})
        self.assertFalse({*explain.PAINTED} & {*explain.BUILT})
        for name in {*explain.PAINTED} - explain.PASSING:
            self.assertEqual(explain.built(name), name)
        self.assertIn("(job.painted || []).includes(name)", (STAGE / "scheme.js").read_text(encoding="utf-8"))  # Or a pirate ship is a steamship, and a cupcake a whole cake.
        for said, name in {"She plays the violin.": "violin", "You put on your mittens.": "mittens", "The red blood cells carry oxygen.": "blood cell", "It smells, so you hold your nose.": "nose", "Get well soon.": "", "You will die.": "", "A fire truck races past.": "fire truck", "Your pillow is wet.": "pillow", "You swing your foot.": "", "The iron is heavy.": "", "The fire goes out.": "fire"}.items():
            self.assertEqual(explain.built(said), name, said)

    def test_the_parts_of_the_body_are_found_by_their_usual_names(self):
        for said, name in {"Your veins get wider": "blood vein", "White blood cells rush in.": "white blood cell", "Bacteria love sugar.": "bacteria", "Your sweat glands open.": "sweat gland", "You have a cavity.": "sick tooth", "The pipes freeze.": "pipes", "Your skin turns red.": "skin", "It itches on your skin.": "", "The cells divide.": "body cell"}.items():
            self.assertEqual(explain.built(said), name, said)

    def test_everyday_words_bring_their_own_picture(self):
        for line, name in (("Snow falls on the roof.", "snow pile"), ("The snowman melts.", "snowman"), ("Lightning hits the tree.", "lightning bolt"), ("Steam rises from the pot.", "steam"), ("Blood rushes to your face.", "blood cell"),
                           ("Ice floats on water.", "ice cube"), ("You drink water.", "glass of water"), ("You eat a bag of chips.", "bag of chips"), ("Sugar rots your teeth.", "sugar cubes")):
            self.assertEqual(explain.built(line), name, line)

    def test_who_falls_over_stays_down_until_it_gets_up(self):
        """An opossum that played dead fell out of the sky, and then stood there with its eyes open for the whole film."""
        down, told = set(), []
        for say in ("A coyote runs at an opossum, and the opossum drops dead.", "Its tongue hangs out.", "It is slow, and it has small teeth.", "The coyote sniffs it.", "So the coyote walks away into the forest.", "It gets up, and it eats an apple.", "It is happy."):
            seen, down = explain.lying(say, "opossum", down)
            told.append(seen.get("opossum"))
        self.assertEqual(told, [["falls", "drops"], ["lies", ""], None, ["lies", ""], ["lies", ""], ["rises", "gets"], None])
        for say in ("You faint when you see blood.", "The cat falls from the roof.", "The opossum does not play dead.", "The tower falls over."):
            self.assertEqual(explain.lying(say, "tower" if "tower" in say else "opossum", set()), ({}, set()), say)
        shots = [{"thing": "opossum", "also": "", "thing_does": "falls"}, {"thing": "coyote", "also": "opossum", "thing_does": "runs"}, {"thing": "red apple", "also": "", "thing_does": "sits"}]
        explain.Film.down(type("Film", (), {"star": "opossum"})(), shots, [{"say": "The opossum drops dead."}, {"say": "The coyote sniffs it."}, {"say": "An apple lies there."}])
        self.assertEqual([(s["thing_does"], s.get("down")) for s in shots], [("sits", {"opossum": ["falls", "drops"]}), ("runs", {"opossum": ["lies", ""]}), ("sits", None)])

    def test_animals_have_their_sizes_beside_each_other(self):
        """A coyote was as small as the opossum it hunted, and the apple bigger than both."""
        small = lambda a, b: (sorted(schemes.scales(a, b).items()) or [("", 1)])[0]
        self.assertEqual([small("coyote", "opossum")[0], small("red apple", "opossum")[0], small("mouse", "cat")[0], small("elephant", "lion")[0], small("horse", "cow")[0]], ["opossum", "red apple", "mouse", "lion", ""])
        self.assertLess(small("elephant", "mouse")[1], small("cat", "mouse")[1])
        self.assertLess(small("opossum", "red apple")[1], .5)
        for name in schemes.BEASTS:
            self.assertTrue(explain.beast(name) or art.by_name(name), name)

    def test_it_is_the_animal_of_the_film(self):
        """"Its tongue hangs out" showed the tongue of a man, and "it eats an apple" a man who eats."""
        own = lambda say: list(dict.fromkeys(q[2] for q in explain.standing(say)))
        for star, said, seen, move in (("opossum", "Its tongue hangs out.", ("opossum", ""), ""), ("opossum", "The coyote sniffs it.", ("coyote", "opossum"), "shakes"), ("opossum", "It gets up, and it eats an apple.", ("opossum", "red apple"), ""),
                                       ("opossum", "It drops dead.", ("opossum", ""), "falls"), ("elephant", "The elephant lifts its trunk.", ("elephant", ""), ""), ("opossum", "The elephant lifts its trunk.", None, ""), ("onion", "It makes you cry.", None, ""), ("opossum", "It bites you.", None, "")):
            self.assertEqual((explain.its(said, star, own(said)), explain.moves(said)), (seen, move), said)

        class Film:
            star, exact = "opossum", explain.Film.exact
        shot = explain.Film.hands(Film(), [{"who": "you", "folk": [], "does": "eats", "thing": "red apple", "also": "", "place": "forest", "thing_does": "sits", "many": 0, "size": "big"}], [{"say": "It gets up, and it eats an apple."}])[0]
        self.assertEqual((shot["who"], shot["thing"], shot["also"]), ("nobody", "opossum", "red apple"))

    def test_little_words_bring_no_picture(self):
        """One toe and two toes were looked up as "to", so that a foot came whenever somebody went to school."""
        for said in "to do go be he we me my no so it is in on at by of or if as us am up the and you his her was are for not but all one our out day get has him how new now old see two who did its say she too use that with have this will from".split():
            self.assertEqual(explain.standing(f"They went {said} there."), [], said)

    def test_what_a_part_or_a_state_is(self):
        for said, name in {"Your toes curl.": "toes", "The sole of your foot tickles.": "foot sole", "Your hair is wet.": "wet hair", "The crater of a volcano glows.": "volcano crater", "You eat ramen.": "ramen", "The observatory opens at night.": "observatory"}.items():
            self.assertEqual(explain.standing(said)[0][2], name, said)

    def test_a_word_with_two_meanings_brings_the_right_one(self):
        for line, name in (("You swing the bat.", "baseball bat"), ("A bat flies out of the cave.", "bat"), ("The train leaves the station.", "steam locomotive"), ("The leaves turn red.", "fallen leaf"), ("You chew gum.", "chewing gum"),
                           ("Your gums bleed.", "bleeding gums"), ("The giraffe has a long neck.", ""), ("In the Victorian period, they wore wigs.", "wig"), ("Your period starts today.", "period calendar"), ("You catch a cold.", "cold face"), ("A cold wind blows.", "gust of wind"), ("Put it in a jar.", "glass jar"), ("It climbs a blade of grass.", "grass"), ("You bite your nails.", ""), ("You step on a nail.", "nails"), ("You make up a story.", ""), ("The glue sticks to your fingers.", "glue bottle"), ("Your jacket is orange.", "jacket"),
                           ("The crane lifts the beam.", "tower crane"), ("He leans on his cane.", "walking cane"), ("You make a plan.", ""), ("Our team wins the match.", ""), ("It holds until it can hold no more.", ""), ("The can is empty.", "soda can"),
                           ("You are safe now.", ""), ("They stamp their feet.", ""), ("You put a stamp on the letter.", "postage stamp"), ("The pine is green.", "evergreen tree"), ("You never tire of it.", ""), ("You get a flat tire.", "flat tire"), ("He logs in.", ""), ("Hail hits your car.", "hailstones"), ("You hail a cab.", ""), ("The river flows on.", "winding river"), ("A rusty gate squeaks.", "wooden gate"), ("A crane stands on one leg.", ""), ("The Greeks built a temple.", "greek temple"), ("Your temples hurt.", ""), ("The film reel spins.", "film reel"),
                           ("You are stuck in a traffic jam.", "traffic jam"), ("The volcano explodes.", "volcano"), ("The robot walks away.", "robot toy")):
            self.assertEqual(explain.built(line), name, line)

    def test_a_thing_that_fills_its_picture_keeps_its_own_color(self):
        self.assertIn("It lost all its green", (STAGE / "solid.js").read_text(encoding="utf-8"))

    def test_only_a_picture_with_a_background_loses_it(self):
        """A shelf full of toys lost its wood, and the toys hung in the air."""
        self.assertIn("if (!clear) cutOut(", (STAGE / "solid.js").read_text(encoding="utf-8"))
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        for file in sorted((STAGE / "real").glob("*.webp")):
            with Image.open(file) as picture:
                seen, (w, h) = picture.convert("RGBA"), picture.size
                self.assertLess(min(seen.getpixel(at)[3] for at in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))), 200, file.name)

    def test_the_clear_corners_of_a_picture_are_cut_off(self):
        js = (STAGE / "scheme.js").read_text(encoding="utf-8")
        self.assertIn("return {w: W1, h: H1, k,", js)
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        for name in self.eyes:  # The eyes are counted from the edge of what is painted, so there may be no clear border.
            with Image.open(realistic.READY / f"{name.replace(' ', '_')}.webp") as im:
                if im.mode == "RGBA":
                    box = im.getchannel("A").point(lambda v: 255 * (v > 127)).getbbox()
                    self.assertLessEqual(max(box[0], box[1], im.width - box[2], im.height - box[3]), 10, name)


if __name__ == "__main__":
    unittest.main()
