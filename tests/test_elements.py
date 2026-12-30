import re
import unittest
from unittest import mock

from spedicus.agent import cartoon, elements, screenplay, silent, styles
from spedicus.agent.series import Shelf
from tests.test_agent import Base
from tests.test_series import IDEA, Told

DREAM = ["Otto fell asleep on the sofa.", "He dreamed that the sofa could swim.", "It swam out to sea with him.", "A whale asked for his ticket.", "Then the doorbell rang.", "Otto opened the door.", "There stood a whale."]


def lines(*said, scenes=None):
    return [{"say": say, "who": "narrator", "scene": (scenes or [0] * len(said))[n]} for n, say in enumerate(said)]


class ElementTests(Base):
    def found(self, said, answer=None, looks=None, scenes=None):
        self.asked = []
        return [(p["first"], p["last"], p["kind"], p["style"]) for p in elements.passages(lines(*said, scenes=scenes), lambda *a: self.asked.append(a) or answer, looks)]

    def test_words_say_where_a_dream_begins_and_ends(self):
        self.assertEqual(self.found(DREAM), [(1, 3, "dream", "watercolor")])
        self.assertEqual(self.found(DREAM, scenes=[0, 0, 0, 1, 1, 1, 1]), [(1, 2, "dream", "watercolor")])

    def test_a_memory_is_over_when_he_speaks_of_this_time(self):
        said = ["Otto sat down.", "Years ago my sister ate my cake.", "So this time I was faster.", "Rosa laughed.", "He left."]
        self.assertEqual(self.found(said), [(1, 1, "memory", "rubber")])
        self.assertEqual(self.found(said, [{"a_first": 2, "b_last": 4, "c_kind": "memory", "d_style": "1930s cartoon"}]), [(1, 1, "memory", "rubber")])

    def test_every_kind_has_words_and_styles_that_work(self):
        for say, kind in (("That night she had a nightmare.", "nightmare"), ("Ida remembered how he laughed.", "memory"), ("Forty years ago the bridge was new.", "memory"), ("The legend says that a dragon sleeps here.", "legend"),
                          ("Tim imagined a shop full of cake.", "imagination"), ("The plan was simple.", "plan"), ("Lou fell into the video game.", "game"), ("The X-ray showed a spoon.", "seen through"), ("The witch cast a spell.", "magic")):
            self.assertEqual(elements.begins(say), kind, say)
        for kind, (_, sign, good) in elements.KINDS.items():
            re.compile(sign)
            self.assertLessEqual(set(good), set(elements.FLAT), kind)
        self.assertLessEqual({s for s, _ in elements.SUITS}, set(elements.FLAT))

    def test_other_sentences_are_not_taken_for_one(self):
        for say in ("She always dreamed of a shop.", "He could not remember when he last ate.", "The game of chess was long.", "Ben had a plan.", "Lou took the plane.", "He made a magic sandwich.", "She forgot the key."):
            self.assertEqual(elements.begins(say), "", say)
        self.assertEqual(self.found(["Years ago Ida lost a ring.", "She looked for it.", "It was gone.", "She cried."]), [])  # That is when the story happens.
        self.assertEqual(self.asked, [])  # And the model is not asked for nothing.

    def test_the_model_chooses_the_style_and_how_far_it_goes_but_not_whether(self):
        row = {"a_first": 2, "b_last": 3, "c_kind": "dream", "d_style": "Stained glass"}
        self.assertEqual(self.found(DREAM, [row]), [(1, 2, "dream", "glass")])
        self.assertEqual(self.found(DREAM, [{**row, "b_last": 7}]), [(1, 3, "dream", "glass")])  # The doorbell ends it.
        self.assertEqual(self.found(DREAM, [{**row, "a_first": 6, "b_last": 7}]), [(1, 3, "dream", "watercolor")])
        for bad in ("x", [None], [{"a_first": "2", "b_last": True, "d_style": 7}], [{**row, "d_style": "Folded shapes"}]):
            self.assertEqual(self.found(DREAM, bad)[0][3], "watercolor", bad)

    def test_the_story_itself_can_ask_for_a_style(self):
        said = ["Ben found a door.", "The legend says that a samurai guards it.", "Ben laughed.", "He knocked.", "It opened.", "He ran."]
        self.assertEqual(self.found(said)[0][2:], ("legend", "woodblock"))
        self.assertEqual(self.found([s.replace("samurai", "king") for s in said])[0][2:], ("legend", "manuscript"))

    def test_most_of_a_film_keeps_the_usual_look(self):
        for said in (["He dreamed that it rained."] * 9, ["The legend says that it rains.", "He dreamed that it rained.", "The plan was bad.", "Ida remembered how it rained.", "He imagined rain."] * 3, DREAM[:3]):
            found = self.found(said)
            self.assertLessEqual(len(found), elements.MOST)
            self.assertLessEqual(sum(b - a + 1 for a, b, *_ in found), .7 * len(said))

    def test_a_memory_looks_the_same_in_every_part_of_a_series(self):
        looks = {}
        first = self.found(DREAM, [{"a_first": 2, "b_last": 3, "c_kind": "dream", "d_style": "Paper cut-out"}], looks)
        self.assertEqual((first[0][3], looks), ("paper", {"dream": "paper"}))
        self.assertEqual(self.found(DREAM, None, looks)[0][3], "paper")

    def test_shots_get_the_look_of_their_line_or_of_the_whole_film(self):
        film = cartoon.Cartoon(self.box, None, None, self.root)
        said, shots = lines(*DREAM), [{} for _ in DREAM]
        said[2]["look"] = "watercolor"
        film.publish(said, shots)
        self.assertEqual([s.get("look") for s in shots], [None, None, "watercolor", None, None, None, None])
        film.overall = elements.FLAT["noir"]
        film.publish(said, shots)
        self.assertEqual({s["look"] for s in shots}, {"noir"})


