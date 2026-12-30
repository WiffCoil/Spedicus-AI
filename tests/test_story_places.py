"""Stories go to castles, caves and ships. Every such place must be painted, offered to the model, and found by the words of a line."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from spedicus.agent import cartoon, explain

STAGE = Path(cartoon.__file__).parent / "stage"
ROOMS = (STAGE / "rooms.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("place", cartoon.FAR)
def test_a_story_place_is_painted_offered_and_has_something_to_put_things_on(place):
    assert place in cartoon.PLACES and re.search(rf"\b{place}\b", cartoon.DIRECT)
    assert re.search(rf"(?m)^\s*(?:{place}|'{place}')\(T,d,k\)\{{", ROOMS), "It is not painted."
    stands = re.search(r"const ON=\{.*?\};", ROOMS, re.S)
    assert place == "train" or re.search(rf"\b{place}'?:'", stands[0]), "Things would stand on a kitchen table here."  # A small table is right in a train.


@pytest.mark.parametrize("line, place", [
    ("The king sat on his throne.", "castle"), ("A castle! Finally!", "castle"), ("Something growls in the cave.", "cave"),
    ("You climb the mountain.", "mountain"), ("The whole village is asleep.", "old village"), ("The lighthouse goes dark.", "harbor"),
    ("A storm hits the ship.", "ship"), ("The pirate ship sails across the sea.", "ship"), ("The ship leaves the harbor.", "harbor"),
    ("You climb up to the attic.", "attic"), ("The librarian is furious.", "library"), ("You sell it at the market.", "market"),
    ("You ride a sled down the hill.", "snow"), ("You are lost in the desert.", "desert"), ("You sit around the campfire in the woods.", "campfire"),
    ("The swamp starts to bubble.", "swamp"), ("You go to the supermarket.", "shop"), ("You swim to the island.", "sea"), ("A bear lives in the woods.", "forest")])
def test_a_line_takes_the_story_there(line, place):
    assert cartoon.place_of(line) == place


@pytest.mark.parametrize("line", [
    "You train every single day.", "The captain of the team is angry.", "You shuffle the deck of cards.", "It starts to snow.",
    "You stall for time.", "The crew laughs at you.", "The tower of plates wobbles.", "You are deserted by your friends.", "The marketing was great.", "You harbored a grudge.", "Everybody aboard the plane claps."])
def test_a_word_with_another_meaning_takes_nobody_anywhere(line):
    assert cartoon.place_of(line) == ""


def test_films_that_explain_keep_their_own_places():
    # Their stage is another one. A cave that is only painted here would be an empty room there.
    assert len(set(explain.PLACES)) == len(explain.PLACES)
    assert not [p for p in cartoon.FAR if p in explain.PLACES and p not in explain.DESIGNED]
    assert set(explain.HINTS) <= set(explain.PLACES)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_rooms_are_valid_javascript():
    assert subprocess.run(["node", "--check", str(STAGE / "rooms.js")], capture_output=True).returncode == 0
