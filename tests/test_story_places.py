"""Stories go to castles, caves and ships. Every such place must be painted, offered to the model, and found by the words of a line."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from spedicus.agent import cartoon, explain, sound

STAGE = Path(cartoon.__file__).parent / "stage"
ROOMS = (STAGE / "rooms.js").read_text(encoding="utf-8")
THERE = [
    ("The king sat on his throne.", "castle"), ("A castle! Finally!", "castle"), ("Something growls in the cave.", "cave"),
    ("You climb the mountain.", "mountain"), ("The whole village is asleep.", "old village"), ("The lighthouse goes dark.", "harbor"),
    ("A storm hits the ship.", "ship"), ("The pirate ship sails across the sea.", "ship"), ("The ship leaves the harbor.", "harbor"),
    ("You run down the long hallway.", "hallway"), ("You climb up to the attic.", "attic"), ("The librarian is furious.", "library"), ("You sell it at the market.", "market"),
    ("You ride a sled down the hill.", "snow"), ("You are lost in the desert.", "desert"), ("You sit around the campfire in the woods.", "campfire"),
    ("The swamp starts to bubble.", "swamp"), ("You go to the supermarket.", "shop"), ("You swim to the island.", "sea"), ("A bear lives in the woods.", "forest")]
NOWHERE = [
    "You train every single day.", "The captain of the team is angry.", "You shuffle the deck of cards.", "It starts to snow.",
    "You stall for time.", "The crew laughs at you.", "The tower of plates wobbles.", "You are deserted by your friends.", "The marketing was great.", "You harbored a grudge.", "Everybody aboard the plane claps."]


class StoryPlacesTests(unittest.TestCase):
    def test_every_place_is_painted_offered_and_has_something_to_put_things_on(self):
        stands = re.search(r"const ON=\{.*?\};", ROOMS, re.S)[0]
        for place in cartoon.FAR:
            with self.subTest(place):
                self.assertIn(place, cartoon.PLACES)
                self.assertRegex(cartoon.DIRECT, rf"\b{place}\b")
                self.assertRegex(ROOMS, rf"(?m)^\s*(?:{place}|'{place}')\(T,d,k\)\{{")
                if place != "train":  # There a small table is right. Elsewhere things would stand on a kitchen table.
                    self.assertRegex(stands, rf"\b{place}'?:'")

    def test_a_line_takes_the_story_there(self):
        for line, place in THERE:
            with self.subTest(line):
                self.assertEqual(cartoon.place_of(line), place)

    def test_a_word_with_another_meaning_takes_nobody_anywhere(self):
        for line in NOWHERE:
            with self.subTest(line):
                self.assertEqual(cartoon.place_of(line), "")

    def test_films_that_explain_keep_their_own_places(self):
        # Their stage is another one. A cave that is only painted here would be an empty room there.
        self.assertEqual(len(set(explain.PLACES)), len(explain.PLACES))
        self.assertEqual([p for p in cartoon.FAR if p in explain.PLACES and p not in explain.DESIGNED], [])
        self.assertLessEqual(set(explain.HINTS), set(explain.PLACES))

    def test_a_door_is_seen_and_heard_in_the_same_places(self):
        seen = re.search(r"const INDOORS=new Set\(\[(.*?)\]", (STAGE / "play.js").read_text(encoding="utf-8"))[1]
        self.assertEqual(set(re.findall(r"'([^']+)'", seen)), sound.INDOORS)
        self.assertIn("tower room", sound.INDOORS)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_rooms_are_valid_javascript(self):
        self.assertEqual(subprocess.run(["node", "--check", str(STAGE / "rooms.js")], capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
