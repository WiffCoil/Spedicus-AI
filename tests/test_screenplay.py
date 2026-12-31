import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from spedicus.agent import addons, cartoon, checkup, continuity, folk, guests, llm, loop, progress, screenplay, shorts, stories, tools
from tests.test_agent import Base

LAMP = """The Last Lamp

Ida kept the lighthouse alone, and every night she wound up the old clock that turned the lamp.
"You could buy a new one," said her nephew Ben. "This one belongs in a museum."
"It has never stopped," said Ida.
That night a storm took the power. The lamp went dark.
Ben ran up the stairs. "There is a ship out there!" he shouted.
Ida shook the clock. A spring had snapped.
"We need something that pulls," she said, and she looked around.
Ben took off his red suspenders. "Will these do?"
Ida tied them to the wheel. The clock ticked. The lamp turned.
In the morning the captain stood at the door with a fish as long as his arm.
"Who do I thank?" he asked.
Ida pointed at Ben, who held up his trousers with both hands."""
PIP = """Pip was a mouse who lived behind the oven of a restaurant. He wanted to taste the blue cheese on the top shelf, because his grandfather had talked about it until his last day.
But the shelf was high, and under it slept Gustav the cat.
One night Pip climbed up the curtain, but it tore, and he fell right onto Gustav's nose.
Gustav opened one eye. "You have ten seconds," he said.
"Wait," squeaked Pip. "What do you want most in the world?"
Nobody had ever asked Gustav that. He thought for nine seconds. "Somebody who scratches me behind the left ear," he said. "I cannot reach it."
So Pip scratched. Gustav purred so loudly that the plates rattled on the shelves, and one after the other they moved to the edge.
The cheese moved too. It fell from the top shelf and rolled across the floor until it stopped in front of the two of them.
Pip took a bite and closed his eyes. "Grandfather was right," he said."""


def person(name, kind, what, looks="", **more):
    return {"a_name": name, "b_is": kind, "c_what": what, "d_looks": looks, "build": "average", "cut": "short", "wear": "shirt", "hat": "none", "extra": "none", "skin": "light", "hair": "brown", "top": "blue", "legs": "navy", **more}


KEEPERS = [person("Ida", "old woman", "keeper", hat="police"), person("Ben", "man", "nephew"), person("the captain", "man", "captain", extra="beard")]
ANIMALS = [person("Pip", "animal", "mouse", "small and grey"), person("Gustav", "animal", "cat", "fat and orange")]


def broken(role, request, shape=None, **more):
    raise RuntimeError("The model did not give a usable answer.")


def nonsense(role, request, shape=None, **more):
    """A model that fills in every form with the wrong kind of thing."""
    return "" if not shape else {key: random.choice([None, 7, "x", [None], [{}], [[1]], {"a": 1}, [{"a_name": None, "a_first": "x", "b_say": 3, "a_line": "y"}]]) for key in shape["required"]}


