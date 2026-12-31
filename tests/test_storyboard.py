"""The storyboard: what each line says that happens, and pictures that show it. Runs without a model: python -m unittest discover -s tests"""
import json
import re
import unittest
from pathlib import Path

from spedicus.agent import cartoon, explain, schemes, shorts, storyboard

STAGE = Path(storyboard.__file__).parent / "stage"
SHOT = {"place": "nowhere", "night": False, "who": "you", "does": "holds", "feels": "happy", "thing": "", "thing_does": "sits", "also": "", "size": "big", "alive": False,
        "camera": "push in", "when": "", "shout": "", "label": ""}


def read(say, last=""):
    say = explain.plain(say)[0]
    return [found[1:] for found in storyboard.read(say, sorted(explain.standing(say)), last)]


class StoryboardTests(unittest.TestCase):
    def test_what_a_line_says_that_happens(self):
        for say, told in {"You hold a griffin egg, and it cracks like a real bird egg.": ("cracks open", "egg", ""),
                          "The nest is huge and the egg is heavy enough to roll.": ("rolls", "egg", ""),
                          "The knife cracks the egg.": ("cracks open", "egg", ""),  # And not the knife.
                          "The bird builds a nest.": ("is built", "nest", ""),
                          "The bread comes out of the oven.": ("comes out", "bread", "oven"),
                          "You drop the phone, and it breaks.": ("breaks", "mobile phone", "")}.items():
            self.assertIn(told, read(say), say)
        self.assertEqual(read("The hot gas gives off light, but it stops glowing the moment the electricity stops."), [("glows", "gas", ""), ("goes dark", "gas", "")])
        self.assertEqual(read("The egg never cracks."), [])
        self.assertEqual(read("But the toaster doesn't burn the bread."), [])
        self.assertEqual(read("They melt.", "candle"), [("melts", "candle", "")])  # Who "they" are, the line before said.
        self.assertEqual(read("Your knife breaks its tiny rooms."), [])  # Nobody can show the rooms, and the knife stays whole.

    def test_what_hangs_is_not_on_the_floor(self):
        for say in ("You walk into a church, and a griffin egg as big as your head hangs there.", "So the egg over your head in the church was real."):
            self.assertIn(("hangs", "egg", ""), read(say), say)
        for say in ("The egg hangs on to its shell.", "The egg never hangs there."):
            self.assertEqual(read(say), [], say)
        for file in ("scheme.js", "act.js"):
            self.assertRegex((STAGE / file).read_text(encoding="utf-8"), r"\bhangs(: \(\) =>|\(g)", file)

    def test_what_a_line_names_without_showing_it(self):
        """The film about the egg of a griffin had a griffin in the church, while he said that only the griffin was missing."""
        topic = explain.headed(sorted(explain.standing("How did people get hold of a griffin egg?")))
        for say, gone in {"A griffin egg as big as your head hangs there.": {"griffin"}, "So the egg was real. Only the griffin was missing.": {"griffin"}, "The gold is gone.": {"gold"},
                          "The griffin guards its young.": set(), "The griffin sits on a griffin egg.": set(), "Those were ostrich eggs.": set()}.items():
            self.assertEqual(explain.unseen(say, ["griffin", "", "egg", "ostrich", "gold", None], topic), gone, say)
        self.assertNotIn("world", explain.SAYING.sub(" ", "It is the rarest thing in the world."))
        self.assertIn("world", explain.SAYING.sub(" ", "The ship sails around the world."))

    def test_every_picture_is_laid_next_to_its_line(self):
        """The film about the egg of a griffin talked about a nest and showed an egg with legs."""
        lines = [{"may": {"egg", "griffin"}, "named": ["griffin", "egg"], "props": ["egg"], "plan": ("cracks open", "egg", ""), "when": "cracks"},
                 {"may": {"nest", "egg"}, "named": ["nest", "egg"], "props": ["nest", "egg"], "plan": ("rolls", "egg", ""), "when": "roll"},
                 {"may": {"nest"}, "named": ["nest"], "props": ["nest"]}, {"may": {"bread", "oven"}, "named": ["bread", "oven"], "plan": ("comes out", "bread", "oven")}]
        shots = [{**SHOT, "thing": "griffin", "thing_does": "runs"}, {**SHOT, "thing": "egg"}, {**SHOT, "thing": "egg", "thing_does": "runs", "also": "dog"}, {**SHOT, "thing": "bread"}]
        changed = storyboard.check(shots, lines, flat=True)
        self.assertEqual([(s["thing"], s["thing_does"], s["also"]) for s in shots], [("egg", "cracks open", "griffin"), ("egg", "rolls", "nest"), ("nest", "runs", ""), ("bread", "comes out", "oven")])
        self.assertEqual([s["does"] for s in shots[:2]], ["holds", "points"])  # An egg cracks in the hand, but what rolls away is not held.
        self.assertEqual(shots[3]["who"], "nobody")
        self.assertIn("took out the egg", changed[2])
        self.assertEqual(storyboard.check(shots, lines, flat=True), [])  # Now all of it is right.

    def test_his_picture_does_not_run_ahead_of_the_line(self):
        film = explain.Film.__new__(explain.Film)
        film.drawn = {}
        lines = [{"say": "Look at the big nest with the egg.", "named": ["nest", "egg"], "board": {"about": "egg", "see": "the egg rolls across the ground"}},
                 {"say": "The egg is heavy enough to roll.", "named": ["egg"]},
                 {"say": "The candle stands by the stove.", "named": ["candle"], "board": {"about": "candle", "see": "the candle melts"}}]
        film.happens(lines, ["nest", "egg", "candle"])
        self.assertEqual([line.get("plan") for line in lines], [None, ("rolls", "egg", ""), ("melts", "candle", "")])
        lines = [{"say": "Then the egg gets really hot.", "named": ["egg"]}, {"say": "The oven bakes the bread.", "named": ["oven", "bread"]}, {"say": "It is a hot day for the egg.", "named": ["egg"]}]
        film.happens(lines, ["egg", "oven", "bread"])
        self.assertEqual([line.get("plan") for line in lines], [("heats up", "egg", ""), ("heats up", "bread", ""), None])
        lines = [{"say": "The hot gas gives off light, but it stops glowing at once.", "named": ["gas"]}]
        film.happens(lines, ["gas"])
        self.assertEqual((lines[0]["plan"], lines[0]["when"]), (("goes dark", "gas", ""), "stops"))

    def test_no_picture_is_shown_twice(self):
        shots = [{**SHOT, "thing": "egg"}, {**SHOT, "thing": "egg"}, {**SHOT, "thing": "egg", "who": "nobody", "does": "stands"}, {**SHOT, "thing": "egg", "who": "nobody", "does": "stands"}]
        self.assertEqual(len(storyboard.fresh(shots)), 2)
        self.assertEqual(len({(s["who"], s["does"], s["camera"]) for s in shots}), 4)

    def test_a_plan_that_goes_round_in_circles_is_none(self):
        class Film(explain.Film):
            def __init__(self, rows):
                self.rows, self.question = rows, "How?"

            def ask(self, *more):
                return {"scenes": self.rows}
        steps = ["The gas is in a tube", "It glows"]
        rows = [{"a_who": w, "b_does": d, "c_new": "Something."} for w, d in (("You", "flip a switch."), ("The power", "races through the gas."), ("Gas", "The gas gets hit and lights up."), ("The Tube", "bends into a letter."))]
        self.assertEqual(storyboard.planned(Film(rows), 4, steps, "You flip a switch.")[0], ("You", "You flip a switch.", "Something."))
        self.assertIn("3. The gas gets hit and lights up. New: Something.", storyboard.told(storyboard.planned(Film(rows), 4, steps, "You flip a switch.")))
        self.assertIn("4. The tube bends into a letter. New: Something.", storyboard.told(storyboard.planned(Film(rows), 4, steps, "You flip a switch.")))
        they = [{"a_who": "Old storytellers", "b_does": "they paint a griffin.", "c_new": "Something."}] + rows
        self.assertEqual(storyboard.planned(Film(they), 4, steps, "You flip a switch.")[0][1], "Old storytellers paint a griffin.")
        self.assertEqual(storyboard.planned(Film([rows[0]] * 4), 4, steps, "You flip a switch."), [])

    def test_everything_new_is_drawn_and_heard(self):
        flat, solid = (STAGE / "scheme.js").read_text(encoding="utf-8"), (STAGE / "act.js").read_text(encoding="utf-8")
        for deed in storyboard.NEW:
            self.assertIn(deed, explain.MOVES)
            self.assertIn(deed, explain.Film.sounds)
            for code in (flat, solid):
                self.assertRegex(code, rf"(?m)[ '{{]{re.escape(deed)}'?(?:: \(|\()", deed)
        self.assertEqual(set(storyboard.DEEDS) - set(explain.MOVES), set())  # He says nothing that the stage does not know.
        for style in json.loads((STAGE / "schemes.json").read_text(encoding="utf-8")).values():
            self.assertTrue([n for n, s in style["scenes"].items() if s.get("acts")])

    def test_what_happens_is_not_lost_in_a_scene_that_only_shows_the_thing(self):
        scheme = schemes.ALL["manuscript"]
        shot = {**SHOT, "thing": "egg", "thing_does": "cracks open"}
        for seen in ([], ["page"], ["page", "giant"]):
            for scene in schemes.choices(scheme, shot, "The egg cracks.", seen, lambda word: "", False, True):
                self.assertTrue(scheme["scenes"][scene].get("acts"), scene)


if __name__ == "__main__":
    unittest.main()
