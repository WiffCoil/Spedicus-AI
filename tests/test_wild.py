"""The animals that stage/wild.js paints: a picture, eyes and a name for each, and the stage shows the picture and not the solid animal."""
import json
import re
import unittest
from pathlib import Path

from spedicus.agent import realistic, silent

STAGE = Path(silent.__file__).with_name("stage")


class Wild(unittest.TestCase):
    def setUp(self):
        self.eyes = json.loads((STAGE / "wild_eyes.json").read_text(encoding="utf-8"))
        self.code = (STAGE / "wild.js").read_text(encoding="utf-8")

    def test_every_animal_that_is_painted_has_its_picture_and_its_eyes(self):
        painted = set(re.findall(r"^    (\w+)\(\) \{", self.code, re.M))
        self.assertEqual(painted, set(self.eyes))
        self.assertGreater(len(painted), 25)
        for name in painted:
            self.assertTrue((STAGE / "real" / f"{name}.webp").is_file(), name)
            self.assertEqual(realistic.find(name, loose=False).stem, name)

    def test_the_living_eyes_are_where_the_painter_put_them(self):
        for name, both in self.eyes.items():
            self.assertEqual(silent.EYES[name], both, name)
            self.assertEqual(len(both), 2, name)
            self.assertLess(both[0][0], both[1][0], name)  # The left one comes first.
            self.assertTrue(all(0 < x < 1 and 0 < y < .65 and .03 < r < .12 for x, y, r in both), name)

    def test_they_look_to_the_right(self):
        self.assertFalse({*self.eyes} & {*silent.LEFT})

    def test_an_art_style_shows_the_painted_animal(self):
        code = (STAGE / "scheme.js").read_text(encoding="utf-8")
        self.assertIn("SCHEME.painted.add(name)", code)
        self.assertIn("beast: true", code)


if __name__ == "__main__":
    unittest.main()
