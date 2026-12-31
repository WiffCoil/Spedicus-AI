import datetime
import json
import tempfile
import threading
from pathlib import Path
from unittest import mock

from spedicus.agent import cartoon, screenplay, series, stories
from spedicus.agent.tools import Toolbox
from tests.test_agent import Base
from tests.test_schedule import MONDAY, ScheduleTests
from tests.test_screenplay import person
from tests.test_tiktok import film

IDEA = "a tailor who finds a button that talks"
TOLD = ("Hanno was a tailor, and he wanted to win the prize for the best coat, because his shop was nearly empty. But the last button in his box could talk, and it told lies. It told the mayor that the coat was stolen. "
        "So Hanno sewed its mouth shut, but because of that all the other buttons began to scream. The mayor locked the shop. Hanno climbed back in through the chimney. There he saw that the button had only wanted to go home. "
        "It came from the mayor's own coat, and the mayor had stolen that coat himself. So Hanno let the button talk in front of everybody.")
PLAN = {"a_title": "The Lying Button", "b_people": [{"a_name": "Hanno", "b_who": "a tailor", "c_wants": "to win the prize"}, {"a_name": "Berta", "b_who": "the mayor", "c_wants": "to hide something"}],
        "c_question": "Why does the button lie?", "d_secret": "Berta stole the golden coat from a museum.",
        "e_parts": [{"a_title": "Part 1: The Last Button", "b_happens": "Hanno sews his best coat for the prize and takes the last button from his box. The button talks and insults a customer.", "c_ends": "The button tells Berta that Hanno is a thief."},
                    {"a_title": "The Scream", "b_happens": "Hanno sews the mouth of the button shut, so every other button in the shop screams for help until people come running.", "c_ends": "Berta locks the shop and swallows the key."},
                    {"a_title": "The Chimney", "b_happens": "Hanno climbs through the chimney at night and lets the button talk in front of the whole town. Everybody hears where it comes from.", "c_ends": "Hanno holds up the button, and it fits on the sleeve of Berta."}]}
PARTS = ["""Hanno held his last button up to the lamp. It stuck out its tongue.
"Ugly thumb," said the button.
Hanno dropped it. "You can talk?" he asked.
"Better than you can sew," said the button.
But the prize was tomorrow, and Hanno had no other button.
So he sewed it onto the coat and pulled the thread tight.
A customer came in and touched the sleeve.
"Wash your hands," said the button. The customer ran away.
Then Berta stood in the door with her golden chain.
"Whose coat is this?" asked Berta.
"Stolen!" shouted the button. "Hanno is a thief!" """.strip(),
         """Hanno pushed the coat behind his back, but the button would not stop.
"Thief, thief!" it sang.
So Hanno took his needle and sewed its mouth shut.
Now it was quiet. Berta stepped closer.
Then a box fell off the shelf, and a hundred buttons rolled out.
"Help!" screamed the buttons. "He has a needle!"
People ran out of their houses and looked in at the window.
"They are only buttons," said Hanno.
"I have heard enough," said Berta, and she pushed him into the street.
She locked the shop. She looked at the key for a while.
Then Berta swallowed the key.""",
         """At midnight Hanno climbed into the chimney of his own shop.
He got stuck. "Pull in your stomach," said a small voice below.
Hanno fell into the ashes. The button had bitten through its thread.
"Why do you lie?" asked Hanno.
"I want to go home," said the button. "Nobody ever asks me where that is."
In the morning Hanno stood on the stage without a coat.
"I have only a button," he said, and the whole town laughed.
"Ask her where she got that sleeve," said the button.
Berta hid her arm, but one place on her sleeve was empty.
"That coat hung in a museum," said the button.
Hanno held it up to the sleeve of Berta. It fitted."""]


