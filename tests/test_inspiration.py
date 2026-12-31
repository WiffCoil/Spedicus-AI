import json
import random
import unittest
from unittest import mock

from spedicus.agent import explain, inspiration, screenplay, stories
from tests.test_agent import Base

TEXT = "Marta had a rooster that could not crow. Every morning she stood on the roof herself and shouted until the village woke up. " * 3
BONES = {"a_who": "a farmer with a silent bird", "b_goes": "wakes everybody in its place and is found out by a neighbor", "c_turn": "it turns out that nobody ever needed the bird"}


class InspirationTests(Base):
    def find(self, idea="", source="", asked="", answer=BONES, seed=1):
        self.asked = []
        return inspiration.find(self.box, lambda role, request, *a, **k: self.asked.append(request) or answer, idea, source, asked, dice=random.Random(seed))

    def test_the_shelf_is_whole(self):
        self.assertGreater(len(inspiration.SHELF), 35)
        for book in inspiration.SHELF:
            self.assertEqual(set(book), {"title", "by", "year", "goes", "turn"})
            self.assertTrue(all(book.values()) and len(book["goes"].split()) <= 35, book["title"])
            self.assertNotIn(book["title"].lower(), book["goes"].lower())
            self.assertIs(inspiration.named(book["title"]), book)
        self.assertEqual(len({b["title"] for b in inspiration.SHELF}), len(inspiration.SHELF))

    def test_what_the_user_wants(self):
        for asked, source in (("make a reddit story", "reddit"), ("animate an AITA post", "reddit"), ("get ideas from old books and animate one", "books"), ("make a story based on a fairy tale", "books"),
                              ("animate a story about a dog", ""), ("a story about a girl who reads books", ""), ("make a series in 5 parts", "")):
            self.assertEqual(inspiration.wanted(asked), source, asked)

    def test_an_old_book_gives_the_plot_and_is_named(self):
        idea, source = self.find(source="books")
        book = next(b for b in inspiration.SHELF if b["title"] in source)
        self.assertIn(book["turn"], idea)
        self.assertNotIn(book["title"], idea)
        self.assertEqual(self.asked, [])
        idea, source = self.find("a ghost", "books")
        self.assertRegex(idea.lower(), "ghost")
        idea, source = self.find("a dentist on the moon", "books")
        self.assertTrue(idea.startswith("a dentist on the moon. It goes like this: "))
        self.assertIn("Guy de Maupassant", self.find(source="The Necklace")[1])

    def test_no_book_twice_until_most_were_there(self):
        seen = [inspiration.from_shelf(self.box.home, dice=random.Random(n))[1] for n in range(len(inspiration.SHELF) - 4)]
        self.assertEqual(len(set(seen)), len(seen))
        (self.box.home / inspiration.FILE).write_text('{"books": 7}', encoding="utf-8")
        inspiration.from_shelf(self.box.home)
        inspiration.from_quarrel(self.box.home, keep=False)
        self.assertNotIn("reddit", json.loads((self.box.home / inspiration.FILE).read_text(encoding="utf-8")))

    def test_a_quarrel_is_made_up_and_says_i(self):
        idea, source = self.find("a story", "reddit")
        self.assertTrue(any(idea.startswith(q) for q in inspiration.QUARRELS))
        self.assertIn('says "I"', idea)
        self.assertIn("nobody's post", source)
        self.assertTrue(self.find("my neighbor's parrot insults me", "reddit")[0].startswith("my neighbor's parrot insults me."))
        self.assertEqual(stories.fitting(idea, random.Random(1))[0]["kind"], "quarrel")

    def test_reddit_itself_is_not_read(self):
        with mock.patch.object(inspiration.web, "read", side_effect=AssertionError("It must not be read.")):
            with self.assertRaisesRegex(ValueError, "copy the text"):
                self.find(source="https://www.reddit.com/r/stories/comments/1")

    def test_of_a_text_only_the_bones_are_taken(self):
        idea, source = self.find(source=TEXT)
        self.assertIn("nobody ever needed the bird", idea)
        self.assertNotRegex(idea, "Marta|rooster")
        self.assertIn("words and the people are new", source)
        with self.assertRaisesRegex(ValueError, "could not make out"):  # Sentences of the text are not taken over.
            self.find(source=TEXT, answer={**BONES, "b_goes": "a rooster that could not crow every morning she stood on the roof"})
        self.assertEqual(len(self.asked), 3)
        with self.assertRaises(ValueError):
            self.find(source=TEXT, answer=None)
        (self.box.folder / "old.txt").write_text("word " * 20000 + TEXT, encoding="utf-8")
        self.assertIn("farmer", self.find(source="old.txt")[0])
        self.assertLess(len(self.asked[0].split()), 1800)  # A few pages of a long book.

    def test_a_book_that_he_does_not_have_is_looked_up(self):
        self.box.online = True
        with mock.patch.object(inspiration.web, "search", return_value=("", [("Moby", "https://a.example/x", "")])), mock.patch.object(inspiration.web, "read", return_value=("", "", "Moby Dick is a whale. " * 40)):
            self.assertIn("Moby Dick", self.find(source="Moby Dick")[1])
        self.box.online = False
        with self.assertRaisesRegex(ValueError, "do not know"):
            self.find(source="Moby Dick")

    def test_he_looks_around_by_himself_only_if_nobody_said_anything(self):
        sources = {self.find("a story", seed=n)[1][:12] for n in range(30)}
        self.assertGreater(len(sources), 8)
        self.assertIn("", sources)
        for idea in ("a mouse and a cat", "a bedtime story"):
            self.assertEqual({self.find(idea, seed=n) for n in range(9)}, {(idea, "")})

    def test_the_film_says_where_the_idea_is_from(self):
        ideas = []
        with mock.patch.object(screenplay.Play, "make", autospec=True, side_effect=lambda film, idea, *a: ideas.append(idea) or (self.root, {"title": "T", "lines": []}, 60)):
            worked, text = self.box.run("animate_story", {"ideas_from": "The Necklace"})
            self.assertTrue(worked, text)
            self.assertIn("The idea comes from \"The Necklace\"", text)
            self.assertIn("cheap fake", ideas[0])
            self.box.run("animate_story", {"story": "Ada ran.\n" * 9, "ideas_from": "books"})
        self.assertEqual(ideas[1], "a story")  # A story that is there needs no idea.


