import json
import random
import json
import re
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import cartoon, explain, places, realistic, schemes, storyboard, styles

STAGE = styles.STAGE
SHOT = {"place": "kitchen", "night": False, "who": "you", "does": "points", "feels": "happy", "thing": "refrigerator", "thing_does": "sits", "size": "big", "alive": False,
        "camera": "push in", "when": "", "shout": "", "also": "", "label": ""}
LINES = ["You think your fridge makes cold, but it really moves heat.", "Inside, a liquid takes the heat, then it becomes a gas.", "The pump squeezes the gas, it gets hot, and it turns to liquid again.",
         "The kitchen gets warmer and the milk gets colder.", "It does that 40 times every day.", "So close the door before the heat comes back."]


class PlacesTest(unittest.TestCase):
    def test_a_place_is_built_from_its_blueprint_and_is_new_each_time(self):
        for place, book in places.PLACES.items():
            plans = [places.plan(place, seed, None, (), ()) for seed in range(8)]
            self.assertEqual(plans[0], places.plan(place, 0, None, (), ()))  # The same film can be made again.
            self.assertGreater(len({json.dumps(p["pieces"]) + str(p["colours"]) for p in plans}), 5, place)

    def test_the_stage_can_build_every_part(self):
        build = (STAGE / "build.js").read_text(encoding="utf-8")
        used = {p["part"] for place in places.PLACES for seed in range(6) for p in places.plan(place, seed, None, (), ())["pieces"] if p.get("part") and not {"thing", "beast", "picture"} & set(p)}
        self.assertEqual([part for part in sorted(used) if not re.search(rf"""(^|[\s,{{'"]){re.escape(part)}['"]?\s*[(:]""", build)], [])

    def test_every_picture_that_stands_in_a_place_is_there(self):
        known = {part for part in places.PARTS}
        for place, book in places.PLACES.items():
            self.assertLessEqual({n for k in ("must", "usual", "sometimes", "on") for name in book.get(k, []) for n in name.split("|")}, known, place)
        models = json.loads((STAGE / "things.json").read_text(encoding="utf-8"))
        for name, part in places.PARTS.items():
            if look := part.get("picture") or part.get("beast"):
                self.assertTrue(realistic.find(look, loose=False), name)
            if part.get("thing"):
                self.assertIn(part["thing"], models, name)
        zoo = places.plan("zoo", 1, None, (), ())
        self.assertIn("fence", [p["part"] for p in zoo["pieces"]])
        self.assertTrue(places.pictures({"zoo": zoo}))

    def test_a_line_finds_the_new_places(self):
        for say, place in (("You cross the desert.", "desert"), ("You are stranded on a desert island.", "treasure island"), ("You ride the roller coaster.", "amusement park"), ("Dinosaurs roamed the earth.", "dinosaur age"),
                           ("The soldiers march into battle.", "battlefield"), ("The witch's hut is dark.", "witch's hut"), ("The band is on stage.", "concert stage"), ("A camel stores fat.", ""), ("You are in the kitchen.", "kitchen")):
            self.assertEqual(explain.where(say), place, say)

    def test_it_stays_hot_in_the_desert(self):
        for seed in range(8):
            self.assertEqual(places.plan("desert", seed, None, (), ())["season"], "summer")
            self.assertEqual(places.plan("polar ice", seed, None, (), ())["season"], "winter")

    def test_the_sea_and_space_are_furnished_and_keep_their_own_picture(self):
        """They were nearly empty in most art styles, and a car had no seats."""
        for place in ("sea", "space", "car", "bus", "cave", "inside the body", "under the ground", "inside a machine"):
            for seed in range(4):
                plan = places.plan(place, seed, None, (), ())
                self.assertEqual(plan["own"], 1, place)
                self.assertGreater(len(plan["pieces"]), 2, place)
        self.assertEqual(places.plan("beach", 1, None, (), ())["own"], 0)
        self.assertTrue({"car window", "car seats"} <= {p["part"] for p in places.plan("car", 1, None, (), ())["pieces"]})
        self.assertIn("!set.own", (STAGE / "act.js").read_text(encoding="utf-8"))  # The 3D stage has a sea of its own.
        for name in ("scheme_watercolor.js", "scheme_stitch.js", "scheme_woodblock.js", "scheme_manuscript.js", "scheme_noir.js"):
            self.assertNotRegex((STAGE / name).read_text(encoding="utf-8"), r"if \(f\) return f\(", name)

    def test_a_line_finds_a_cave_a_swamp_and_lava(self):
        for say, place in (("You walk into a dark cave.", "cave"), ("The swamp is full of frogs.", "swamp"), ("The lava flows down.", "lava field"), ("The house is haunted.", "haunted house"), ("You dive into the sea.", "sea")):
            self.assertEqual(explain.where(say), place, say)

    def test_lines_lead_to_the_newer_places(self):
        for line, place in (("We go to the movies.", "cinema"), ("You go to the dentist.", "dentist"), ("The cowboy rides into town.", "wild west"), ("You jump into the pool.", "swimming pool"), ("You take the subway to work.", "subway station"),
                            ("She skis down the ski slope.", "ski slope"), ("He plays games in the arcade.", "arcade"), ("The painter's studio is full of color.", "art studio"), ("You car pool with a friend.", ""),
                            ("You walk into the circus.", "circus"), ("Ships wait in the harbor.", "harbor"), ("Workers stand in the factory.", "factory"), ("The thief sits in jail.", "police station"), ("You stop at a gas station.", "gas station"),
                            ("The goalkeeper jumps.", "stadium"), ("You check into a hotel.", "hotel"), ("The toy store is closed.", "toy store"), ("In ancient Rome, people drank from lead cups.", "ancient city"), ("Tomatoes grow in a greenhouse.", "greenhouse"),
                            ("You put your money in the bank.", "bank"), ("You sit on the river bank.", ""),
                            ("The baby sleeps in the nursery.", "nursery"), ("Skaters meet at the ice rink.", "ice rink"), ("You play darts in the game room.", "game room"), ("He goes to the casino.", "casino"),
                            ("You work at a pet store.", "pet shop"), ("She practices the cello.", "music room"), ("The mailman brings a letter.", "post office"), ("The tailor cuts the cloth.", "sewing room")):
            self.assertEqual(explain.where(line), place, line)

    def test_a_place_with_a_phrase_can_be_found(self):
        for name, place in places.BOOK["places"].items():
            if place.get("phrases"):
                self.assertIn("words", place, f"{name} has phrases, but without words it is not offered")

    def test_a_film_goes_to_a_special_place_only_if_a_line_speaks_of_it(self):
        """A film about lightning went to an ancient city, because his model may name any place."""
        film = explain.Film.__new__(explain.Film)
        film.spots, home = ["park", "ancient city"], {"place": "kitchen"}
        self.assertEqual(film.goes("casino", home), "kitchen", "it stays where it was")
        self.assertEqual(film.goes("casino", None), "park", "or goes where the film goes first")
        self.assertEqual(film.goes("ancient city", home), "ancient city")
        self.assertEqual(film.goes("street", home), "street", "an everyday place needs no words")
        film.spots = []
        self.assertEqual(film.goes("casino", None), "street")

    def test_films_choose_from_all_places(self):
        self.assertLessEqual(set(places.PLACES), set(explain.PLACES))