class Told(Base):
    """With a model that knows one series."""

    def setUp(self):
        super().setUp()
        self.asked, self.texts, self.plan, self.told = [], list(PARTS), PLAN, TOLD
        self.box.asker = self.ask

    def ask(self, role, request, shape=None, **how):
        if shape and "rows" in shape["properties"]:  # What leads to what.
            self.linked = getattr(self, "linked", 0) + 1
            return self.links.pop(0) if getattr(self, "links", None) and shape["properties"]["rows"]["minItems"] == 2 else {}  # 2: the three parts, and not the telling.
        if shape and "ends" in shape["properties"]:  # See test_ending.py.
            return {}
        self.asked.append(request)
        if shape and "e_parts" in shape["properties"]:
            plan = self.plan.pop(0) if isinstance(self.plan, list) else self.plan
            if plan is None:
                raise RuntimeError("The model did not give a usable answer.")
            return plan
        if "tell a friend" in request:
            return self.told
        if "You write part" in request:
            return self.texts.pop(0) if self.texts else ""
        raise RuntimeError("The model did not give a usable answer.")

    def writer(self):
        return series.Writer(self.box, self.ask)

    def made(self, count=3, write=True):
        writer = self.writer()
        there = writer.plan(IDEA, count, 75)
        for number in range(1, count + 1) if write else ():
            writer.write(there, number)
        return there

    @staticmethod
    def filmed(self, topic, seconds, voice, *more, **other):
        """Instead of Play.make: everything about the story, and no pictures."""
        self.known(voice, "auto")
        self.narrator, self.book, self.drawn, self.kept_wishes = voice, cartoon.Sketchbook(self.box.home), {}, ""
        lines = self.story(topic, seconds)
        script = self.wrap(topic, lines)
        folder = film(self.box.folder / "Shorts" / script["title"], facts="This is a made-up story. Nothing in it was looked up.\n").parent
        Told.last = self, lines, script
        return folder, script, 60.0