class AskedTests(Base):
    def style(self, asked="", **args):
        self.box.asked, films = asked, []

        def make(film, *a, **k):
            films.append(film)
            return self.root, {"title": "T", "lines": []}, 60
        with mock.patch.object(screenplay.Play, "make", autospec=True, side_effect=make):
            worked, text = self.box.run("animate_story", {"idea": "a mouse and a cat", **args})
        return (films[0].overall or {}).get("title") if films else None, text

    def test_a_whole_story_in_the_style_that_was_asked_for(self):
        self.assertEqual(self.style()[0], None)
        self.assertEqual(self.style(style="Watercolor")[0], "Watercolor")
        self.assertIn("Art style: Detective comic", self.style("Animate a story about a mouse in the film noir style")[1])
        self.assertEqual(self.style("Animate a story about a man made of clay")[0], None)  # That is he, and not the film.
        self.assertEqual(self.style(style="Super toon")[0], None)

    def test_a_style_that_does_not_work_is_told(self):
        for style in ("Folded shapes", "nonsense"):
            film, text = self.style(style=style)
            self.assertIsNone(film)
            self.assertIn("Watercolor", text)


class SeriesTests(Told):
    def test_a_series_keeps_its_style(self):
        seen = []

        def make(film, *a, **k):
            seen.append(film.overall["id"])
            return Told.filmed(film, *a[:3])
        with mock.patch.object(screenplay.Play, "make", autospec=True, side_effect=make):
            worked, text = self.box.run("make_series", {"idea": IDEA, "parts": 3, "style": "crayon"})
            self.assertTrue(worked, text)
            self.assertTrue(self.box.run("make_series", {"series": "last"})[0])
        self.assertEqual((seen, Shelf(self.box.home).last()["style"]), (["crayon"] * 2, "crayon"))


if __name__ == "__main__":
    unittest.main()
