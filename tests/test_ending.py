import json
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import ending, shorts, stories, tools

STORY = ("Every night somebody stole a loaf from Otto the baker. The mayor gave him a big dog against thieves. But in the morning another loaf was gone, and the dog slept beside the oven. "
         "So Otto hid behind the flour with a broom. At midnight the door opened, and he hit the thief on the head. It was the mayor, with a loaf under his arm.")
OLD = "It was the mayor, with a loaf under his arm."
GUESSES = ["The thief is the mayor, and he has a loaf under his arm.", "Otto catches the thief with his broom."]
SLEEP = "The dog opened the oven, pushed a loaf to every thief and held out its paw for the money of the baker."


class EndingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.box, self.asked = tools.Toolbox(Path(temp.name) / "work", Path(temp.name) / "home", online=False), []

    def turn(self, ends, guesses=GUESSES, idea="a baker and a thief", story=STORY):
        def ask(role, request, shape, **more):
            self.asked.append(request)
            made = guesses if "items" in shape["properties"]["ends"] and shape["properties"]["ends"]["items"].get("type") == "string" else ends if not isinstance(ends, list) else [{"a_thing": "", "b_believed": "", "c_end": e} if isinstance(e, str) else e for e in ends]
            if made is None:
                raise RuntimeError("The model did not give a usable answer.")
            return json.loads(json.dumps({"ends": made}))
        self.asked.clear()
        return ending.turn(stories.Teller(self.box, ask), story, idea)

    def test_the_end_that_everybody_expects_gives_way(self):
        told, turned = self.turn(["The mayor went home.", SLEEP, "Otto baked."])
        self.assertEqual(shorts.split_script(told), [*shorts.split_script(STORY)[:-1], SLEEP])
        self.assertEqual((turned["old"], turned["new"]), (OLD, SLEEP))
        self.assertNotIn(OLD, self.asked[0])  # He has to guess it.
        self.assertIn(GUESSES[0], self.asked[1])

    def test_a_good_end_stays(self):
        for guesses in (["Otto buys a cat.", "The dog runs away."], [], None, [3], "x"):
            self.assertEqual(self.turn(["The mayor went home to his cat."], guesses), (STORY, None))

    def test_what_comes_from_nowhere_is_no_surprise(self):
        for bad in ("Konrad had stolen every loaf of the baker with his dog.", "Luckily the dog gave every loaf back to the baker.", "Otto woke up, and the dog and the thief and the loaf were only a dream.",
                    "Otto and the dog and the mayor hugged.", "Loaf.", "", None, 7):
            self.assertEqual(self.turn([bad] * 4), (STORY, None), bad)
        for broken in (None, "x", [None], [[]], []):
            self.assertEqual(self.turn(broken), (STORY, None))

    def test_who_says_how_it_ends_or_wants_it_gentle_gets_that(self):
        for idea in ("a baker who catches the mayor in the end", "a story with a thief, and it ends with a wedding", "a bedtime story about a baker"):
            self.assertEqual(self.turn([SLEEP], idea=idea), (STORY, None))
            self.assertEqual(self.asked, [])

    def test_the_writer_uses_it_and_a_next_chapter_does_not(self):
        def ask(role, request, shape, **more):
            if "ends" not in shape["properties"]:
                raise RuntimeError("no")
            return {"ends": GUESSES if "guess right" in role else [{"a_thing": "dog", "b_believed": "", "c_end": SLEEP}]}
        teller = stories.Teller(self.box, ask)
        self.assertTrue(teller.hang(STORY, "a baker and a thief", 2).endswith(SLEEP))
        self.assertEqual(teller.turned["old"], OLD)
        self.assertEqual(teller.hang(STORY, "a baker and a thief", 2, "What happened before."), STORY)
        self.assertEqual(teller.hang(STORY, "a baker and a thief", 2, wishes="gentle, please"), STORY)
        self.assertIsNone(teller.turned)


if __name__ == "__main__":
    unittest.main()