class PlayTests(Base):
    def play(self, given="", people=(), scenes=(), script=(), shots=(), things=(), more=None):
        """A film whose model knows this story. asked: [(what for, the question)]."""
        self.asked, script, shots = [], list(script), list(shots)

        def ask(role, request, shape=None, **how):
            fields = shape["properties"] if shape else {}
            kind = next((k for k, sign in (("who", "people"), ("scenes", "scenes"), ("script", "lines"), ("direct", "shots"), ("title", "a_title")) if sign in fields), "" if shape else "text")
            self.asked.append((kind, request))
            if more and (made := more(kind, request)) is not None:
                return made
            return ({"people": list(people), "things": list(things)} if kind == "who" else {"scenes": list(scenes)} if kind == "scenes" else {"lines": script.pop(0) if script else []} if kind == "script"
                    else {"shots": shots.pop(0) if shots else []} if kind == "direct" else {"a_title": "The Clock", "b_caption": "And you?", "c_hashtags": ["sea", "lamp", "night"]} if kind == "title" else broken(role, request))
        return self.film(ask, given)

    def film(self, ask, given=""):
        temp = Path(tempfile.mkdtemp(dir=self.root))
        film = screenplay.Play(self.box, ask, None, temp)
        film.book, film.drawn, film.given = cartoon.Sketchbook(self.box.home), {}, given
        return film

    def through(self, film, idea="", seconds=75):
        """(lines, shots) without voices and pictures."""
        lines = film.story(idea, seconds)
        cast = film.cast(lines)
        for name in list(cast):
            shapes, known = film.draw_thing(name, cast[name]["looks"], cast[name]["alive"])
            if not shapes or not known and not cast[name]["alive"]:
                cast.pop(name)
        film.gather(lines)
        return lines, film.direct(lines, cast)

    def sound(self, film, lines, shots):
        """What has to be true of every film, whatever the model said."""
        self.assertEqual(len(lines), len(shots))
        self.assertGreaterEqual(len(lines), 2)
        for line, shot in zip(lines, shots):
            self.assertRegex(line["say"], r"\w")
            self.assertTrue(line["who"] == "narrator" or line["who"] in film.who, line)
            self.assertIn(shot["place"], cartoon.PLACES)
            self.assertIn(shot["mood"], screenplay.MOODS)
            self.assertIn(shot["does"], cartoon.ACTS)
            self.assertIn(shot["with_does"], ["", *cartoon.ACTS])
            self.assertIn(shot["thing_does"], cartoon.MOVES)
            self.assertIn(shot["feels"], cartoon.FEELINGS)
            self.assertIn(shot["camera"], [*cartoon.CAMERAS, "close on with"])
            self.assertIn(shot["enters"], ("", "who", "with", "both"))
            self.assertIn(shot["leaves"], ("", "who", "with", "both"))
            self.assertIn(shot["cut"], ("", "fade", "wipe"))
            self.assertLessEqual(len(shot["caption"]), 24)
            self.assertIn(shot["who"], [*film.people])
            self.assertNotEqual(shot["who"], shot["with"])
            self.assertIn(shot["thing"], ["", *film.there])
            self.assertTrue(shot["speaker"] in ("narrator", "thing") or shot["speaker"] in (shot["who"], shot["with"]), shot)  # Who stands on the right may speak too, so that nobody changes sides.
            if shot["speaker"] == "thing":
                self.assertEqual((shot["thing"], shot["alive"]), (line["who"], True))
        json.dumps(shots)
        by_scene = {}
        for line, shot in zip(lines, shots):
            by_scene.setdefault(line["scene"], set()).add((shot["place"], shot["mood"], shot["night"]))
        self.assertTrue(all(len(kinds) == 1 for kinds in by_scene.values()))  # Nobody jumps to another place in the middle of a scene.
        self.assertLessEqual(sum(bool(s.get("big")) for s in shots), 1)

    # Taking a story apart

    def test_what_is_told_and_what_is_said(self):
        film = self.play(LAMP, KEEPERS)
        lines = film.story("", 75)
        said = [(l["who"], l["say"]) for l in lines]
        for one in (("ben", "You could buy a new one. This one belongs in a museum."), ("ida", "It has never stopped."), ("ben", "There is a ship out there!"), ("ida", "We need something that pulls."), ("narrator", "She looked around."),
                    ("ben", "Will these do?"), ("captain", "Who do I thank?")):
            self.assertIn(one, said)
        self.assertFalse([say for _, say in said if "said" in say or "shouted" in say or '"' in say])  # One hears who speaks.
        self.assertEqual(film.title, "The Last Lamp")
        self.assertEqual([k for k, _ in self.asked], ["who", "scenes"])  # A story that fits is filmed word for word, without another question.

    def test_who_speaks_when_nobody_says_so(self):
        film = self.play("", [person("Ada", "girl", "girl"), person("Tom", "old man", "neighbor")])
        film.crew()
        told = ['"Where is my goat?" asked Ada.', '"On the roof."', '"Again?"', 'Tom shrugged. "She likes the view."', '"Come down!" shouted the driver from the street.', 'Ada read the sign "Closed" on the door.', 'Then Ada said, "Good night."']
        film.text = "\n".join(told)
        film.meet()
        units = film.turns(told)
        self.assertEqual([u["who"] for u in units], ["ada", "tom", "ada", "narrator", "tom", "narrator", "narrator", "ada"])
        self.assertEqual(units[5]["say"], "Come down! shouted the driver from the street.")  # There is no driver in this film.
        self.assertIn("sign Closed on", units[6]["say"])

    def test_any_shape_of_text_is_read(self):
        title, told = screenplay.tidy("# The Goat\r\n\r\n**Chapter 1**\r\n\r\nAda had a goat\r\nthat ate hats.\r\n\u201cStop!\u201d said Ada.\r\n\r\nThe End")
        self.assertEqual((title, told), ("The Goat", ["Ada had a goat that ate hats.", '"Stop!" said Ada.']))
        self.assertEqual(screenplay.tidy("'Stop it,' said Ada. The goat's hat was Ada's.")[1], ['"Stop it," said Ada. The goat\'s hat was Ada\'s.'])

    def test_long_sentences_become_two_pictures(self):
        parts = screenplay.halves("Mara tied two scarves around her head and pushed the door open with her shoulder until the snow fell into the hall.")
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(3 < len(p.split()) <= screenplay.TELLS_MOST for p in parts))
        self.assertEqual(" ".join(parts).replace(",", ""), "Mara tied two scarves around her head and pushed the door open with her shoulder until the snow fell into the hall.")

    # Who is in it

    def test_everybody_keeps_a_name_a_look_and_a_voice(self):
        film = self.play(LAMP, KEEPERS)
        film.story("", 75)
        self.assertEqual(list(film.who), ["ida", "ben", "captain"])
        looks = film.folk.own
        self.assertEqual((looks["ida"]["age"], looks["ida"].get("hat")), ("old", None))  # She is no police officer.
        self.assertEqual(len({l["top"] for l in looks.values()}), 3)  # All three were told to be blue.
        voices_ = [v for v, _ in film.voicing.values()]
        self.assertEqual((len(set(voices_)), "heart" in voices_), (3, False))
        self.assertFalse((self.box.home / "people.json").exists())  # The next story has another Ida.

    def test_what_the_story_says_about_a_look_counts_more(self):
        self.assertEqual({k: folk.told_look("The girl with the red hair wore a yellow raincoat and glasses.")[k] for k in ("hair", "top", "wear", "extra")}, {"hair": "red", "top": "yellow", "wear": "coat", "extra": "specs"})
        look = folk.made_up({"extra": "beard", "hat": "police", "skin": "green", "wear": "space", "hair": 7}, "girl", "Ada ran home.")
        self.assertEqual((look["age"], look["extras"], look.get("hat"), look["skin"], look["wear"]), ("kid", ["lash"], None, folk.SKINS["tan"], "jacket"))
        twins = folk.told_apart({n: folk.made_up({"top": "red"}, "boy") for n in "abcd"}, {"b": {"top": "red"}})
        self.assertEqual(twins["b"]["top"], folk.CLOTHS["red"])
        self.assertEqual((len({t["top"] for t in twins.values()}), len({(t.get("cut"), t.get("hair")) for t in twins.values()})), (4, 4))

    def test_only_people_of_the_story_come_in(self):
        film = self.play(LAMP, [person("Mara", "woman", "baker"), person("Ida", "man", "keeper"), person("", "thing", ""), person("Ben", "thing", "nephew")])
        film.story("", 75)
        self.assertNotIn("mara", film.who)
        self.assertEqual(film.who["ida"]["is"], "woman")  # The story calls her she all the time.
        film = self.play("Lena ran home. \"Look!\" said Lena. Grandpa opened the door and looked up at the roof for a long time. \"A kite,\" said Grandpa.", [person("Lena", "girl", "girl"), person("Grandpa", "old man", "grandfather")])
        film.story("", 40)
        self.assertEqual(list(film.who), ["lena", "grandpa"])
        self.assertNotIn("grandpa", film.folk.own)  # He is there already.

    # Cutting it down

    def test_a_long_story_keeps_its_people_order_and_end(self):
        scenes = [{"a_first": 1, "b_place": "restaurant", "c_night": False, "d_mood": "curious", "e_caption": ""}, {"a_first": 5, "b_place": "restaurant", "c_night": True, "d_mood": "tense", "e_caption": "One night"}]
        script = [[{"a_who": "narrator", "b_say": "You sneak through the kitchen."}, {"a_who": "narrator", "b_say": "Mara runs to the shop."}],
                  [{"a_who": "narrator", "b_say": "Pip the mouse lived behind the oven."}, {"a_who": "narrator", "b_say": "He wanted to taste the blue cheese on the top shelf."}, {"a_who": "narrator", "b_say": "Under it slept Gustav the cat."}],
                  [{"a_who": "narrator", "b_say": "One night Pip climbed up the curtain and fell onto Gustav's nose."}, {"a_who": "Gustav", "b_say": "You have only ten seconds!"}, {"a_who": "Pip", "b_say": "What do you want most in the world?"},
                   {"a_who": "Gustav", "b_say": "Somebody who scratches me."}, {"a_who": "narrator", "b_say": "So Pip scratched, and the cheese fell from the shelf."}]]
        film = self.play(PIP, ANIMALS, scenes, script)
        lines = film.story("", 45)
        asked = [r for k, r in self.asked if k == "script"]
        self.assertIn('talks to "you"', asked[1])
        self.assertIn(("cat", "You have ten seconds."), [(l["who"], l["say"]) for l in lines])  # As it is written, and not nearly so.
        self.assertIn("right", lines[-1]["say"])  # The end was missing, so the last line of the story is there.
        self.assertFalse([l for l in lines if "Mara" in l["say"] or "You sneak" in l["say"]])

    def test_without_an_answer_the_best_lines_of_the_story_are_taken(self):
        film = self.film(broken, PIP)
        lines = film.story("", 40)
        self.assertLess(sum(map(screenplay.cost, lines)), 52)
        self.assertEqual(lines[0]["say"][:3], "Pip")
        self.assertEqual(lines[-1]["say"], "Grandfather was right.")
        story = " ".join(shorts.bare(PIP).split())
        self.assertTrue(all(shorts.bare(part) in story for l in lines for part in shorts.split_script(l["say"])))
        self.assertEqual({w["is"] for w in film.who.values()}, {"animal"})  # Pip was a mouse.

    def test_scenes_that_make_no_sense_are_put_right(self):
        row = {"a_first": 1, "b_place": "the lighthouse", "c_night": "yes", "d_mood": "funny", "e_caption": "Mara comes back"}
        film = self.play(LAMP, KEEPERS, [{**row, "a_first": 3}, {**row, "a_first": 2}, {**row, "a_first": 900}, {**row, "a_first": 9, "b_place": "roof", "d_mood": "tense", "e_caption": "This card is much too long for a scene"}])
        film.story("", 75)
        self.assertEqual([(s["from"], s["caption"]) for s in film.scenes], [(0, ""), (4, "That night"), (8, ""), (17, "In the morning")])  # Two of them it did not see, but the story says that time has passed.
        self.assertEqual((film.scenes[2]["place"], film.scenes[2]["mood"]), ("roof", "tense"))
        self.assertIn(film.scenes[0]["place"], cartoon.PLACES)

    # What is seen

    def test_a_line_shows_what_it_says(self):
        self.assertEqual([screenplay.first_of(screenplay.ACTED, say)[0] for say in ("Ida ran up the stairs.", "She did not run.", "He fell asleep.", "Ben gave her the key.", "Tom was hiding.", "He slammed the door.", "She shook the clock.")],
                         ["runs", "", "sleeps", "gives", "hides", "locks the door", ""])
        row = {"a_line": 1, "b_who": "Ben", "c_does": "sleeps", "d_feels": "happy", "e_with": "Ida", "f_with_does": "stands", "g_thing": "clock", "h_thing_does": "explodes", "i_camera": "close on with"}
        film = self.play(LAMP, KEEPERS, [{"a_first": 1, "b_place": "living room", "c_night": True, "d_mood": "tense", "e_caption": ""}], shots=[[{**row, "a_line": n} for n in range(1, 11)], [{**row, "a_line": n} for n in range(1, 11)]])
        lines, shots = self.through(film)
        self.sound(film, lines, shots)
        by = {l["say"]: s for l, s in zip(lines, shots)}
        self.assertEqual((by["Ben ran up the stairs."]["who"], by["Ben ran up the stairs."]["does"]), ("ben", "runs"))
        self.assertEqual(({by["It has never stopped."]["who"], by["It has never stopped."]["with"]}, by["It has never stopped."]["speaker"]), ({"ida", "ben"}, "ida"))
        self.assertEqual((by["Ida shook the clock."]["who"], by["Ida shook the clock."]["thing"]), ("ida", "clock"))
        self.assertNotIn("explodes", [s["thing_does"] for s in shots])
        self.assertNotIn("sleeps", [s["does"] for s in shots])
        self.assertEqual(len([k for k, _ in self.asked if k == "direct"]), sum(-(-sum(l["scene"] == n for l in lines) // screenplay.AT_ONCE) for n in {l["scene"] for l in lines}))

    def test_who_is_told_something_does_not_say_it(self):
        lines, _ = self.through(self.play('Ida kept the lamp.\nBen came in.\n"Whoever screams is the thief," she told Ben.\n"Not me," he said to Ida.', KEEPERS))
        self.assertEqual([l["who"] for l in lines if "thief" in l["say"] or "Not me" in l["say"]], ["ida", "ben"])

    def test_red_faces_do_not_walk_and_what_is_gone_is_not_seen(self):
        first = lambda say: screenplay.first_of(screenplay.ACTED, say)[0]
        for say, act in (("Her face went red, and she screamed.", "panics"), ("She took a big bite.", "eats"), ("Ben crawled under the counter.", "hides"), ("Ben went home.", "walks")):
            self.assertEqual(first(say), act, say)
        lines, shots = self.through(self.play("Ida kept the lamp.\nIda put the lamp on the table.\nIt was gone by ten.\nIda looked for Ben, and Ben laughed.", KEEPERS))
        self.assertEqual((shots[2]["thing"], shots[2]["who"]), ("", "ida"))

    def test_it_is_dark_when_the_lights_go_out(self):
        self.assertTrue(continuity.re.search(continuity.NIGHT, "The lamps went out.", continuity.re.I))
        self.assertFalse(continuity.re.search(continuity.NIGHT, "Ben went out.", continuity.re.I))

    def test_what_two_do_together(self):
        first = lambda say: screenplay.first_of(screenplay.ACTED, say)[0]
        for say, act in (("Ida danced with Ben.", "dances with"), ("They argued about the clock.", "argues"), ("Ben snatched the clock.", "pulls away"), ("Ida crept up the stairs.", "sneaks"), ("Ben whispered to Ida.", "whispers"),
                         ("Ida waved at the ship.", "waves"), ("Everybody danced.", "cheers"), ("The waves were high.", ""), ("Ben walked home.", "walks")):
            self.assertEqual(first(say), act, say)
            self.assertIn(act or "stands", cartoon.ACTS)
        lines, shots = self.through(self.play("Ida kept the lamp.\nBen came in.\nIda danced with Ben.\nBen climbed up to the lamp, and Ida laughed.", KEEPERS))
        dance = next(s for s, l in zip(shots, lines) if "danced" in l["say"])
        self.assertEqual((dance["does"], {dance["who"], dance["with"]}), ("dances with", {"ida", "ben"}))

    def test_animals_act_and_talk(self):
        film = self.play(PIP, ANIMALS)
        lines, shots = self.through(film)
        self.sound(film, lines, shots)
        by = {l["say"]: s for l, s in zip(lines, shots)}
        self.assertEqual((by["You have ten seconds."]["thing"], by["You have ten seconds."]["speaker"], by["You have ten seconds."]["also"], by["You have ten seconds."]["who"]), ("cat", "thing", "mouse", "nobody"))
        self.assertTrue(all(l["feels"] for l in lines if l["who"] != "narrator"))  # For the voice, since nobody else's face is seen.

    def test_a_new_scene_says_where_it_is(self):
        scenes = [{"a_first": 1, "b_place": "living room", "c_night": False, "d_mood": "calm", "e_caption": "The lighthouse"}, {"a_first": 5, "b_place": "living room", "c_night": True, "d_mood": "tense", "e_caption": "That night"},
                  {"a_first": 17, "b_place": "hallway", "c_night": True, "d_mood": "upbeat", "e_caption": ""}]
        film = self.play(LAMP, KEEPERS, scenes)
        lines, shots = self.through(film)
        self.sound(film, lines, shots)
        self.assertEqual([(s["cut"], s["caption"]) for s, l, b in zip(shots, lines, [None, *lines]) if not b or l["scene"] != b["scene"]], [("", "The lighthouse"), ("fade", "That night"), ("wipe", ""), ("fade", "In the morning")])
        self.assertEqual(sum(bool(s["caption"]) for s in shots), 3)
        big = [n for n, s in enumerate(shots) if s.get("big")]
        self.assertTrue(big and len(shots) // 2 <= big[0] < len(shots) - 1)

    def test_a_turn_of_the_mood_tears_nothing_apart(self):
        scenes = [{"a_first": n, "b_place": "living room", "c_night": True, "d_mood": mood, "e_caption": ""} for n, mood in ((1, "calm"), (6, "tense"), (15, "upbeat"))]
        film = self.play(LAMP, KEEPERS, scenes)
        lines, shots = self.through(film)
        self.sound(film, lines, shots)
        self.assertEqual([l["say"].split(",")[0] for l, s in zip(lines, shots) if s["cut"]], ["That night a storm took the power.", "In the morning the captain stood at the door with a fish as long as his arm."])
        self.assertEqual(list(dict.fromkeys(s["mood"] for s in shots)), ["calm", "tense", "upbeat"])

    def test_a_scene_is_directed_when_its_first_line_is_reached(self):
        """So that the film can be watched while the rest of it is made."""
        film = self.play(LAMP, KEEPERS, [{"a_first": 1, "b_place": "living room", "c_night": False, "d_mood": "calm", "e_caption": ""}, {"a_first": 5, "b_place": "roof", "c_night": True, "d_mood": "tense", "e_caption": ""}])
        lines, seen, before = film.story("", 75), [], cartoon.Cartoon.shot
        cast = {n: t for n, t in film.cast(lines).items() if n == "clock"}
        film.gather(lines)
        with mock.patch.object(cartoon.Cartoon, "shot", lambda *args: seen.append(sum(k == "direct" for k, _ in self.asked)) or before(*args)):
            film.direct(lines, cast)
        self.assertEqual((seen[0], seen[4]), (1, 2))

    # What a real small model and real stories look like

    def heard(self, story, people=(), **more):
        """[(who, what)] of a story, with nothing but the people from the model."""
        self.last = self.play(story, people, **more)
        return [(l["who"], l["say"]) for l in self.last.story("", 150)]

    def test_who_says_it_with_any_verb_and_any_name(self):
        said = self.heard('The knight came to the cave of Smolder the dragon.\n"Halt!" boomed the knight. "I want gold."\n"Do you have cheese?" the dragon inquired hopefully.\n"Pardon?" he stammered.\n"A pickle," grinned Smolder, holding his belly.\n'
                          '"I know one," said Mrs. Brown.\n"You came," said Dr. Hale, the doctor of the village.\n"Me too," said Dr. Hale, who came every day.',
                          [person("Smolder", "animal", "dragon", "green"), person("knight", "man", "knight"), person("Mrs. Brown", "woman", "cook"), person("Doctor Hale", "man", "doctor")])
        self.assertEqual(said[1:], [("knight", "Halt! I want gold."), ("dragon", "Do you have cheese?"), ("knight", "Pardon?"), ("dragon", "A pickle."), ("narrator", "Smolder was holding his belly."), ("mrs brown", "I know one."),
                                    ("hale", "You came."), ("hale", "Me too."), ("narrator", "Hale came every day.")])

    def test_quotes_of_every_kind(self):
        people = [person("Finn", "boy", "boy"), person("Rosa", "woman", "captain")]
        for story in ("Finn saw a light. \u2018You\u2019re late,\u2019 said Rosa. \u2018Look,\u2019 he said, \u2018it\u2019s the harbor.\u2019", "Finn saw a light.\n\"You're late\", said Rosa.\n\"Look\" he said, \"it's the harbor.\"",
                      "NARRATOR: Finn saw a light.\n\n**ROSA:** (angry) You're late.\n\nFINN: Look, it's the harbor.", "Title: The Light\nCharacters: Finn, Rosa\n\nNarrator: Finn saw a light.\nRosa: \"You're late.\"\nFinn: \"Look, it's the harbor.\""):
            said = [(who, say.replace("Look. It's", "Look, it's")) for who, say in self.heard(story + "\n\nThe boat stopped. The gulls sang. The wind slept.", people)][:3]
            self.assertEqual(said, [("narrator", "Finn saw a light."), ("rosa", "You're late."), ("finn", "Look, it's the harbor.")], story)
        self.assertEqual(self.last.title, "The Light")
        self.assertEqual(self.heard("Finn saw it.\n" + '"' * 9 + " Rosa ran home. " + '"' * 8 + "\nFinn slept. He woke. He ate.", people)[1][1], "Rosa ran home.")

    def test_names_that_the_model_writes_differently(self):
        story = 'Captain Rosa sailed with her grandfather Otto and with Zo\u00eb.\n"Land!" said Zo\u00eb.\n"Good," said the captain.\nGrandpa laughed. "At last," he said.\n"Come," Rosa said.'
        want = [("captain rosa", "Good."), ("otto", "At last."), ("zoe", "Land!")]
        for names in (("The Captain Rosa", "OTTO", "Zo\u00eb (a girl)"), ("captain rosa.", "Grandfather Otto", '"zo\u00eb"'), ("Captain Rosa", "Otto, the grandfather", "Zo\u00eb Smith")):
            said = self.heard(story, [person(names[0], "Woman", "captain"), person(names[1], "old man", "grandfather"), person(names[2], "girl", "girl"), person("Grandpa", "old man", "grandfather"), person("N/A", "none", "none"), person("Bob", "man", "hunter")])
            self.assertEqual(sorted(s for s in said if s in want), want, said)
            self.assertEqual(list(self.last.who), ["captain rosa", "otto", "zoe"])  # Nobody twice, and nobody whom the story does not know.
            self.assertNotIn("Friday", self.last.names())
        self.assertTrue(any("Bob" in odd for odd in self.last.odd))

    def test_two_with_the_same_first_name(self):
        said = self.heard('Anna Berg baked bread. Anna Klein baked cakes.\n"Which Anna?" asked Anna Berg.\n"Not me," said Anna Klein.', [person("Anna Berg", "woman", "baker"), person("Anna Klein", "woman", "baker")])
        self.assertEqual([who for who, _ in said[2:]], ["anna berg", "anna klein"])
        self.assertEqual(self.last.named("Anna Klein ran."), ["anna klein"])

    def test_somebody_gets_a_name_later(self):
        self.heard('A stranger came to old Marta. She gave him soup.\n"I will call you Winter," said Marta.\nWinter stayed. Winter chopped wood. Marta was glad.', [person("the stranger", "man", "stranger"), person("Marta", "old woman", "innkeeper")])
        self.assertEqual({k: (w["names"], w["is"]) for k, w in self.last.who.items()}, {"stranger": (["stranger", "Winter"], "man"), "marta": (["Marta"], "old woman")})  # "gave him" does not make her a man.

    def test_a_story_about_you_and_one_about_me(self):
        said = self.heard('You wake up and your shadow is gone.\nYou look under the bed.\n"Shadow?" you call.\n"I quit," says the shadow.\nYou run after it.', [person("shadow", "thing", "shadow", "black")])
        self.assertEqual([who for who, _ in said], ["narrator", "narrator", "you", "shadow", "narrator"])
        said = self.heard('I found a robot. It was small.\n"Are you okay?" I asked.\n"Battery low," it said.\nI took it home.', [person("I", "girl", "girl"), person("robot", "thing", "robot", "grey")])
        self.assertEqual([who for who, _ in said if who != "narrator"], ["you", "robot"])
        self.assertEqual(self.last.who["you"]["is"], "girl")

    def test_two_who_only_talk_take_turns(self):
        said = self.heard('"Who ate my cake?"\n\n"Not me."\n\n"There are crumbs on your nose, Biscuit."\n\n"Those are old crumbs."', [person("Biscuit", "animal", "dog", "brown")])
        self.assertEqual([who for who, _ in said], ["you", "dog", "you", "dog"])

    def test_a_forgotten_ghost_speaks_for_itself(self):
        said = self.heard('Jonna opened the wardrobe.\n"It is dark," whispered the ghost.\nBolo the bear slept. Bolo snored.', [person("Jonna", "girl", "girl"), person("Bolo", "man", "man")])
        self.assertIn(("ghost", "It is dark."), said)
        self.assertEqual(self.last.who["bear"]["is"], "animal")

    def test_numbers_that_a_small_model_writes(self):
        for given, count, want in (([0, 1, 2], 3, [1, 2, 3]), (["1", "2", "3"], 3, [1, 2, 3]), ([1, 1, 1], 3, [1, 2, 3]), ([None, None], 3, [1, 2]), ([2, 3], 3, [2, 3]), ([1, 2, 2, 9], 3, [1, 2, 0, 0]), ([], 3, []), ([True, "x", {}], 2, [1, 2, 0])):
            self.assertEqual(screenplay.numbered(given, count), want, given)
        film = self.play(LAMP, KEEPERS, scenes=[{"a_first": "0", "b_place": "The Kitchen", "c_night": "true", "d_mood": "Tense", "e_caption": "N/A"}, {"a_first": "3", "b_place": "street", "c_night": False, "d_mood": "sad", "e_caption": "null"}])
        film.story("", 75)
        self.assertEqual([(s["from"], s["place"], s["night"], s["mood"], s["caption"]) for s in film.scenes[:2]], [(0, "kitchen", True, "tense", ""), (3, "street", False, "sad", "")])

    def test_text_without_any_commas_is_cut_too(self):
        parts = screenplay.halves("word " * 90)
        self.assertLess(max(len(p.split()) for p in parts), 26)
        self.assertEqual(sum(len(p.split()) for p in parts), 90)

    def test_a_lamp_that_goes_out_takes_nobody_along(self):
        film = self.play("Runa sat in the cave. Runa ate bread.\nTheir lamp went out.\nThe hat flew off.\nThen Runa went away.", [person("Runa", "woman", "climber")])
        lines, shots = self.through(film)
        self.assertEqual([bool(s["leaves"]) for s in shots], [False, False, False, False, True])

    # When something breaks

    def test_a_lost_connection_costs_no_film(self):
        asked = []

        def gone(role, request, shape=None, **more):
            asked.append(1)
            raise llm.ModelError("Lost contact with Ollama")
        film = self.film(gone, PIP)
        folder, script, *_ = self.make(film, "", 75, "heart", "auto")
        self.assertEqual(len(asked), screenplay.DEAF)  # Every further try would only take time.
        self.assertGreater(len(script["lines"]), 5)
        self.assertTrue(any("Lost contact" in note for note in film.notes))
        self.assertIn("NO ANSWER", (folder / "how-it-was-written.txt").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(shorts.ShortError, "Lost contact"):
            self.make(self.film(gone), "a goat", 75, "heart", "auto")

    def test_a_film_that_breaks_off_leaves_its_notes(self):
        def broke(*args):
            raise ValueError("No space left.")
        for private in (False, True):
            if private:
                self.box.start_private()
            with mock.patch.object(cartoon.Cartoon, "film", broke), self.assertRaisesRegex(Exception, "No space left"):
                self.make(self.play(LAMP, KEEPERS), "", 75, "heart", "auto")
            file = self.box.folder / "Shorts" / "how-it-was-written (no film).txt"
            self.assertEqual(file.is_file(), not private)
            if not private:
                text = file.read_text(encoding="utf-8")
                self.assertTrue("No space left" in text and "What the model answered" in text and "ida: Ida" in text, text)
        self.box.end_private()

    def test_stop_at_every_question(self):
        for at in range(1, 6):
            self.box.stopping.clear()

            def stops(kind, request):
                if len(self.asked) == at:
                    self.box.stopping.set()
                    raise RuntimeError("Stopped by the user.")
            with self.assertRaisesRegex(shorts.ShortError, "Stopped"):
                self.make(self.play(LAMP, KEEPERS, more=stops), "", 75, "heart", "auto")
            self.assertEqual(len(self.asked), at)
        self.box.stopping.clear()

    # Whatever the model says

    def test_a_film_comes_out_of_any_answer(self):
        random.seed(3)
        for ask in (broken, *[nonsense] * 12):
            for story in (LAMP, PIP, "It rained. The street was empty. A door opened.\nNobody came out.\nThen the rain stopped, and a bird sang on the wire until the sun was up again."):
                film = self.film(ask, story)
                lines, shots = self.through(film)
                self.sound(film, lines, shots)
                self.assertTrue(film.wrap("", lines)["title"])

    def test_stopping_stops_it(self):
        film = self.play(LAMP, KEEPERS)
        self.box.stopping.set()
        with self.assertRaises(shorts.ShortError):
            film.story("", 75)

    def test_a_story_without_words_in_it_is_refused(self):
        with self.assertRaises(shorts.ShortError):
            self.film(lambda role, request, shape=None, **more: "..." if not shape else {}).story("a goat", 75)

    def test_a_story_that_is_much_too_long(self):
        film = self.film(broken, "\n".join(f"Ada carried box number {n} up to the roof, because the river rose." for n in range(400)))
        lines = film.story("", 60)
        self.assertIn("too long for one film", film.notes[0])
        self.assertLess(sum(map(screenplay.cost, lines)), 80)

    # The whole way

    def test_he_writes_one_and_films_it(self):
        told = ("Ada wanted to bring her goat to the fair, because the goat had saved the farm. But the bridge was closed, so they walked through the river. The goat ate the map. Because of that they lost the way, and it got dark. "
                "Ada had an old bell in her bag from the start. So she rang the bell, and the goat followed the sound of the other goats to the fair, and Ada won nothing but a hat, which the goat ate.")
        story = '"Today you win a prize," said Ada, and she put the old bell into her bag.\nThe goat ate her hat.\nThe bridge was closed. Ada pulled the goat through the river.\n"Where is the map?" asked Ada. The goat chewed.\nIt got dark in the forest. Ada rang the bell.\n' \
                'Far away, other goats answered.\nThe goat ran, and Ada ran behind it.\nAt the fair a judge gave Ada a new hat. "Do not eat it," said Ada.\nThe goat looked at the hat.'
        film = self.play("", [person("Ada", "girl", "girl"), person("goat", "animal", "goat", "white")], more=lambda kind, request: (told if "tell a friend" in request else story) if kind == "text" else None)
        lines, shots = self.through(film, "a girl brings her goat to the fair")
        self.sound(film, lines, shots)
        self.assertEqual([k for k, _ in self.asked][:6], ["text", "", "", "text", "who", "scenes"])  # What leads to what, and what everybody expects.
        self.assertIn("filmed like this", self.asked[3][1])
        self.assertLessEqual(film.calls, 14)

    def test_a_written_story_that_cannot_be_filmed_is_written_again(self):
        tries = ["Ada went. " * 3, "Mara the baker fed her grandmother's old jar of dough, as she did every night. " + "Ada walked. " * 40]
        told = "Ada wanted to sell her boat, because she needed money for the roof. But nobody came. So she painted it red, and the paint ran in the rain, because she had bought the cheap one. Then a boy asked for a ride. So she took him across the lake for a coin, and the next day ten people stood at the water, and she fixed the roof."
        asked = []

        def ask(role, request, shape=None, **more):
            if shape:  # What leads to what: no usable answer, and then the telling stays.
                return {}
            asked.append(request)
            return told if "tell a friend" in request else tries.pop(0)
        self.assertNotIn("Mara", stories.Teller(self.box, ask).film("a woman sells her boat", 120))
        self.assertIn("Tell all of it", asked[2])
        self.assertEqual(stories.Teller(self.box, broken).film("a boat", 120), "")

    def test_the_example_can_be_taken_apart(self):
        film = self.play(stories.FILMED, [person("Mara", "woman", "baker"), person("Nell", "woman", "sister"), person("Tom", "old man", "shopkeeper")])
        said = [(l["who"], l["say"]) for l in film.story("", 90)]
        self.assertEqual([w for w, _ in said if w != "narrator"], ["nell", "mara", "tom", "mara", "nell"])
        self.assertEqual(cartoon.line_fault(said[-1][1]), "")

    def make(self, film, *args):
        """Film.make with everything that needs a large download left out. Returns what it returns and the jobs."""
        jobs = []

        def work(folder, worker, *files, **more):
            job = json.loads(Path(files[0]).read_text(encoding="utf-8"))
            jobs.append((worker, job))
            if worker == "voice":
                return json.dumps([{"lasts": 2.0, "pauses": []} for _ in job["lines"]])
        with mock.patch.object(addons, "work", work), mock.patch.object(type(film), "_addon", lambda self_, name: self.root), mock.patch.object(type(film), "_program", lambda self_: "ffmpeg"), \
                mock.patch.object(type(film), "inspect", lambda self_, video, length: length), mock.patch.object(type(film), "_ffmpeg", lambda self_, *a: (self_.temp / "video.mp4").write_bytes(b"film")):
            return (*film.make(*args), jobs)

    def test_a_whole_film(self):
        film = self.play(LAMP, KEEPERS)
        folder, script, length, jobs = self.make(film, "", 75, "george", "auto", "My channel")
        self.assertEqual(script["title"], "The Last Lamp")
        self.assertIn("Ida kept the lighthouse", (folder / "story.txt").read_text(encoding="utf-8"))
        voice, stage = (next(job for name, job in jobs if name == kind) for kind in ("voice", "stage"))
        self.assertEqual((voice["lines"][-1], voice["cast"][0]), ("The end.", ["george", 1]))
        self.assertNotIn("george", [v for (v, _), l in zip(voice["cast"], script["lines"]) if l["who"] != "narrator"])
        self.assertLessEqual({"ida", "ben", "captain"}, set(stage["people"]))
        self.assertEqual((stage["puppets"], len(stage["shots"]), stage["shots"][-1]["end"]), ({}, len(stage["timeline"]), "My channel"))
        self.assertEqual(film.topic, "The Last Lamp")
        notes = (folder / "how-it-was-written.txt").read_text(encoding="utf-8")
        self.assertIn("Ida: It has never stopped.", notes)
        self.assertIn("side: ben stays on the left and ida on the right", notes)

    def test_the_hero_is_seen_at_the_end_and_the_sea_when_it_is_heard(self):
        film = self.play(LAMP, KEEPERS)
        jobs = self.make(film, "", 75, "george", "auto")[-1]
        shots = next(job for name, job in jobs if name == "stage")["shots"]
        self.assertEqual((shots[-1]["end"], shots[-1]["who"], shots[-1]["thing"]), ("THE END", "ida", ""))
        inside = {"b_place": "living room", "c_night": True, "e_caption": ""}
        for last, place in (("Out on the sea, a horn blew twice.", "harbor"), ("Outside the wind howled.", "street"), ("Nothing moved.", "living room")):
            film = self.play(f"Ida shook the clock.\nBen ran up the stairs.\nIda laughed.\nBen fell asleep.\n{last}", KEEPERS, [{"a_first": 1, "d_mood": "tense", **inside}, {"a_first": 5, "d_mood": "curious", **inside}],
                             shots=[[], [{"a_line": 1, "b_who": "nobody"}]])
            shots = self.through(film)[1]
            self.assertEqual((shots[-1]["who"], shots[-1]["place"], shots[0]["place"]), ("nobody", place, "living room"))

    def test_a_voice_that_does_not_exist_is_told_at_once(self):
        with self.assertRaises(shorts.ShortError):
            self.play(LAMP).make("", 75, "elvis", "auto")
        self.assertEqual(self.asked, [])

    # The tool

    def tool(self, asked="", **args):
        """What the tool hands to the film."""
        made, self.box.asked = {}, asked

        def make(film, idea, seconds, voice, music, channel=""):
            made.update(given=film.given, idea=idea, seconds=seconds, voice=voice)
            film.who = {"ida": {"names": ["Ida"], "alive": False}}
            return self.root, {"title": "T", "lines": [{"say": "Hello.", "who": "ida"}, {"say": "The end.", "who": "narrator"}]}, 40.0
        with mock.patch.object(screenplay.Play, "make", make):
            worked, text = self.box.run("animate_story", args)
        return worked, text, made

    def test_the_tool_takes_an_idea_a_file_or_a_text(self):
        (self.box.folder / "The Last Lamp.txt").write_text(LAMP, encoding="utf-8")
        worked, text, made = self.tool(idea="a goat")
        self.assertTrue(worked and "Ida: Hello." in text, text)
        self.assertEqual((made["given"], made["idea"], made["seconds"], made["voice"]), ("", "a goat", 75, "heart"))
        for story in ("The Last Lamp.txt", "The Last Lamp", LAMP):
            self.assertEqual(self.tool(idea="the lamp", story=story, seconds=500)[2]["given"].strip(), LAMP.strip())
        self.assertEqual(self.tool(idea="x", story="x\n" + LAMP, seconds=500)[2]["seconds"], 150)
        worked, text, _ = self.tool(idea="the lamp", story="No such.txt")
        self.assertFalse(worked)
        self.assertIn("no file", text)
        (self.box.folder / "book.pdf").write_bytes(b"%PDF")
        self.assertFalse(self.tool(idea="", story="book.pdf")[0])
        self.assertTrue(self.tool(idea="")[2]["idea"])  # He thinks one up, or looks into an old book; see inspiration.py.
        self.assertEqual(self.tool(idea=None, story=None, seconds="60 seconds", voice=None, music=None, channel=None)[2]["seconds"], 60)
        self.assertEqual(self.tool(idea=LAMP)[2]["given"].strip(), LAMP.strip())  # In the wrong field.
        for story in ("the last lamp", '"The Last Lamp.txt"', "the_last_lamp.md"):
            self.assertEqual(self.tool(story=story)[2]["given"].strip(), LAMP.strip(), story)
        self.assertEqual(self.tool(idea="The Last Lamp.txt")[2]["given"].strip(), LAMP.strip())
        (self.box.folder / "caf\u00e9 & co.txt").write_bytes("The caf\u00e9 closed.".encode("cp1252"))
        (self.box.folder / "wide.txt").write_bytes("The caf\u00e9 closed.".encode("utf-16"))
        (self.box.folder / "empty.txt").write_text("")
        self.assertEqual({self.tool(story=s)[2]["given"] for s in ("caf\u00e9 & co.txt", "wide.txt")}, {"The caf\u00e9 closed."})
        self.assertIn("is empty", self.tool(story="empty.txt")[1])
        long = "\u00e9" * 240  # Too long for the name of a file.
        self.assertEqual(self.tool(story=long)[2]["given"], long)

    def test_now_animate_it(self):
        with mock.patch.object(stories.Teller, "make", lambda *args: ("The Last Lamp", LAMP.partition("\n\n")[2])):
            worked, text = self.box.run("write_story", {"idea": "a lighthouse"})
        self.assertIn('animate_story with story="The Last Lamp.txt"', text)
        self.assertTrue(self.tool(idea="the story")[2]["given"].startswith("The Last Lamp\n\nIda kept"))
        self.assertEqual(self.tool(idea="a story about a goat")[2]["given"], "")
        self.box.start_private()
        self.assertEqual(self.tool(idea="the story")[1][:6], "Made a")
        self.assertIsNone(self.box.told)  # A private chat knows nothing of the others.
        self.box.end_private()

    def test_a_private_film_leaves_nothing(self):
        self.box.start_private()
        film = self.play(LAMP, KEEPERS)
        before = {p for p in self.box.home.rglob("*") if "private" not in p.parts}
        folder, *_ = self.make(film, "", 75, "heart", "auto")
        self.assertTrue(folder.is_relative_to(self.box.folder))
        self.assertEqual({p for p in self.box.home.rglob("*") if "private" not in p.parts}, before)
        self.assertEqual(film.book.file.parent, film.temp)
        self.box.end_private()

    def test_what_the_user_wished_for_is_known(self):
        roles = []
        film = self.film(lambda role, *more, **how: roles.append(role) or broken(role, *more), PIP)
        self.box.facts = lambda: ["Their stories should end happily.", "Their dog is called Bo."]
        self.make(film, "", 40, "heart", "auto")
        self.assertTrue(any("end happily" in role for role in roles))
        self.assertFalse(any("Bo." in role for role in roles))

    def test_everybody_who_lists_the_tools_knows_it(self):
        self.assertIn("animate_story", loop.LONG & loop.ONLINE_TOOLS)
        self.assertIsInstance(checkup.limits(checkup.CASES[0])("animate_story", {}), str)
        self.assertEqual(len(progress.Job(self.box.home, "animate_story", {"seconds": 75}).hears("4. Directing line 2 of 9.")["steps"]), 9)
        guest = guests.GuestToolbox(self.root / "guest", self.root / "shared", None, "Kim")
        self.assertNotIn("animate_story", [s["function"]["name"] for s in guest.specs])


if __name__ == "__main__":
    unittest.main()
