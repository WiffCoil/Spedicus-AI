"""What critic.py says about pictures. critic_numbers.json was measured in a browser by stage/critic.js: two scenes each, a kitchen by day and a street at night,
in all painted styles, in styles of his own, and ruined on purpose. The rest of the way, from pictures to numbers, needs the browser and is not tested here."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import addons, critic, stage_worker, styles

NUMBERS = json.loads(Path(__file__).with_name("critic_numbers.json").read_text(encoding="utf-8"))
RUINED = {"dark-toon": "dark", "dim-plain": "dark", "pale-toon": "pale", "muddy-plain": "muddy", "onecolor-toon": "muddy", "busy-toon": "busy", "snow-watercolor": "busy", "clash-watercolor": "clash", "clash2-toon": "clash",
          "faceblur-toon": "face", "facenoise-toon": "face", "faceskin-watercolor": "face", "ghost-plain": "actors", "weak-plain": "weak", "flicker-toon": "flicker", "boil-watercolor": "flicker"}
SCORES = ("legible", "color", "calm")


def keys(seen):
    return [fault.split(":")[0] for fault in seen["faults"]]


class CriticTests(unittest.TestCase):
    def test_the_styles_that_people_liked_have_no_fault(self):
        self.assertEqual(set(NUMBERS["good"]), {s["id"] for s in styles.ALL if "font" in s})
        for style in filter(lambda s: "font" in s, styles.ALL):
            seen = critic.judge(NUMBERS["good"][style["id"]], (style["fill"], style["line"]))
            # Each of them is like itself. In the shadow play the faces are black, with dots of light in them.
            self.assertEqual(set(keys(seen)) - {"copy"}, {"face"} if style["id"] == "shadow" else set(), style["id"])
            self.assertEqual(seen["like"][0][0], style["id"])

    def test_every_ruined_picture_gets_its_fault(self):
        self.assertEqual(set(RUINED), set(NUMBERS["ruined"]))
        for name, fault in RUINED.items():
            self.assertIn(fault, keys(critic.judge(NUMBERS["ruined"][name])), name)

    def test_marks_in_order_are_calm_and_a_snowstorm_is_not(self):
        for name, numbers in NUMBERS["own"].items():
            self.assertEqual(critic.judge(numbers)["faults"], [], name)
        wool = NUMBERS["own"]["m-threads"]
        messy = {"pictures": [{**p, "order": .1} for p in wool["pictures"]]}
        self.assertGreater(critic.judge(wool)["calm"], critic.judge(messy)["calm"] + .03)
        self.assertGreater(critic.judge(wool)["calm"], critic.judge(NUMBERS["own"]["rough-dots"])["calm"] + .1)

    def test_no_score_has_an_end_that_good_pictures_reach(self):
        seen = [critic.judge(n) for group in ("good", "own") for n in NUMBERS[group].values()]
        for key in SCORES:
            values = [s[key] for s in seen]
            self.assertLess(max(values), .98, key)
            self.assertGreater(len({round(v, 2) for v in values}), 9, key)

    def test_a_little_better_is_seen_as_better(self):
        numbers = {"pictures": NUMBERS["good"]["toon"]["pictures"], "pairs": []}
        was, better = critic.judge(numbers), copy.deepcopy(numbers)
        for one in better["pictures"]:
            one["actors"]["middle"] *= 1.1
            one["grain"] = [g * .9 for g in one["grain"]]
            one["high"], one["low"] = one["high"] + 2, one["low"] - 2
        now = critic.judge(better)
        for key in SCORES:
            self.assertGreater(now[key], was[key], key)

    def test_letters_that_cannot_be_read(self):
        page = NUMBERS["good"]["line"]
        self.assertIn("text", keys(critic.judge(page, ("#f4eee0", "#ffffff"))))
        self.assertNotIn("text", keys(critic.judge(page, ("#f4eee0", "#1b1230"))))
        self.assertNotIn("text", keys(critic.judge(page, (None, "red"))))  # Then it is taken for the usual white and black.

    def test_every_fault_is_a_sentence_with_a_known_key(self):
        said = [f for group in NUMBERS.values() for n in group.values() for f in critic.judge(n, ("#808080", "#808080"))["faults"]]
        for fault in said:
            self.assertRegex(fault, rf"^({'|'.join(critic.KEYS)}): [A-Z][^:]+\.$")
        self.assertEqual({f.split(":")[0] for f in said}, set(critic.KEYS))
        for key in critic.KEYS:
            self.assertRegex(critic.__doc__, rf"\n    {key} ")

    def test_the_prints_are_there_for_every_painted_style(self):
        known = critic.library()
        self.assertEqual(set(known["styles"]), {s["id"] for s in styles.ALL if "font" in s})
        length = len(critic.fingerprint(NUMBERS["good"]["neon"]["pictures"]))
        self.assertEqual({length}, {len(known["spread"]), *map(len, known["styles"].values())})  # If not, run scripts/style_prints.py.

    def test_a_ruined_or_missing_number_of_faces_and_actors_is_no_fault(self):
        bare = {"pictures": [{k: v for k, v in p.items() if k not in ("faces", "actors", "actors_plain", "plain", "change", "change_fine", "same")} for p in NUMBERS["good"]["paper"]["pictures"]]}
        seen = critic.judge(bare)
        self.assertEqual((seen["faults"], seen["like"], seen["seen"]), ([], [], True))

    def test_the_job_for_the_browser(self):
        jobs = []
        with tempfile.TemporaryDirectory() as folder:
            styled = [Path(folder) / f"still-{n}.jpg" for n in (30, 33, 90)]
            styled[0].with_suffix(".json").write_text('{"heads": []}', encoding="utf-8")

            def stage(job, out):
                jobs.append(job["critic"])
                (out / "critic.json").write_text(json.dumps(NUMBERS["good"]["clay"]), encoding="utf-8")

            seen = critic.look({"styled": styled, "plain": []}, stage=stage)
            self.assertEqual(jobs[0]["pairs"], [[0, 1]])  # The third one is another scene.
            self.assertEqual(jobs[0]["notes"], [{"heads": []}, None, None])
            self.assertEqual(jobs[0]["styled"], [str(p.resolve()) for p in styled])
            self.assertTrue(seen["seen"])

    def test_without_a_browser_he_says_that_he_has_seen_nothing(self):
        def broken(job, out):
            raise addons.AddonError("no browser")

        for seen in (critic.look({"styled": ["a.jpg"], "plain": []}), critic.look({"styled": ["a.jpg"]}, stage=broken), critic.look({"styled": []}, stage=broken)):
            self.assertEqual((seen["seen"], seen["faults"], seen["like"]), (False, [], []))

    def test_what_became_better(self):
        def stage(job, out):
            (out / "critic.json").write_text(json.dumps(NUMBERS["good"]["felt"]), encoding="utf-8")

        before = critic.judge(NUMBERS["ruined"]["dark-toon"])
        seen = critic.look({"styled": ["a.jpg"]}, before, stage)
        self.assertGreater(seen["better"], .2)
        self.assertIn("dark", seen["mended"])
        self.assertEqual(seen["new"], ["copy"])
        self.assertEqual(critic.look({"styled": ["a.jpg"]}, before)["better"], 0)

    def test_the_browser_gets_what_it_needs(self):
        self.assertIn("critic.js", stage_worker.FILES)
        page, script = ((stage_worker.STAGE / name).read_text(encoding="utf-8") for name in ("index.html", "critic.js"))
        self.assertTrue(re.search(r"job\.critic\?\['critic'\]", page))
        for name in ("CRITIC.watch()", "CRITIC.begin()", "CRITIC.note()", "CRITIC.look("):
            self.assertIn(name, page)
            self.assertIn("me." + name[7:].split("(")[0] + " = ", script)


if __name__ == "__main__":
    unittest.main()