class SchemesTest(unittest.TestCase):
    def test_what_a_body_does_is_seen_in_every_style(self):
        """A line about a yawn showed somebody who stands there."""
        stage = Path(schemes.__file__).with_name("stage")
        act, scheme, pixel = (stage.joinpath(f).read_text(encoding="utf-8") for f in ("act.js", "scheme.js", "scheme_pixel.js"))
        self.assertEqual(set(explain.TICS), set(schemes.BODY))
        for does in schemes.BODY:
            key = rf"(?:\b{does}|'{does}')"
            if does != "sleeps":
                self.assertRegex(act[act.index("Object.assign(POSES"):act.index("const TIC = {")], rf"{key}\(p", does)
                self.assertRegex(pixel, rf"{key}: '", does)
            self.assertRegex(scheme, rf"{key}: \(\) =>", does)
            if does != "stretches":
                self.assertRegex(act[act.index("const TIC = {"):], rf"{key}\(g", does)

    def test_a_line_says_what_a_body_does(self):
        for say, does in (("You sneeze, and your eyes snap shut.", "sneezes"), ("Your friend yawns too.", "yawns"), ("Your teeth chatter in the cold.", "shivers"), ("Your cheeks turn red when you lie.", "blushes"),
                          ("Your stomach growls in a quiet room.", "holds the belly"), ("Period cramps feel like a fist.", "holds the belly"), ("You feel sick in the back of a car.", "feels sick"), ("You have to pee again at night.", "has to go"),
                          ("You stretch in the morning.", "stretches"), ("You sleep next to your phone.", "sleeps"), ("You wake up dizzy.", "is dizzy"), ("You bite your nails.", "bites nails"), ("A mosquito bite itches for days.", "scratches"),
                          ("Why does your dog sneeze?", ""), ("The muscle stretches like rubber.", ""), ("You never sleep.", ""), ("Your leg falls asleep.", ""), ("He wore a sweater.", ""), ("You start from scratch.", ""), ("The ground trembles.", "")):
            self.assertEqual(explain.tic(say), does, say)

    def test_people_do_what_the_line_says(self):
        """"You walk a few steps" showed a drop of sweat, and "you cut an onion" an onion with somebody beside it."""
        for say, does, thing in (("You eat a burrito.", "eats", "burrito"), ("You cut an onion.", "cuts", "knife"), ("You mop the floor.", "sweeps", "mop"), ("You sweep the floor.", "sweeps", "broom"), ("You play the guitar.", "plays", "guitar"), ("You lift weights.", "lifts", "dumbbell"),
                                 ("You take a photo.", "takes a photo", "camera"), ("You blow out the candles.", "blows on", "candle"), ("You type on your laptop.", "types", "laptop"), ("You cut class.", "", ""), ("You cut your finger.", "", ""), ("Your dog eats a sock.", "", ""), ("You never eat pizza.", "", ""), ("What type of pizza do you like?", "", "")):
            self.assertEqual(explain.hand(say, [q[2] for q in explain.standing(say)]), (does, thing), say)
        for say, does in (("Why do onions make you cry?", "cries"), ("You burst into tears.", "cries"), ("You clap your hands.", "claps"), ("You shake your head.", "shakes the head"), ("You take a deep breath.", "breathes"), ("You whisper to your friend.", "whispers"), ("You rub your eyes.", "rubs the eyes"),
                          ("You look up at the stars.", "looks up"), ("You look up the answer.", ""), ("The baby is crying.", ""), ("Then you eat your soup, and nobody cries.", ""), ("You can't stop crying.", "cries"), ("And open a window, and take a deep breath.", "breathes"), ("You don't cry.", "")):
            self.assertEqual(explain.tic(say), does, say)
        for say, does in (("You walk a few steps.", "walks"), ("You jump into the pool.", "jumps"), ("You slip on a banana peel.", "falls"), ("He runs down the stairs.", "runs"), ("You climb a tree.", "climbs"), ("You run out of milk.", ""), ("You jump to conclusions.", ""), ("You fall in love.", ""), ("Your heart jumps.", ""),
                          ("You see a dog walk by.", ""), ("You press the button.", "points"), ("You don't walk there.", "")):
            self.assertEqual(explain.gait(say), does, say)

    def test_nobody_means_the_door_of_next_door(self):
        for say, things in (("The bees live next door.", ["honeybee"]), ("He flies home for dinner.", []), ("A burglar is in the house.", []), ("You build a house.", ["house building"]), ("The lock keeper opens the gate.", ["wooden gate"]), ("Two arms slide under you.", []), ("You slip on the ice.", ["icy road"]), ("You fry an egg.", ["fried egg"]), ("You find a message in a bottle.", ["bottle message"]),
                            ("Your pockets are empty.", ["empty wallet"]), ("You raise a toast.", []), ("So it keeps a trap inside.", ["mousetrap"]), ("Your skin traps the heat.", ["skin"]), ("A tear rolls down your cheek.", ["teardrop"]), ("You tear the paper up.", ["torn paper"])):
            self.assertEqual([q[2] for q in explain.standing(say)], things, say)

    def test_who_cries_is_seen_from_near(self):
        for id, scheme in schemes.ALL.items():
            can = schemes.choices(scheme, {"who": "you", "does": "cries", "thing": "", "also": "", "thing_does": "sits", "folk": [], "many": 0, "shout": ""}, "Then you cry and cry.", ["x", "y"])
            self.assertTrue(can, id)
            self.assertLessEqual({scheme["scenes"][n]["needs"] for n in can}, {"", "trouble"}, id)

    def test_a_comparison_gives_no_big_letters(self):
        self.assertEqual(schemes.ALIKE.sub("", "Then you cry like you lost your best friend."), "Then you cry.")
        self.assertEqual(schemes.ALIKE.sub("", "You like your dog."), "You like your dog.")

    def test_what_is_not_there_is_not_shown(self):
        self.assertEqual(explain.unseen("An onion grows in the ground, and it has no teeth.", ["onion", "tooth"]), {"tooth"})
        self.assertEqual(explain.unseen("A snake has no legs, and a big mouth.", ["snake", "mouth"]), set())

    def test_hands_and_seats(self):
        """"So drink some water" had a glass on the floor, and "you lie on the couch" somebody who sat in the air beside it."""
        for say, does, thing in (("So drink some water.", "drinks", "glass of water"), ("You read a newspaper.", "reads", "newspaper"), ("You check your phone at night.", "scrolls", "mobile phone"), ("You brush your teeth.", "brushes", "toothbrush"),
                                 ("She writes to him.", "writes", "pencil"), ("You stir the soup.", "stirs", "frying pan"), ("A cold drink hits your mouth.", "", ""), ("Never drink sea water.", "", ""), ("A camel drinks for ten minutes.", "", ""),
                                 ("Dogs can read your face.", "", ""), ("The sign reads stop.", "", "")):
            own = list(dict.fromkeys(q[2] for q in explain.standing(say)))
            self.assertEqual(explain.hand(say, own), (does, thing), say)
        for say, thing, how in (("You lie on the couch.", "couch and lamp", "lies"), ("You sit on a chair for hours.", "chair", "sits"), ("You sleep in your bed.", "bed", "lies"), ("The chair breaks.", "chair", ""), ("You sit on a cake.", "cake", "")):
            self.assertEqual(explain.seat(say, thing), how, say)
        stage = Path(schemes.__file__).with_name("stage")
        act, scheme, pixel = (stage.joinpath(f).read_text(encoding="utf-8") for f in ("act.js", "scheme.js", "scheme_pixel.js"))
        self.assertEqual(set(explain.HANDS), set(schemes.HANDS))
        for does in schemes.HELD:
            for text in (act[:act.index("const actFrame") if "const actFrame" in act else 3000], scheme):
                self.assertIn(f"'{does}'", text, does)
        for does in schemes.HANDS:
            self.assertRegex(act, rf"(?:\b{does}|'{does}')\(p, t", does)
            self.assertRegex(scheme, rf"(?:\b{does}|'{does}'): \(\) =>", does)
            self.assertRegex(pixel, rf"(?:\b{does}|'{does}'): '", does)
        for thing in explain.SEATS:
            self.assertRegex(scheme[scheme.index("const SEAT = {"):], rf"(?:\b{thing}|'{thing}'): \[", thing)
        for name, style in schemes.ALL.items():
            shot = {"who": "you", "does": "sits down", "thing": "chair", "also": "", "on": "sits", "shout": "", "place": "office", "thing_does": "sits"}
            self.assertTrue(all(style["scenes"][n].get("often") for n in schemes.choices(style, shot, "You sit on a chair.", ["x", "y"])), name)

    def test_hands_and_seats_come_last(self):
        """The step that keeps a scene the same put a second thing in front of who sat on the chair, and took the glass away."""
        base = {"who": "nobody", "folk": [], "does": "points", "thing": "droplet", "also": "lower back", "place": "kitchen", "thing_does": "sits", "many": 0, "size": "big"}
        shots = [dict(base), dict(base, place="inside the body"), dict(base), dict(base, who="friend", folk=["mom"])]
        shots = explain.Film.hands(None, shots, [{"say": say} for say in ("You sit on a chair all day.", "Get up and drink a glass of water.", "Blood flows slower.", "You drink a cup of coffee.")])
        self.assertEqual([(s["who"], s["does"], s["thing"], s["also"], s["place"], s.get("on")) for s in shots], [("you", "sits down", "chair", "", "kitchen", "sits"), ("you", "drinks", "glass of water", "", "kitchen", None),
                                                                                                                 ("nobody", "points", "droplet", "lower back", "kitchen", None), ("friend", "points", "droplet", "lower back", "kitchen", None)])

    def test_the_state_of_a_thing_and_where_it_is_poured(self):
        for line, thing in {"Your plate is empty.": "empty plate", "The glass is empty.": "empty glass", "You open the fridge at midnight.": "open refrigerator", "The moon is full tonight.": "full moon", "The moon pulls the sea.": "crescent moon",
                            "The screen of your phone is cracked.": "cracked screen", "Your lips are dry.": "chapped lips", "They press it into a wheel.": "cheese wheel", "The window is open.": "open window", "You wash the dishes.": "dirty dishes"}.items():
            self.assertEqual([q[2] for q in explain.standing(line)], [thing], line)
        self.assertEqual(storyboard.read("The screen of your phone is cracked.", explain.standing("The screen of your phone is cracked.")), [])  # It does not break a second time.

        class Film:
            star, exact = "glass of milk", explain.Film.exact
        base = {"who": "you", "folk": [], "does": "points", "thing": "", "also": "", "place": "kitchen", "thing_does": "sits", "many": 0, "size": "big"}
        for line, was, now in (("You pour the milk into the sink.", {}, ("pours", "glass of milk", "kitchen sink")), ("You write the date on the next carton.", {}, ("writes", "pencil", "milk carton")),
                               ("They let it go bad, and then they press it into a wheel.", {"thing": "wheel"}, ("points", "cheese wheel", "")), ("You open the fridge.", {"thing": "open refrigerator", "also": "refrigerator"}, ("points", "open refrigerator", "")),
                               ("The fridge slows them down.", {"thing": "glass of milk", "also": "refrigerator"}, ("points", "refrigerator", "")),
                               ("And open a window, and take a deep breath.", {"who": "nobody", "thing": "window", "also": "lungs"}, ("breathes", "window", "")), ("It grows in the ground, and it has no teeth.", {"who": "nobody", "thing": "tooth", "also": "onion"}, ("points", "onion", ""))):
            shot = explain.Film.hands(Film(), [{**base, **was}], [{"say": line}])[0]
            self.assertEqual((shot["does"], shot["thing"], shot["also"]), now, line)
        shots = explain.Film.hands(Film(), [{**base, "thing": "glass of milk"}, {**base, "thing": "sink", "does": "covers the nose"}], [{"say": "Milk is full of sugar."}, {"say": "It smells so bad that you hold your nose."}])
        self.assertIn(shots[1]["thing"], ("glass of milk", "nose"))  # And not a sink.

    def test_smelling_pouring_and_waking_up(self):
        """"You pour the milk into the sink" showed a glass that somebody held, and whoever woke up stood in the room already."""
        for say, does, thing in (("You smell the milk.", "smells", "glass of milk"), ("You pour the milk into the sink.", "pours", "glass of milk"), ("You smell smoke.", "", ""), ("Your dog smells your shoes.", "", "")):
            self.assertEqual(explain.hand(say, list(dict.fromkeys(q[2] for q in explain.standing(say)))), (does, thing), say)
        for say, does in (("He screams for help.", "screams"), ("You cover your ears.", "covers the ears"), ("Why does old milk smell so bad?", "covers the nose"), ("You wake up at night.", "wakes up"), ("You wake up dizzy.", "is dizzy"), ("They wave goodbye.", "waves"),
                          ("Radio waves travel far.", ""), ("Onions smell strong.", "")):
            self.assertEqual(explain.tic(say), does, say)
        base = {"who": "you", "folk": [], "does": "wakes up", "thing": "", "also": "", "place": "kitchen", "thing_does": "sits", "many": 0, "size": "big"}
        shots = explain.Film.hands(None, [dict(base), dict(base, place="forest"), dict(base, place="hospital")], [{"say": "You wake up at night."}] * 3)
        self.assertEqual([(s["place"], s["thing"], s.get("on")) for s in shots], [("bedroom", "bed", "lies"), ("forest", "", None), ("hospital", "hospital bed", "lies")])

    def test_only_what_grows_grows(self):
        """"You jump up" and "the blood rushes down" got three panels in which a leg is bigger each time."""
        for say, grows in (("The level rises every year.", True), ("The ice gets thinner and thinner.", True), ("The price went up again.", True), ("The fever drops.", True), ("Now your brain gets less blood.", True),
                           ("You jump up, and the blood rushes down into your legs.", False), ("Your heart beats faster.", False), ("He goes up the stairs.", False), ("But why does standing up make you dizzy?", False), ("More than half of them never come back.", False)):
            self.assertEqual(bool(schemes.CHANGE.search(schemes.UPS.sub("", say))), grows, say)

    def test_a_neck_that_cracks_stays_whole(self):
        for say, event in (("You crack your neck.", [("shakes", "stiff neck")]), ("You sneeze, and your eyes snap shut.", []), ("Your hair falls out in the shower.", []), ("A bone breaks.", [("breaks", "bone")]), ("The egg cracks open.", [("cracks open", "egg")]),
                           ("The balloon pops.", [("explodes", "balloon")])):
            self.assertEqual([e[1:3] for e in storyboard.read(say, explain.standing(say))], event, say)

    def test_a_line_about_people_needs_no_thing(self):
        """The dancing town of 1518 has nothing to show but people. It still gets more than one kind of picture."""
        shot, say = {"who": "friend", "folk": ["mom", "farmer"], "thing": "", "shout": "400"}, "Then dozens of people danced, and later there were 400."
        for style, scheme in schemes.ALL.items():
            can = [n for n, scene in scheme["scenes"].items() if schemes.fits(scene, shot, say, schemes.words_of(say))]
            self.assertGreaterEqual(len(can), 2, style)
            nobody = [n for n in can if schemes.fits(scheme["scenes"][n], {**shot, "who": "nobody"}, say, schemes.words_of(say))]
            self.assertFalse([n for n in nobody if scheme["scenes"][n].get("alone")], style)

    def test_every_scheme_is_drawn_and_has_scenes_of_its_own(self):
        drawn = {f.stem[7:] for f in STAGE.glob("scheme_*.js")}
        self.assertEqual(drawn, set(schemes.ALL))
        for name, scheme in schemes.ALL.items():
            code = (STAGE / f"scheme_{name}.js").read_text(encoding="utf-8")
            for scene in [*scheme["scenes"], "end"]:
                self.assertRegex(code, rf"(?m)^\s+'?{re.escape(scene)}'?\(q, t\)", f"{name}: {scene}")
            self.assertTrue(any(s.get("often") and not s["needs"] for s in scheme["scenes"].values()))  # Something always fits.
            for part in ("turn(", "caption(", "cover("):  # Its own way to go on and to write.
                self.assertIn(part, code)
            for family, file in re.findall(r"\['?([\w ]+)'?, '([\w]+\.ttf)'\]", code):
                self.assertTrue((styles.FONTS / file).is_file(), file)

    def staged(self, name, ask, lines=LINES, thing="refrigerator"):
        style, shots = next(s for s in styles.ALL if s["id"] == name), [dict(SHOT, thing=thing, shout="40" if "40" in line else "") for line in lines]
        told = schemes.stage(style, shots, [{"say": line} for line in lines], ask, random.Random(1))
        self.assertEqual(len(told), len(lines))
        return shots

    def test_people_and_things_change_sides(self):
        """Somebody on the left and the thing on the right, in every picture of every film, looks like one template."""
        stage = Path(places.__file__).parent / "stage"
        kit = (stage / "scheme.js").read_text("utf-8")
        self.assertIn("S.side = q =>", kit)
        for style in json.loads((stage / "schemes.json").read_text("utf-8")):
            own = (stage / f"scheme_{style}.js").read_text("utf-8")
            self.assertTrue("S.x(q, " in own or "S.cast(" in own, style)

    def test_nobody_runs_through_the_hills_aboard_a_ship(self):
        """The stairs of a pirate ship once stood between pines."""
        say = "First he runs down the stairs, then he opens the chest, then he takes the gold."
        for name, scheme in schemes.ALL.items():
            land = {n for n, scene in scheme["scenes"].items() if scene.get("land")}
            for place in ("ship deck", "kitchen", "sea"):
                self.assertFalse(land & set(schemes.choices(scheme, dict(SHOT, place=place, who="pirate", thing="stairs"), say, ["x"])), (name, place))
        self.assertIn("journey", schemes.choices(schemes.ALL["woodblock"], dict(SHOT, place="forest", who="nobody", thing="stairs"), say, ["x"]))

    def test_every_wall_and_floor_of_a_blueprint_can_be_drawn(self):
        """All rooms had the same stripes or the same paper screen, whatever their blueprint said."""
        stage = Path(schemes.__file__).with_name("stage")
        code = (stage / "scheme.js").read_text(encoding="utf-8")
        walls, floors = code[code.index("const WALLS = {"):code.index("const FLOORS = ")], code[code.index("const FLOORS = "):code.index("const laid = ")]
        looks = json.loads((stage / "blueprints.json").read_text(encoding="utf-8"))["looks"]
        for look in looks.values():
            for kind in look["walls"]:
                self.assertRegex(walls, rf"[\s{{']{kind}'?: \(n, y, F")
            for kind in look["floors"]:
                self.assertRegex(floors, rf"[\s{{']{kind}'?: (\(n, y, F|long|tile)")
        own = {"glass", "xray", "neon", "shadow", "manuscript", "blocks"}  # Their walls are made of something else: lead and glass, light, cloth, gold, bricks to play with.
        for name in set(schemes.ALL) - own:
            self.assertRegex((stage / f"scheme_{name}.js").read_text(encoding="utf-8"), r"S\.walls\(|S\.laid\(|s\.wall\b", name)

    def test_every_style_knows_the_night(self):
        """A pirate stood in the dark below deck, under a red sun."""
        stage = Path(schemes.__file__).with_name("stage")
        for name in schemes.ALL:
            code = (stage / f"scheme_{name}.js").read_text(encoding="utf-8")
            dark = name in ("glass", "xray", "blueprint", "chalkboard", "neon", "shadow", "noir")  # These are dark, or have no time of day.
            self.assertTrue(dark or "dusk:" in code and "moon:" in code or "S.scenery(" in code or "q.s.night" in code, name)
            for sun in re.findall(r"if \([^)]*!S\.dull\(q\)[^)]*\)", code):
                self.assertTrue("night" in sun or "night" in code, (name, sun))

    def test_who_does_something_is_seen_doing_it(self):
        # "You wake up in the kitchen with a fork" showed a fork on black paper, and nobody.
        lines = ["You wake up in the kitchen with a fork in your hand.", "The fork is cold.", "So you climb the stairs and eat the spaghetti.", "Forks are made of steel."]
        for name, scheme in schemes.ALL.items():
            shots = self.staged(name, lambda *_: None, lines, "fork and knife")
            self.assertEqual(shots[0]["does"], "holds")
            for k in (0, 2):
                self.assertNotEqual(scheme["scenes"][shots[k]["scene"]]["needs"], "thing", f"{name}: {lines[k]}")
        self.assertTrue(schemes.DOER.search("But it is kinder to lead them slowly back to bed."))
        self.assertFalse(schemes.fits({"needs": "change", "marks": 0}, SHOT, lines[0], ["fork"]))  # Who wakes up does not grow.
        for say in ("You see a fork.", "The fork falls.", "People think forks are old.", "Your brain sleeps."):
            self.assertIsNone(schemes.DOER.search(say), say)

    def test_trouble_is_shown_only_where_there_is_some(self):
        say = "Children do it more often, because their brains are still growing."  # A monster of scribbles came out of this one.
        for name, scheme in schemes.ALL.items():
            can = schemes.choices(scheme, dict(SHOT, who="kid", thing="brain"), say, ["x"], None, False, True)
            self.assertFalse([n for n in can if scheme["scenes"][n]["needs"] == "trouble"], name)

    def test_who_is_named_comes_in_their_own_clothes(self):
        """A dentist, a pilot and a clown were nobody, and a Roman wore the helmet of a firefighter."""
        for said, who in {"The cowboy rides away.": "cowboy", "Vikings sailed here.": "viking", "A ninja hides.": "ninja", "The clown cries.": "clown", "A spy listens.": "detective", "The pilot lands.": "pilot", "The bride runs.": "bride", "A diver goes down.": "diver",
                          "The samurai bows.": "samurai", "Santa Claus eats cookies.": "santa", "The Romans built it.": "roman", "An artist paints.": "artist", "Hikers get lost.": "explorer", "Cavemen had fire.": "caveman", "The prisoner digs.": "prisoner", "The waiter trips.": "waiter",
                          "A ballerina spins.": "dancer", "A dentist looks.": "doctor", "The plumber comes.": "worker", "An old man sits down.": "grandpa", "A pilot light burns.": "", "The Roman Empire fell.": "", "A clown fish hides.": ""}.items():
            self.assertEqual(explain.role(said), who, said)
        drawn, pixels, solid = ((STAGE / f).read_text(encoding="utf-8") for f in ("scheme.js", "scheme_pixel.js", "solid.js"))
        for role in ("viking", "ninja", "clown", "detective", "pilot", "bride", "nun", "diver", "samurai", "santa", "roman", "artist", "explorer", "caveman", "prisoner"):
            self.assertEqual(explain.CREW[role]["gear"], role)
            self.assertIn(f"{role}: [[", drawn)
            self.assertIn(f"{role}: () =>", pixels)
            self.assertIn(f"{role}: () =>", solid)

    def test_every_role_has_its_own_headgear_in_every_style(self):
        code = (STAGE / "scheme.js").read_text(encoding="utf-8")
        for gear in ("knight", "space", "doctor", "goggles", "soldier", "sailor", "judge", "pirate", "police", "fire", "wizard", "crown", "chef"):
            self.assertRegex(code, rf"\b{gear}: \[\[", gear)
        for name in schemes.ALL:  # A style may draw the gear as it likes, but it has to ask what somebody is.
            self.assertRegex((STAGE / f"scheme_{name}.js").read_text(encoding="utf-8"), r"S\.hair\(|S\.gear\(", name)
        for role in ("judge", "sailor", "soldier"):
            self.assertEqual(explain.CREW[role]["gear"], role)

    def test_scenes_fit_the_line_and_change(self):
        for name, scheme in schemes.ALL.items():
            shots = self.staged(name, lambda *_: None)
            seen = [s["scene"] for s in shots]
            self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])), seen)
            self.assertGreater(len(set(seen)), 3)
            for shot, line in zip(shots, LINES):
                scene = scheme["scenes"][shot["scene"]]
                self.assertNotEqual(scene["needs"], "truth")  # Chance never says what is true.
                self.assertTrue(scene["needs"] != "number" or shot["shout"])
                self.assertLessEqual(len(shot["marks"]), scene["marks"])
                self.assertTrue(all(m.lower() in line.lower() for m in shot["marks"]))

    def test_his_choice_counts_and_only_said_words_are_written(self):
        ask = lambda number, request, form: {"a_shows": "x", "b_scene": "quiz", "c_marks": ["moves heat", "banana", "makes cold"]} if number == 1 else None
        first = self.staged("pixel", ask)[0]
        self.assertEqual((first["scene"], first["marks"]), ("quiz", ["makes cold", "moves heat"]))
        self.assertNotEqual(self.staged("pixel", lambda number, *_: {"b_scene": "quiz", "c_marks": ["banana"]} if number == 1 else None)[0]["scene"], "quiz")

    def test_a_word_stands_next_to_what_it_names(self):
        named = lambda text: {"bread": "bread", "stone": "rock"}.get(text.lower(), "")
        for style, scene, marks in (("pixel", "chest", ["bread"]), ("manuscript", "two", ["bread", "stone"]), ("chalkboard", "strip", ["bread", "stone"])):
            shot = dict(SHOT, thing="rock", label="stone")
            schemes.stage(next(s for s in styles.ALL if s["id"] == style), [dict(SHOT), shot], [{"say": "You wait."}, {"say": "First the bread is soft, but then it gets hard as a stone."}],
                          lambda number, *_: {"b_scene": scene, "c_marks": marks} if number == 2 else None, random.Random(1), named)
            self.assertEqual(shot["scene"], scene)
            if scene == "chest":
                self.assertEqual((shot["thing"], shot["marks"]), ("rock", ["stone"]))
            elif scene == "two":
                self.assertEqual((shot["also"], shot["thing"], shot["marks"], shot["label"]), ("bread", "rock", ["bread", "stone"], ""))
            else:
                self.assertEqual(shot["shows"][:2], ["bread", "rock"])

    def test_what_turns_into_something_is_seen_before_and_after(self):
        for name, scene in (("manuscript", "two"), ("neon", "windows"), ("shadow", "lamps"), ("pixel", "versus"), ("chalkboard", "strip")):
            self.assertEqual(schemes.choices(schemes.ALL[name], dict(SHOT, thing="rock"), "So the bread turns into a stone.", ["x"]), [scene])
        shots, named = [dict(SHOT), dict(SHOT, thing="rock")], lambda text: {"bread": "bread", "stone": "rock"}.get(text.lower(), "")
        schemes.stage(next(s for s in styles.ALL if s["id"] == "neon"), shots, [{"say": "You wait."}, {"say": "So the bread turns into a stone."}], lambda *_: None, random.Random(1), named)
        self.assertEqual((shots[1]["marks"], shots[1]["also"], shots[1]["thing"]), (["bread", "stone"], "bread", "rock"))

        # No name of the first thing in the line: what the film is about stands there, and never the new thing twice.
        shots, named = [dict(SHOT, thing="bread"), dict(SHOT, thing="gem stone")], lambda text: {"bread": "bread", "crystals": "gem stone"}.get(text.lower(), "")
        schemes.stage(next(s for s in styles.ALL if s["id"] == "shadow"), shots, [{"say": "You wait."}, {"say": "Then the starch molecules line up and turn into hard crystals."}], lambda *_: {"b_scene": "lamps", "c_marks": ["hard", "crystals"]}, random.Random(1), named)
        self.assertEqual((shots[1]["marks"], shots[1]["also"], shots[1]["thing"]), (["starch", "crystals"], "bread", "gem stone"))

    def test_a_word_on_a_picture_belongs_to_it_and_two_new_things_are_both_seen(self):
        named = lambda text: next((n for n in ("nest", "ostrich", "egg") if n in text.lower()), "")
        say = "Look at the big nest where an ostrich lays her large egg."
        shot = {"thing": "ostrich", "also": "nest", "who": "nobody", "does": "sits down", "thing_does": "sits", "place": "park", "shout": "", "label": "", "feels": "happy", "size": "big"}
        for scheme in schemes.ALL.values():
            scenes = scheme["scenes"]
            self.assertTrue(all(scenes[n].get("both") or scenes[n]["needs"] == "contrast" for n in schemes.choices(scheme, shot, say, [], named, True)))
        pick = lambda number, request, form: {"b_scene": "chart", "c_marks": ["ostrich", "egg", "to", "a"]}
        shots = [dict(shot, also="")]
        schemes.stage(next(s for s in styles.ALL if s["id"] == "manuscript"), shots, [{"say": say}], pick, random.Random(1), named)
        self.assertEqual((shots[0]["scene"], shots[0]["marks"][0]), ("chart", "ostrich"))
        self.assertFalse({"egg", "nest", "to", "a"} & set(shots[0]["marks"]))

    def test_green_is_only_what_the_line_calls_true_and_nobody_holds_an_ostrich(self):
        self.assertFalse(schemes.right("You'd think the gas is burning like a candle, but that's wrong."))
        self.assertTrue(schemes.right("People think it makes cold, but it moves heat."))
        neon = next(s for s in styles.ALL if s["id"] == "neon")
        self.assertNotIn("switch", schemes.choices(schemes.of(neon), dict(SHOT), "You'd think the gas is burning like a candle, but that's wrong.", ["street"]))
        swapped = [dict(SHOT), dict(SHOT)]
        schemes.stage(neon, swapped, [{"say": "You wait."}, {"say": "People think it makes cold, but it moves heat."}], lambda n, *_: {"b_scene": "switch", "c_marks": ["think", "cold"]} if n == 2 else None, random.Random(1))
        self.assertNotEqual(swapped[1]["scene"], "switch")
        for thing, also, say, does in (("ostrich", "", "A real ostrich.", "points"), ("egg", "nest", "The egg lies in the nest.", "points"), ("egg", "", "The egg is small.", "looks closely"), ("egg", "nest", "You pick the egg out of the nest.", "looks closely")):
            shot = dict(SHOT, thing=thing, also=also, does="looks closely", who="you")
            schemes.stage(neon, [shot], [{"say": say, "named": [thing, also]}], lambda *_: {"b_scene": "street"}, random.Random(1))
            self.assertEqual(shot["does"], does, say)
        shot = dict(SHOT, thing="griffin", also="egg", does="holds", who="you")
        schemes.stage(neon, [shot], [{"say": "You hold a griffin egg.", "named": ["griffin", "egg"]}], lambda *_: {"b_scene": "street"}, random.Random(1))
        self.assertEqual((shot["thing"], shot["does"]), ("egg", "holds"))
        # "It tears him to pieces": what a word names is only there if the line means it.
        said, there = "But the griffin tears the thief to pieces and guards its nest.", []
        named = lambda text: {"griffin": "griffin", "tears": "droplet", "nest": "nest"}.get(text.lower(), "")
        for scene in (n for n, s in schemes.ALL["manuscript"]["scenes"].items() if s["needs"] == "contrast"):
            for stands in (lambda say, thing: True, lambda say, thing: thing != "droplet"):
                shot = dict(SHOT, thing="nest", also="", who="you")
                schemes.stage(next(s for s in styles.ALL if s["id"] == "manuscript"), [dict(SHOT), shot], [{"say": "You wait."}, {"say": said, "named": ["griffin", "nest"]}], lambda *_: {"b_scene": scene, "c_marks": ["tears", "nest"]}, random.Random(1), named, stands)
                there.append((shot["scene"] == scene, "droplet" in (shot["thing"], shot["also"])))
        self.assertIn((True, True), there)
        self.assertEqual([t[1] for t in there[1::2]], [False] * (len(there) // 2))

    def test_a_contrast_has_two_pictures_and_only_what_chases_gets_legs(self):
        named = lambda text: {"gas": "gas", "candle": "candle"}.get(text.lower(), "")
        for name, scene in (("manuscript", "two"), ("neon", "windows"), ("shadow", "lamps"), ("pixel", "versus"), ("chalkboard", "sum")):
            can = lambda say, thing="gas", also="": schemes.choices(schemes.ALL[name], dict(SHOT, thing=thing, also=also), say, ["x"], named)
            self.assertNotIn(scene, can("But the hot gas is not the cold gas."))
            self.assertIn(scene, can("But the gas does not burn, only the candle does."))
        self.assertNotIn("margin", schemes.choices(schemes.ALL["manuscript"], dict(SHOT, thing="egg"), "Some say it was a normal egg.", ["x"], named))
        self.assertIn("margin", schemes.choices(schemes.ALL["manuscript"], dict(SHOT, thing="egg"), "And the bill comes after you.", ["x"], named))

    def test_the_form_offers_only_what_fits(self):
        asked = []
        self.staged("neon", lambda number, request, form: asked.append((request, form["properties"]["b_scene"]["enum"])))
        for request, names in asked:
            self.assertTrue(all(f'"{n}"' in request for n in names))
        self.assertNotIn("number", asked[0][1])
        self.assertIsNone(schemes.of(next(s for s in styles.ALL if s["id"] == "studio")))

    def test_a_sign_never_says_heres(self):
        """In the griffin film a chart said "here's", "strange" and "griffin"."""
        line = "And here's the strange part: people think this heavy egg belongs to a griffin."
        assert [w.lower() for w in schemes.words_of(line)] == ["people", "think", "heavy", "egg", "griffin"]
        assert schemes.marks(["here's", "strange", "griffin"], line, 3) == ["griffin"]
        assert schemes.words_of("The griffin's nest")[0] == "griffin's"

    def test_an_egg_is_smaller_than_a_lion(self):
        assert list(schemes.scales("lion", "egg")) == ["egg"] and list(schemes.scales("egg", "griffin")) == ["egg"]
        assert schemes.scales("egg", "griffin")["egg"] < schemes.scales("egg", "nest")["egg"] < 1
        assert schemes.scales("horse", "cow") == schemes.scales("egg", "") == schemes.scales("egg", "egg") == {}

    def test_a_door_is_taller_than_the_man_before_it(self):
        """In a comic about a cinema the door reached a man to his knee, and the popcorn machine stood in the hand."""
        for name in ("door", "castle", "popcorn machine", "refrigerator", "school bus"):
            self.assertIn(name, schemes.HUGE)
            self.assertGreaterEqual(schemes.TALL[name], 1.4, name)
        for name in ("egg", "spear", "flag", "teddy bear", "toy train", "cup with straw"):
            self.assertNotIn(name, schemes.HUGE)
        for file in (STAGE / "scheme.js", *STAGE.glob("scheme_*.js")):  # Whoever places a person and a thing himself keeps to it as well.
            text = file.read_text(encoding="utf-8")
            if "S.cast(" not in text:
                self.assertIn("S.real(", text, file.name)

    def test_the_weather_is_drawn_by_every_style(self):
        """Its clouds, rain and snow are pictures in the room of a style, so a style that shows places shows the weather as well."""
        painted = json.loads((STAGE / "painted.json").read_text(encoding="utf-8"))
        for names in places.WEATHER.values():
            for name in names:
                self.assertIn(name, painted)
                self.assertTrue(realistic.find(name, loose=False), name)
        for file in STAGE.glob("scheme_*.js"):
            self.assertIn("S.room(", file.read_text(encoding="utf-8"), file.name)
        self.assertIn(places.plan("park", 1, {"c_season": "tea", "d_time": "tea"})["season"], places.SEASONS)

    def test_what_burst_lies_there_in_pieces(self):
        """Popcorn exploded, and then the picture was empty for the rest of the line."""
        for file in STAGE.glob("scheme_*.js"):
            text = file.read_text(encoding="utf-8")
            self.assertTrue("d.bits" in text or "S.show(" in text or "S.cast(" in text, file.name)

    def test_what_flies_is_known(self):
        import re
        code = (STAGE / "scheme.js").read_text(encoding="utf-8")
        names = re.search(r"FLIES = /\^\((.+?)\)\$/", code).group(1).split("|")
        known = set(json.loads((STAGE / "painted.json").read_text(encoding="utf-8"))) | set(json.loads((STAGE / "things.json").read_text(encoding="utf-8")))
        for name in names:
            self.assertIn(name, known)

    def test_weak_words_are_no_labels(self):
        for word in ("enough", "nobody", "wanted", "without"):
            self.assertIn(word, schemes.LITTLE)

    def test_what_a_line_says_of_two_things_needs_both(self):
        named = lambda word: word.lower() if word.lower() in ("nest", "egg", "griffin") else ""
        assert schemes.apart("The nest is huge and the egg is heavy enough to roll.", "egg", "nest", named)
        assert schemes.apart("People think this heavy egg belongs to a griffin.", "griffin", "egg", named)
        assert not schemes.apart("So the griffin egg is just a big joke about a fake egg.", "egg", "griffin", named)
        assert not schemes.apart("The nest is huge.", "nest", "egg", named)
        assert not schemes.apart("The egg.", "egg", "", named)


if __name__ == "__main__":
    unittest.main()