class SeriesTests(Told):
    def test_parts_that_only_come_and_then_are_planned_once_more(self):
        loose = {"rows": [{"a_from": 1, "b_why": "the coat with the button", "c_link": "BUT"}, {"a_from": 0, "b_why": "", "c_link": "AND THEN"}]}
        self.links = [loose, loose]
        self.made(write=False)
        plans = [a for a in self.asked if "You plan a series" in a]
        self.assertEqual(len(plans), 2)  # And not a third time, though it is no better.
        self.assertIn('Between part 2 and part 3 one can only say "and then"', plans[1])

    def test_the_whole_story_is_planned_before_the_first_part_is_written(self):
        there = self.made()
        self.assertEqual((there["title"], [p["title"] for p in there["parts"]]), ("The Lying Button", ["The Last Button", "The Scream", "The Chimney"]))
        self.assertEqual([p["text"].replace("\n\n", "\n") for p in there["parts"]], PARTS)
        self.assertEqual(len(self.asked), 5)
        self.assertNotIn("What happened before", self.asked[2])
        self.assertIn("It ended with: Berta locks the shop", self.asked[4])
        self.assertIn("Then Berta swallowed the key.", self.asked[4])  # He goes on from the very words.
        self.assertIn("stole the golden coat", self.asked[4])
        self.assertNotIn("stole the golden coat", self.asked[2] + self.asked[3])  # He cannot give away what he does not see.
        self.assertEqual(series.Shelf(self.box.home).find("the lying button"), there)

    def test_a_bad_plan_is_made_again_and_one_made_by_hand_is_the_last_way(self):
        parts = PLAN["e_parts"]
        for bad, why in (({**PLAN, "e_parts": parts[:2]}, "exactly 3"), ({**PLAN, "e_parts": [parts[0], parts[0], parts[2]]}, "nearly the same"), ({**PLAN, "e_parts": [parts[0], {**parts[1], "c_ends": "Hanno and Berta hugged."}, parts[2]]}, "nobody wants to see"),
                         ({**PLAN, "e_parts": [{**parts[0], "c_ends": "Olga lifts her veil."}, *parts[1:]]}, "from the example"), ({**PLAN, "e_parts": [{**parts[0], "b_happens": "Trouble."}, *parts[1:]]}, "too little")):
            self.asked, self.plan = [], [bad, PLAN]
            there = self.made(write=False)
            self.assertIn(why, self.asked[2])
            self.assertEqual(there["parts"][1]["ends"], parts[1]["c_ends"])
        self.plan = [None, None, {"e_parts": "x"}]
        there = self.made(write=False)
        self.assertEqual(len(there["parts"]), 3)
        self.assertIn("Hanno", there["title"])
        self.assertTrue(all(p["ends"] in TOLD for p in there["parts"]))

    def test_a_part_ends_where_one_wants_to_see_the_next(self):
        solved = PARTS[0].rsplit("\n", 1)[0] + "\n\"Mine,\" said Hanno. Berta bought the coat."
        self.texts = [solved, solved, solved]
        there = self.made(write=False)
        text = self.writer().write(there, 1)
        self.assertIn("does not end where it should", self.asked[-1])
        self.assertTrue(text.endswith("The button tells Berta that Hanno is a thief."))  # Never left to luck.

    def test_nothing_is_told_twice_or_too_early_and_nobody_new_comes_in(self):
        there, writer = self.made(), self.writer()
        known = " ".join([TOLD, json.dumps(PLAN), *PARTS])
        self.assertIn("part 1 once more", writer.slips(there, 2, PARTS[0], known))
        self.assertIn("Zora", writer.slips(there, 2, PARTS[1] + " Then came Zora.", known))
        hint = "Hanno saw it: Berta stole the golden coat from a museum. Berta swallowed the key."
        self.assertIn("gives away", writer.slips(there, 2, hint, " ".join([IDEA, *there["people"], PLAN["e_parts"][1]["b_happens"]])))
        self.assertEqual([writer.slips(there, n, PARTS[n - 1], known) for n in (1, 2, 3)], ["", "", ""])

    def test_what_is_written_is_kept_when_it_breaks_off(self):
        there = self.made(write=False)
        self.texts = PARTS[:1]
        writer = self.writer()
        writer.write(there, 1)
        with self.assertRaisesRegex(series.SeriesError, "part 2"):
            writer.write(there, 2)
        again = series.Shelf(self.box.home).last()
        self.assertEqual([bool(p["text"]) for p in again["parts"]], [True, False, False])

    def test_the_same_title_gets_a_number_and_a_broken_file_is_not_written_over(self):
        self.assertEqual([self.made(write=False)["title"] for _ in range(3)], ["The Lying Button", "The Lying Button 2", "The Lying Button 3"])
        file = self.box.home / series.FILE
        file.write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(series.SeriesError, "cannot be read"):
            self.made(write=False)
        self.assertEqual(file.read_text(encoding="utf-8"), "{")

    def test_everybody_looks_and_sounds_the_same_in_every_part(self):
        people = {1: [person("Hanno", "old man", "tailor", hair="black", top="green"), person("Berta", "woman", "mayor", hair="red")],
                  2: [person("Hanno", "boy", "tailor", hair="blond", top="red", skin="dark"), person("Berta", "man", "mayor", hair="white"), person("Otto", "man", "baker", hair="black", top="green")]}
        cast, seen = {}, []
        for number, text in ((1, PARTS[0]), (2, PARTS[1] + "\n\"Quiet!\" said Otto. Otto was a baker. Otto went home.")):
            film_ = screenplay.Play(self.box, lambda role, request, shape=None, **how: {"people": people[number], "things": []} if shape and "people" in shape["properties"] else self.ask(role, request, shape), None, Path(tempfile.mkdtemp(dir=self.root)))
            film_.part = {"number": number, "of": 3, "title": "The Lying Button", "name": "X", "question": "", "cast": cast}
            film_.given, film_.book, film_.drawn = text, cartoon.Sketchbook(self.box.home), {}
            film_.story("", 75)
            seen.append({who["names"][0]: (key, who["is"], film_.folk.own.get(key), film_.voicing[key]) for key, who in film_.who.items()})
            cast = json.loads(json.dumps(cast))  # As from the disk.
        for name in ("Hanno", "Berta"):
            self.assertEqual(seen[0][name], seen[1][name])
        self.assertEqual(seen[1]["Hanno"][1], "old man")
        self.assertIn("Otto", seen[1])
        self.assertEqual(len({v[3] for v in seen[1].values()}), 3)
        self.assertNotEqual(seen[1]["Otto"][2]["top"], seen[1]["Hanno"][2]["top"])
        self.assertIn("Otto", cast)

    def test_each_film_says_which_part_it_is(self):
        with mock.patch.object(screenplay.Play, "make", self.filmed):
            worked, text = self.box.run("make_series", {"idea": IDEA, "parts": "3", "films": 2})
            self.assertTrue(worked, text)
            play, lines, script = Told.last
            self.assertEqual(script["title"], "The Lying Button, part 2 of 3")
            self.assertEqual(lines[0]["say"], "Last time, the button tells Berta that Hanno is a thief.")
            self.assertEqual((play.scenes[0]["caption"], play.ending, play.goodbye("My Channel")["end"], play.topic), ("Part 2", "To be continued.", "TO BE CONTINUED", "The Lying Button"))
            self.assertIn("Part 2 of 3: The Scream.\nWhy does the button lie? Part 3 comes next.", script["caption"])
            self.assertIn("Part 3, The Chimney: written, not filmed", text)
            self.assertEqual(len(self.box.made), 2)
            self.assertIn("Part 1: The Last Button", self.box.said[0])
            worked, text = self.box.run("make_series", {"series": "last"})
            play, lines, script = Told.last
            self.assertEqual((script["title"], play.ending, play.goodbye("")["end"], play.goodbye("My Channel")["end"]), ("The Lying Button, part 3 of 3", "The end.", "THE END", "My Channel"))
            self.assertIn("This is the last part.", script["caption"])
            self.assertNotIn("museum", script["caption"])
            worked, text = self.box.run("make_series", {"series": "lying button"})
            self.assertIn("All parts are filmed", text)
            self.assertEqual(len(self.box.made), 3)

    def test_it_goes_on_after_its_end(self):
        self.made()
        more = [{"a_title": f"New {n}", "b_happens": say, "c_ends": end} for n, say, end in ((1, "Berta escapes from the police with a wagon full of stolen hats and hides in the bakery.", "A hat in the wagon begins to talk."), (2, "Hanno follows the wagon through the snow, because the hat calls his name all night long.", "Hanno puts on the hat."))]
        self.plan, self.texts = {**PLAN, "e_parts": more}, []
        worked, text = self.box.run("make_series", {"series": "The Lying Button", "parts": 2, "films": 0})
        self.assertFalse(worked)  # Nothing usable was written, but the plan is there.
        there = series.Shelf(self.box.home).last()
        self.assertEqual([p["title"] for p in there["parts"]][3:], ["New 1", "New 2"])
        self.assertIn("Plan 2 parts of it, from part 4 on", next(r for r in self.asked if "from part 4" in r))
        self.assertEqual(len(there["people"]), 2)

    def test_not_in_a_private_chat_and_a_wrong_title_is_told(self):
        self.assertIn("no series called Nope", self.box.run("make_series", {"series": "Nope"})[1])
        self.box.start_private()
        self.assertFalse(self.box.run("make_series", {"idea": IDEA})[0])
        with self.assertRaisesRegex(ValueError, "private"):
            self.box.make_series(IDEA)

    def test_what_went_out_is_never_filmed_again(self):
        there = self.made()
        there["parts"][0]["film"] = str(film(self.root / "Shorts" / "One"))
        series.Shelf(self.box.home).save(there)
        self.box._went(Path(there["parts"][0]["film"]), "TikTok", "in the inbox")  # As after "send it to TikTok" in the chat.
        now = series.Shelf(self.box.home).last()
        self.assertEqual((series.to_send(now), series.to_film(now)), (2, 2))
        series.Shelf(self.box.home).save(now)
        Path(now["parts"][0]["film"]).unlink()
        self.assertEqual(series.to_film(series.Shelf(self.box.home).last()), 2)