class AnimalTests(Base):
    def test_an_animal_fact_is_one_that_was_checked(self):
        for asked, about in (("make a video with an animal fact", "animal"), ("bee facts", "bee"), ("a fact about crows", "crow"), ("make a video about sea animals", ""), ("a video about animals that glow", ""), ("facts about Rome", ""), ("a cartoon about a goat", "")):
            self.assertEqual(explain.about_animals(asked), about, asked)
        animals = {q for q, c in explain.CARDS.items() if "animal" in c}
        self.assertGreater(len(animals), 30)
        told = [explain.own_idea(self.root, about="animal") for _ in animals]
        self.assertEqual(set(told), animals)
        self.assertEqual(explain.own_idea(self.root, about="animal"), "")  # Then he looks for a new one.
        self.assertNotIn(explain.own_idea(self.root), animals)

    def test_he_tells_one_of_them_when_he_is_asked(self):
        topics = []
        with mock.patch.object(explain.Film, "make", autospec=True, side_effect=lambda film, topic, *a, **k: topics.append(topic) or (self.root, {"title": "T", "lines": []}, 30)):
            for asked, topic in (("make a video about bee facts", "bees"), ("make a video with an animal fact", "animals"), ("make a video about how ants sleep", "how ants sleep")):
                self.box.asked = asked
                self.box.run("make_short", {"topic": topic})
        self.assertEqual(explain.CARDS[topics[0]]["animal"], "bee")
        self.assertIn("animal", explain.CARDS[topics[1]])
        self.assertEqual(topics[2], "how ants sleep")


if __name__ == "__main__":
    unittest.main()
