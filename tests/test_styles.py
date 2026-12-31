import re
import tempfile
import unittest
from unittest import mock

from spedicus.agent import cartoon, explain, loop, shorts, stage_worker, styles
from tests.test_agent import Base


class StyleTests(Base):
    def test_every_style_has_a_title_of_its_own(self):
        titles, names = [s["title"] for s in styles.ALL], [n for s in styles.ALL for n in styles.names(s)[1:]]
        self.assertEqual(len(titles), len({styles.plain(t) for t in titles}))
        self.assertEqual(sorted(n for n in names if names.count(n) > 1), [])  # No word may mean two styles.
        for style in styles.ALL:
            self.assertIs(styles.find(style["title"]), style)
            self.assertIn(style["title"], styles.told())

    def test_every_style_can_be_drawn_and_has_its_lettering(self):
        looks = (styles.STAGE / "paints.js").read_text(encoding="utf-8")
        drawn = set(re.findall(r"^    (\w+): \{(?:hold|text|wear)", looks, re.M))
        self.assertEqual(drawn, {s["id"] for s in styles.ALL} - {"studio", "film", "super"})
        for style in styles.ALL:
            if job := styles.job(style):
                self.assertIn(job["family"].encode("utf-16-be"), (styles.FONTS / job["font"]).read_bytes())
        self.assertEqual({f.name for f in styles.FONTS.glob("*.ttf")}, {s["font"] for s in styles.ALL if "font" in s} | {"UnifrakturCook.ttf"})  # The last one is the title of the medieval book.

    def test_a_style_is_found_by_what_people_call_it(self):
        for said, title in (("in the neon style", "Neon sign"), ("pixel art", "Old video game"), ("Clay", "Clay"), ("a claymation look", "Clay"), ("origami", "Folded shapes"), ("super toon", "Super toon")):
            self.assertEqual((styles.find(said) or {}).get("title"), title, said)
        self.assertIsNone(styles.find("something nice"))

    def test_a_film_about_paper_is_not_made_of_paper(self):
        for said, title in (("Make a 30 second video about bees in the neon sign style", "Neon sign"), ("make a video in watercolor about rain", "Watercolor"), ("a chalkboard style video on gravity", "Chalkboard"),
                            ("Make a video about how paper is made", None), ("why do balloons pop?", None), ("a video about stained glass", None), ("a video about people in shadows", None)):
            self.assertEqual((styles.wanted(said) or {}).get("title"), title, said)
        for said in ("do the medieval one", "medieval please", "use medieval", "make it medieval", "make it look medieval", "make a medieval video about griffins", "in the midevil style", "do it in the medival version", "I want the medieval book"):
            self.assertEqual((styles.wanted(said) or {}).get("title"), "Medieval book", said)
        for said in ("make a video about medieval knights", "make a video about a paper boat", "make a video about clay pots", "how do I use glass?", "do you want a balloon", "a video about using a pencil"):
            self.assertIsNone(styles.wanted(said), said)

    def test_the_words_on_the_film_match_its_style(self):
        voice = [{"lasts": 2.0, "pauses": []}]
        for style in styles.ALL:
            text = shorts.captions(["Big news today."], voice, look=style)
            self.assertIn(f"Style: Words,{style.get('family', 'Arial Black')},", text)

    def make(self, asked="", **args):
        """The film that make_short starts, without making it."""
        self.box.asked = asked
        with mock.patch.object(explain.Film, "make", autospec=True, side_effect=lambda film, *a, **k: films.append(film) or (self.root, {"title": "T", "lines": []}, 30)):
            films = []
            worked, text = self.box.run("make_short", {"topic": "bees", **args})
        return films, text

    def test_the_film_is_made_in_the_style_that_was_asked_for(self):
        for asked, args, title in (("make a video about bees", {}, "Medieval book"), ("make a 3D video about bees", {}, "Studio 3D"), ("make a video about bees in the neon sign style", {}, "Neon sign"), ("", {"style": "Clay"}, "Clay")):
            films, text = self.make(asked, **args)
            self.assertIn(f"Art style: {title}", text)
            self.assertEqual((films[0].style or {}).get("title", "Studio 3D"), title)
        films, text = self.make(style="nonsense")
        self.assertEqual(films, [])
        self.assertIn("Neon sign", text)

    def test_cartoon_people_are_drawn_unless_the_painted_ones_are_wanted(self):
        for asked, args, toon in (("a cartoon about toast", {}, True), ("a cartoon about toast", {"people": "painted film"}, False), ("a cartoon about toast in the painted film style", {}, False), ("", {"people": "super toon"}, True)):
            self.box.asked = asked
            with mock.patch.object(cartoon.Cartoon, "make", autospec=True, side_effect=lambda film, *a, **k: films.append(film) or (self.root, {"title": "T", "lines": []}, 30)):
                films = []
                self.box.run("make_cartoon", {"idea": "burnt toast", **args})
            self.assertEqual(films[0].toon, toon, (asked, args))

    def test_a_real_question_gets_a_video_with_facts(self):
        real = explain.real_question
        for asked in ("make a video How did people get hold of a griffin egg?", "Make me a video about how did people get hold of a griffin egg", "how did people get hold of a griffin egg? Make a video.",
                      "Make the same type of video with how did people get hold of a griffin egg, but instead in the medieval style.", "make a video about how did people get hold of a griffin egg in the medieval book style"):
            self.assertEqual(real(asked).lower(), "how did people get hold of a griffin egg?", asked)
        self.assertEqual(real("Make a video: why was the Great Wall of China built?"), "why was the Great Wall of China built?")
        for asked in ("make a funny cartoon: why does my cat hate me?", "make a video about a goat who eats the homework", "how about a video with a duck?", "make a video, what if the moon fell down?",
                      "a cartoon about toast", "make a video about when I burned the toast and mom came home", "In this town, everybody asks: who took the milk?"):
            self.assertEqual(real(asked), "", asked)
        self.box.asked = "make a video How did people get hold of a griffin egg?"
        with mock.patch.object(self.box, "make_short", return_value="facts") as short, mock.patch.object(cartoon.Cartoon, "make") as made:
            self.assertEqual(self.box.make_cartoon("You steal an egg at school"), "facts")
        self.assertEqual(short.call_args[0][0], "How did people get hold of a griffin egg?")
        made.assert_not_called()

    def test_the_style_the_user_names_is_never_lost(self):
        """Whichever maker, look or style the model picks, the film is in the style that the user named."""
        again, before = "Make the same type of video, but instead in the medieval style.", "make a video How did people get hold of a griffin egg?"
        question = before[13:]
        for asked, earlier, tool, args, topic in (
                ("Make the same type of video with how did people get hold of a griffin egg, but instead in the medieval style.", "", "make_cartoon", {"idea": "a school egg"}, question[0].lower() + question[1:]),
                (again, before, "make_cartoon", {"idea": "a school egg"}, question),
                ("make a video about burnt toast in the medieval style", before, "make_cartoon", {"idea": "burnt toast"}, "burnt toast"),
                ("make a funny cartoon about toast in the medieval style", "", "make_cartoon", {"idea": "burnt toast"}, "burnt toast"),
                (again, before, "make_short", {"topic": "griffin eggs", "style": "Super toon"}, "griffin eggs"),
                (again, before, "make_short", {"topic": "griffin eggs", "style": "Clay"}, "griffin eggs"),
                (again, before, "make_short", {"topic": "griffin eggs", "look": "icons"}, "griffin eggs")):
            self.box.asked, self.box.earlier, films = asked, earlier, []
            with mock.patch.object(explain.Film, "make", autospec=True, side_effect=lambda film, *a, **k: films.append((film, a[0])) or (self.root, {"title": "T", "lines": []}, 30)), \
                    mock.patch.object(cartoon.Cartoon, "make") as made:
                getattr(self.box, tool)(**args)
            made.assert_not_called()
            self.assertEqual((films[0][0].style["title"], films[0][1]), ("Medieval book", topic), (asked, args))

    def test_the_last_question_is_kept_for_the_same_video_once_more(self):
        self.assertEqual(explain.same_again("do it again in the medieval style", "make a video: why do cats purr?"), "why do cats purr?")
        for asked in ("make a video about a goat", "make it again as a funny cartoon"):
            self.assertEqual(explain.same_again(asked, "make a video: why do cats purr?"), "")

    def test_without_a_wish_the_styles_take_turns(self):
        with tempfile.TemporaryDirectory() as home:
            count = 1 + sum(map(styles.has_scheme, styles.ALL))
            seen = [styles.next_one(home)["id"] for _ in range(2 * count)]
            self.assertEqual(seen[:count], seen[count:])
            self.assertEqual(set(seen), {"studio", *(s["id"] for s in styles.ALL if styles.has_scheme(s))})
            self.assertEqual(styles.next_one(home, keep=False), styles.next_one(home, keep=False))

    def test_the_user_can_see_all_styles(self):
        text = self.ok("show_styles")
        self.assertTrue(all(s["title"] in text for s in styles.ALL))
        self.assertEqual(self.box.made[-1].read_bytes(), styles.SHEET.read_bytes())
        self.ok("show_styles")
        self.assertEqual(len(list(self.box.folder.glob("art styles*.jpg"))), 1)

    def test_he_knows_that_one_video_has_one_style(self):
        self.assertIn("{style_rule}", loop.PROMPT)
        self.assertIn("one art style", styles.RULE)
        for text in (cartoon.DIRECT, explain.DIRECT):
            self.assertIn("one art style", text)
        self.assertLess({"looks.js", "paints.js", "brush.js"}, set(stage_worker.FILES))


if __name__ == "__main__":
    unittest.main()