class PostedTests(ScheduleTests):
    """One part after the other goes out by itself."""

    def setUp(self):
        super().setUp()
        self.runs = []

        def make_series(box, idea="", series_="", films=1, **more):
            shelf = series.Shelf(box.home)
            there = shelf.find(more["series"]) if more.get("series") else self.begin(f"Story {len(shelf.all()) + 1}", "schedule" if box.scheduled else "user")
            self.runs.append((idea, more.get("series", "")))
            number = series.to_film(there)
            path = film(box.folder / "Shorts" / f"{there['title']} {number} {len(self.runs)}", facts="This is a made-up story. Nothing in it was looked up.\n")
            there["parts"][number - 1].update(film=str(path), text="Text.")
            shelf.save(there)
            box.made.append(path)
            return "Made it."
        patch = mock.patch.object(Toolbox, "make_series", make_series)
        patch.start()
        self.addCleanup(patch.stop)

    def begin(self, title, by="user", count=3):
        shelf = series.Shelf(self.box.home)
        there = {"id": title, "title": title, "idea": "x", "by": by, "made": f"2026-12-{10 + len(shelf.all())}", "question": "", "secret": "", "people": [], "cast": {}, "voice": "heart", "music": "auto", "channel": "", "seconds": 75,
                 "parts": [{"title": f"P{n}", "happens": "", "ends": "", "text": "", "film": "", "sent": ""} for n in range(count)]}
        shelf.save(there)
        return there

    def sent(self, title):
        return [bool(p["sent"]) for p in series.Shelf(self.box.home).find(title)["parts"]]

    def test_the_parts_go_out_in_order_and_then_a_new_story_begins(self):
        self.on(kind="series", first=1)
        self.look(0)
        self.look(2)  # The first one still waits, so there is no second one.
        self.assertEqual((self.states(), len(self.runs)), (["waiting"], 1))
        self.assertIn("1 waits", self.plan.saved["note"])
        self.yes(), self.look(2, 19)
        self.assertEqual(self.sent("Story 1"), [True, False, False])
        self.look(4), self.look(7)
        self.assertEqual((self.states(), self.sent("Story 1")), (["posted"] * 3, [True] * 3))
        self.assertEqual(self.runs, [("", ""), ("", "Story 1"), ("", "Story 1")])
        self.look(9)
        self.assertEqual((self.runs[-1], self.sent("Story 2")), (("", ""), [True, False, False]))

    def test_a_part_that_did_not_go_out_holds_up_the_next(self):
        self.on(kind="series", first=3)
        self.look(0), self.look(2)
        self.assertEqual(len(self.runs), 1)
        self.assertIn("part 1 of Story 1 waits for your yes or no", self.plan.saved["note"])
        self.plan.saved["videos"][0]["state"] = "failed"
        self.look(4)
        self.assertEqual(len(self.runs), 1)
        self.assertIn("has not gone out yet", self.plan.saved["note"])

    def test_after_a_no_the_same_part_is_made_again(self):
        self.on(kind="series")
        self.look(0)
        self.yes(yes=False)
        self.assertEqual(series.Shelf(self.box.home).last()["parts"][0]["text"], "")
        self.look(2)
        self.assertEqual((self.runs[-1], self.plan.saved["videos"][-1]["part"]), (("", "Story 1"), ["Story 1", 1]))

    def test_a_series_from_the_chat_goes_out_only_if_it_is_named(self):
        there = self.begin("The Lying Button")
        path = film(self.box.folder / "Shorts" / "Mine", facts="Made up.\n")
        there["parts"][0].update(film=str(path), text="Text.")
        series.Shelf(self.box.home).save(there)
        self.assertEqual(self.plan.view()["series"], ["The Lying Button"])
        self.on(kind="series")
        self.look(0)
        self.assertEqual(self.plan.saved["videos"][0]["part"][0], "Story 2")
        self.on(kind="series", what="the lying button")
        self.look(2)
        self.assertEqual((self.plan.saved["videos"][-1]["video"], len(self.runs)), (str(path), 1))  # The film was there already.
        for number in (1, 2, 3):
            series.went(self.box.home, "The Lying Button", number, "x")
        self.plan.saved["videos"].clear()
        self.look(4)
        self.assertIn("All 3 parts", self.plan.saved["note"])
        self.assertEqual(len(self.runs), 1)


for name in dir(ScheduleTests):  # They run in their own file.
    if name.startswith("test_"):
        setattr(PostedTests, name, None)
del ScheduleTests
