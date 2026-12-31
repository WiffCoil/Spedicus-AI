import contextlib
import datetime
import json
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

import spedicus.agent
from spedicus.agent import cartoon, elements, explain, live, loop, savefile, schedule, screenplay, shorts, silent, styles
from spedicus.agent.guests import GuestToolbox
from spedicus.agent.series import Shelf as Parts
from tests.test_agent import Base, FakeModel, call
from tests.test_schedule import MONDAY, ScheduleTests
from tests.test_series import IDEA, Told
from tests.test_tiktok import film as finished
from tests.test_youtube import SignInTests as Page

DESIGN = {"surface": "night", "ground": "#101020", "palette": ["#101020", "#806020", "#ffe9b0"], "mark": "scraps"}


def style(number=1, title="Midnight Quilt", **more):
    return {"id": f"own-{number:06x}", "title": title, "note": "patches of dark cloth with gold seams", "words": "", "tool": "make_short", "font": "Righteous.ttf", "family": "Righteous", "size": 118, "fill": "#ffe9b0", "line": "#1b1230",
            "own": True, "idea": "a night sky sewn from old coats", "made": "2026-12-31", "liked": None, "tries": 3, "design": DESIGN, **more}


def keep(home, *entries):
    (Path(home) / styles.OWN).write_text(json.dumps(entries), encoding="utf-8")


class Artist(types.ModuleType):
    """Stands in for artist.py: a new style with a picture every time, without thinking one out."""

    def __init__(self):
        super().__init__("spedicus.agent.artist")
        self.wishes, self.wrong, self.said = [], None, []
        outer = self

        class Shelf:
            def __init__(self, home):
                self.home = Path(home)

            def all(self):
                file = self.home / styles.OWN
                return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else []

            def save(self, entry):
                keep(self.home, *(s for s in self.all() if s["id"] != entry["id"]), entry)

            def remove(self, title):
                keep(self.home, *(s for s in self.all() if s["title"] != title))

            def rate(self, title, liked):
                keep(self.home, *({**s, "liked": liked} if s["title"] == title else s for s in self.all()))
        self.Shelf = Shelf

        def invent(box, ask, judge, wish="", about="", stage=None):
            outer.wishes.append((wish, about))
            box.tell("3. Looking at it: try 2 of 4.")
            if outer.wrong:
                raise outer.wrong
            number = len(outer.wishes)
            entry = style(number, f"Moonmilk {'ABCDEFGH'[number - 1]}")
            Shelf(box.home).save(entry)
            (box.home / styles.PICTURES).mkdir(exist_ok=True)
            (box.home / styles.PICTURES / f"{entry['id']}.jpg").write_bytes(b"\xff\xd8\xff" + bytes([number]))
            return entry
        self.invent = invent


@contextlib.contextmanager
def studio():
    artist = Artist()
    with mock.patch.dict(sys.modules, {"spedicus.agent.artist": artist}), mock.patch.object(spedicus.agent, "artist", artist, create=True):
        yield artist


class Own(Base):
    def setUp(self):
        super().setUp()
        with_artist = studio()
        self.artist = with_artist.__enter__()
        self.addCleanup(with_artist.__exit__, None, None, None)
        self.films = []

    def film(self, tool, asked="", turn=None, **args):
        """What a tool would film: (the kind of film, its style, what it is about), and what the model hears."""
        self.box.asked, self.box.turn, films = asked, self.box.turn + 1 if turn is None else turn, []

        def make(one, about, *a, **k):
            films.append((type(one), one.style or one.overall, about))
            one.style = one.style or styles.ALL[1]  # A silent film chooses while it is made.
            self.films.append(one)
            return self.root, {"title": "T", "lines": []}, 30
        with mock.patch.object(explain.Film, "make", autospec=True, side_effect=make), mock.patch.object(cartoon.Cartoon, "make", autospec=True, side_effect=make), \
                mock.patch.object(screenplay.Play, "make", autospec=True, side_effect=make), mock.patch.object(silent.Film, "make", autospec=True, side_effect=make):
            _, text = self.box.run(tool, args)
        return films, text


class WordsTests(unittest.TestCase):
    def test_a_wish_for_a_style_that_is_not_there(self):
        for said, wish, about in (("Make a video about bees in a new art style of your own", "", "Make a video about bees"), ("make a video about bees in a completely new art style", "", "make a video about bees"),
                                  ("Invent a new art style: like old maps and candle light", "like old maps and candle light", None), ("invent a sea glass style and make a video about bees in it", "sea glass", None),
                                  ("make a video about bees in a style of your own that looks like sea glass", "that looks like sea glass", "make a video about bees"), ("animate a story about a fox in your own style", "", "animate a story about a fox"),
                                  ("sea animals, a new art style each time", "", "sea animals"), ("make a video about octopuses, new art style", "", "make a video about octopuses"), ("in a style nobody has ever seen", None, None),
                                  ("a new art style please", "", None), ("can you come up with an art style for my channel?", "", None), ("Make it in an art style that doesn\u2019t exist yet", None, None)):
            self.assertTrue(styles.new_one(said), said)
            if wish is not None:
                self.assertEqual(styles.wish_in(said), wish)
            if about:
                self.assertEqual(styles.without(said), about)

    def test_other_wishes_are_not_taken_for_one(self):
        for said in ("make a video about how Picasso invented a new art style", "make a video about the new style of shoes", "no new style please, just clay", "don\u2019t invent a style, use neon", "how did Monet create a new art style?",
                     "make a video about bees in the neon sign style", "in one of your own art styles", "in the style you invented yesterday", "show me your art styles", "do you have new styles?", "rewrite it in a formal style", "write in my own style",
                     "create a css style for the header", "help me create a style guide", "use a new writing style", "give mom a new look", "bees", ""):
            self.assertFalse(styles.new_one(said), said)
            self.assertEqual(styles.without(said), said)


class ShelfTests(Own):
    def test_his_own_ones_stand_beside_the_others(self):
        self.assertEqual(styles.every(self.box.home), styles.ALL)
        keep(self.box.home, style(words="quilt sky;night;neon sign"))
        there = styles.every(self.box.home)
        self.assertEqual(([s["id"] for s in there[:-1]], there[-1]["title"]), ([s["id"] for s in styles.ALL], "Midnight Quilt"))
        for said in ("Midnight Quilt", "in the midnight quilt style", "quilt sky"):
            self.assertEqual(styles.find(said, self.box.home)["title"], "Midnight Quilt", said)
        self.assertEqual(styles.find("neon sign", self.box.home)["id"], "neon")
        self.assertIsNone(styles.find("Midnight Quilt"))
        self.assertEqual(styles.wanted("make a video about bees in the Midnight Quilt style", self.box.home)["title"], "Midnight Quilt")
        self.assertIsNone(styles.wanted("make a video about bees in the night", self.box.home))  # One word of his is too easily said.
        self.assertEqual(styles.job(there[-1])["design"], DESIGN)
        self.assertNotIn("design", styles.job(styles.find("clay")))

    def test_no_title_twice_and_nothing_damaged(self):
        broken = [style(2, "Clay"), style(3, "clay animation "[:4]), style(4, "neon"), style(5, "Fine One", font="../../x.ttf"), style(6, "Fine Two", fill="red;}"), style(7, "Fine Three", design="x"), {"title": "Fine Four"}, None, 7,
                  {**style(8, "Fine Five"), "id": "../../secret"}, style(9, "Fine Six", size="big"), style(10, "midnight quilt")]
        keep(self.box.home, style(), *broken)
        self.assertEqual([s["title"] for s in styles.own(self.box.home)], ["Midnight Quilt"])
        for text in ("{", "7", "[[]]"):
            (self.box.home / styles.OWN).write_text(text)
            self.assertEqual(styles.own(self.box.home), [])
        self.assertEqual(styles.fit(style(title='Moon <b>\n{x}'))["title"], "Moon b x")

    def test_one_word_titles_need_the_word_style(self):
        keep(self.box.home, style(title="Night"))
        self.assertIsNone(styles.wanted("make a video in the night", self.box.home))
        self.assertEqual(styles.wanted("make a video in the Night style", self.box.home)["title"], "Night")

    def test_the_ones_that_he_invented_can_be_asked_for_together(self):
        self.assertIsNone(styles.wanted("in one of your own art styles", self.box.home))
        keep(self.box.home, style(), style(2, "Sea Glass"))
        self.assertEqual(styles.wanted("make it in the last style you invented", self.box.home)["title"], "Sea Glass")
        styles.saw(self.box.home, style())
        self.assertEqual(styles.wanted("a video about bees in one of your own art styles", self.box.home)["title"], "Sea Glass")

    def test_they_come_in_turn_and_what_is_liked_comes_sooner(self):
        home = self.box.home
        keep(home, style(1, "Aaa Aaa", liked=True), style(2, "Bbb Bbb"), style(3, "Ccc Ccc", liked=False))
        had = [styles.next_one(home)["id"] for _ in range(300)]
        self.assertFalse(any(a.startswith("own-") and b.startswith("own-") for a, b in zip(had, had[1:])))
        self.assertEqual((had.count("own-000003"), min(had.count(s["id"]) for s in styles.ALL if styles.has_scheme(s)) > 5), (0, True))
        self.assertGreater(had.count("own-000001"), 1.5 * had.count("own-000002") > 0)
        self.assertFalse(any(styles.next_one(home, tales=True)["id"].startswith("own-") for _ in range(20)))  # Animals cannot act in one.

    def test_when_he_may_invent_one_by_himself(self):
        home, day = self.box.home, datetime.date(2026, 12, 31)
        self.assertFalse(styles.may_invent(home, today=day))  # Somebody who is new here gets the first videos in the styles that are there.
        for name in ("neon", "clay", "glass", "noir"):
            styles.saw(home, {"id": name})
        self.assertTrue(styles.may_invent(home, today=day))
        styles.set_habits(home, last="2026-12-31")
        self.assertFalse(styles.may_invent(home, today=day))
        self.assertTrue(styles.may_invent(home, today=day + datetime.timedelta(1)))
        styles.set_habits(home, last="", took=900)
        self.assertEqual((styles.may_invent(home, today=day), styles.may_invent(home, waiting=False, today=day)), (False, True))
        styles.set_habits(home, invent=False, took=0)
        self.assertFalse(styles.may_invent(home, today=day))
        styles.set_habits(home, invent=True)
        styles.saw(home, style())
        self.assertFalse(styles.may_invent(home, today=day))
        (home / styles.HABITS).write_text('{"invent": "x", "took": null}')
        self.assertEqual(styles.habits(home), {"invent": True, "last": "", "took": 0})


class ToolTests(Own):
    NEW = "Make a video about bees in a new art style of your own"

    def test_whichever_tool_the_model_picks_the_style_is_invented_first(self):
        for tool, args, kind in (("make_short", {"topic": "bees in a new art style of your own"}, explain.Film), ("make_short", {"topic": "bees", "style": "Clay", "look": "icons"}, explain.Film),
                                 ("make_cartoon", {"idea": "a bee that is late"}, cartoon.Cartoon), ("animate_story", {"idea": "a bee that is late"}, screenplay.Play), ("animate_story", {"idea": "a bee", "style": "new"}, screenplay.Play)):
            before = len(self.artist.wishes)
            films, text = self.film(tool, self.NEW, **args)
            self.assertEqual(len(self.artist.wishes), before + 1, (tool, args))
            title = f"Moonmilk {'ABCDEFGH'[before]}"
            self.assertEqual((films[0][0], films[0][1]["title"]), (kind, title))
            self.assertNotIn("style", films[0][2])
            self.assertIn(f"Art style: {title}", text)
            self.assertIn(f"art style {title}.jpg", [p.name for p in self.box.made])
        self.assertIn("bee", self.artist.wishes[-1][1])

    def test_a_style_that_was_invented_for_this_message_is_used(self):
        self.box.asked, self.box.turn = self.NEW, 5
        self.assertIn("Moonmilk A", self.ok("invent_style", wish="sea glass"))
        self.assertEqual(self.artist.wishes, [("sea glass", "")])
        for args in ({}, {"style": "Moonmilk A"}, {"style": "Neon sign"}):  # Also when a tool failed and is called again.
            self.assertEqual(self.film("make_short", self.NEW, 5, topic="bees", **args)[0][0][1]["title"], "Moonmilk A")
        self.assertEqual(self.film("make_short", self.NEW, topic="bees")[0][0][1]["title"], "Moonmilk B")
        both = "Make two videos about bees, each in a new art style"
        self.assertEqual([self.film("make_short", both, 9, topic=t)[0][0][1]["title"] for t in ("bees", "wasps")], ["Moonmilk C", "Moonmilk D"])

    def test_one_that_is_there_is_not_invented_again(self):
        keep(self.box.home, style())
        for tool, args, kind in (("make_short", {"topic": "bees"}, explain.Film), ("make_cartoon", {"idea": "a late bee"}, cartoon.Cartoon), ("animate_story", {"idea": "a late bee", "style": "Watercolor"}, screenplay.Play)):
            films, _ = self.film(tool, "Do it in your own style Midnight Quilt", **args)
            self.assertEqual((films[0][0], films[0][1]["title"]), (kind, "Midnight Quilt"))
        films, _ = self.film("make_cartoon", "why do bees buzz? in the Midnight Quilt style", idea="a late bee")
        self.assertEqual((films[0][0], films[0][1]["title"]), (explain.Film, "Midnight Quilt"))
        self.assertEqual(self.artist.wishes, [])
        self.assertIn("Midnight Quilt", self.film("make_short", topic="bees", style="nonsense")[1])

    def test_when_nothing_comes_out_of_it_it_is_said(self):
        self.artist.wrong = RuntimeError("The stage is missing.")
        films, text = self.film("make_short", self.NEW, topic="bees")
        self.assertEqual(films, [])
        self.assertIn("The stage is missing.", text)
        self.box.stopping.set()
        self.artist.wrong = RuntimeError("Stopped by the user.")
        self.assertEqual(self.film("make_short", self.NEW, topic="bees")[1], "Error: Stopped by the user.")

    def test_a_story_without_words_gets_one_that_he_has(self):
        films, text = self.film("make_cartoon", "Make a silent film about a cat in a new art style", idea="a cat")
        self.assertEqual((films[0][:2], self.artist.wishes), ((silent.Film, None), []))
        self.assertIn("cannot act out a story without words", text)

    def test_only_a_script_invents_nothing(self):
        with mock.patch.object(self.box, "_only_script", return_value="words"):
            self.film("make_short", self.NEW, topic="bees", only_script=True)
        self.assertEqual(self.artist.wishes, [])

    def test_now_and_then_he_invents_one_by_himself(self):
        for name in ("neon", "clay", "glass", "noir"):
            styles.saw(self.box.home, {"id": name})
        films, text = self.film("make_short", "a video about bees", topic="bees")
        self.assertEqual(films[0][1]["title"], "Moonmilk A")
        self.assertIn("I felt like something new", text)
        self.film("make_short", "a video about bees", topic="bees")
        self.assertEqual(len(self.artist.wishes), 1)
        styles.set_habits(self.box.home, last="")
        (self.box.home / "styles-seen.json").write_text(json.dumps(["neon"] * 4))
        self.artist.wrong = RuntimeError("no")  # Nobody asked for it, so nobody has to hear of it.
        films, text = self.film("make_short", "a video about bees", topic="bees")
        self.assertEqual((len(films), "came out of it" in text, styles.habits(self.box.home)["last"]), (1, False, datetime.date.today().isoformat()))

    def test_a_private_chat_keeps_nothing(self):
        self.box.start_private()
        self.assertFalse({"invent_style", "rate_style", "forget_style"} & {s["function"]["name"] for s in self.box.specs})
        films, _ = self.film("make_short", self.NEW, topic="bees")
        self.assertEqual((films[0][1]["title"], styles.own(self.box.home), [*(self.box.home / styles.PICTURES).iterdir()]), ("Moonmilk A", [], []))
        self.assertFalse((self.box.home / styles.HABITS).exists() or (self.box.home / "styles-seen.json").exists())
        self.assertTrue(self.box.made[0].is_file())

    def test_liking_and_forgetting(self):
        self.assertIn("not invented", self.bad("rate_style", title="Moon", liked=True))
        self.ok("invent_style")
        self.assertIn("likes", self.ok("rate_style", title="moonmilk a", liked="true"))
        self.assertIs(styles.own(self.box.home)[0]["liked"], True)
        self.ok("rate_style", title="last", liked="false")
        self.assertIs(styles.own(self.box.home)[0]["liked"], False)
        self.assertIn("came with Spedicus", self.bad("forget_style", title="Clay"))
        self.ok("forget_style", title="Moonmilk A")
        self.assertEqual((styles.own(self.box.home), [*(self.box.home / styles.PICTURES).iterdir()]), ([], []))

    def test_showing_all_shows_his_own_too(self):
        self.ok("invent_style", wish="fog")
        self.box.made.clear()
        text = self.ok("show_styles")
        self.assertIn("Moonmilk A", text)
        self.assertEqual([p.name for p in self.box.made], ["art styles.jpg", "art style Moonmilk A.jpg"])
        self.ok("show_styles")
        self.assertEqual(len([*self.box.folder.glob("art style *.jpg")]), 1)

    def test_what_he_tells_meanwhile_does_not_move_the_film(self):
        said = []
        self.box.tell = tell = said.append
        self.film("make_short", self.NEW, topic="bees")
        self.assertTrue(all(s.startswith("1. ") for s in said if "tyle" in s), said)
        self.assertIs(self.box.tell, tell)

    def test_he_may_not_only_talk_about_it(self):
        model = FakeModel([{"content": "Here is a style: moon and milk."}], [call("invent_style")], [{"content": "It is called Moonmilk A."}])
        agent = loop.Agent(model, self.box)
        seen = [e["type"] for e in agent.ask("Invent a new art style")]
        self.assertEqual((seen.count("check"), len(self.artist.wishes)), (1, 1))
        self.assertIn("file", seen)
        self.assertIn("invent_style", loop.LONG)


class StageTests(Own):
    def test_the_stage_and_the_player_get_what_it_looks_like(self):
        film = cartoon.Cartoon(self.box, None, None, self.root)
        film.overall = style()
        shots = [{}, {}]
        film.publish([{"say": "a"}, {"say": "b"}], shots)
        self.assertEqual((film.own_styles(shots), {s["look"] for s in shots}), ({"own-000001": DESIGN}, {"own-000001"}))
        film.overall, film.kept = None, {"own-000002": style(2)}
        self.assertEqual(film.own_styles([{"look": "own-000002"}, {"look": "neon"}]), {"own-000002": DESIGN})
        self.assertEqual(film.own_styles([{}]), {})
        film.style = style(3)
        self.assertEqual(film.own_styles([]), {"own-000003": DESIGN})
        film.style, film.drawn, film.crew_too, film.folk = None, {}, {}, None
        reel = live.Reel(film)
        reel.direct([{"say": "a"}], [{"look": "own-000002"}], {})
        self.assertEqual((reel.view()["own"], reel.state), ({"own-000002": DESIGN}, "making"))

    def test_the_subtitles_have_its_lettering(self):
        self.assertIn("Style: Words,Righteous,", shorts.captions(["Big news."], [{"lasts": 2.0, "pauses": []}], look=style()))

    def test_a_dream_may_be_in_one_that_suits_it(self):
        own = {s["id"]: s for s in (style(), style(2, "Tin Box", note="grey metal", idea="a box"), style(3, "Bad Night Moon", liked=False))}
        said = ["Otto fell asleep.", "He dreamed that the night sky was a coat.", "It was sewn from stars.", "Then he woke up.", "He got up.", "He ate.", "He left."]
        lines, asked = [{"say": s, "who": "narrator", "scene": 0} for s in said], []
        answer = lambda request, row, most: asked.append(row["d_style"]) or [{"a_first": 2, "b_last": 3, "c_kind": "dream", "d_style": "Midnight Quilt"}]
        found = elements.passages(lines, answer, own=own)
        self.assertEqual([p["style"] for p in found], ["own-000001"])
        self.assertIn("Midnight Quilt", elements.told(found, own))
        self.assertIn("Watercolor", asked[0])
        self.assertNotIn("Bad Night Moon", asked[0])
        self.assertEqual(elements.passages(lines, lambda *a: [{"a_first": 2, "b_last": 3, "c_kind": "dream", "d_style": "Watercolor"}], own=own)[0]["style"], "watercolor")
        self.assertEqual(elements.fitting("memory", "years ago", own), ([], []))  # A memory has a look that everybody knows.
        without = {elements.passages([{**l, "say": l["say"].replace("Otto", name)} for l in lines[:1]] + [{**lines[1], "say": f"He dreamed that the night sky was a coat for {name}."}] + lines[2:], lambda *a: {}, own=own)[0]["style"] for name in ("Otto", "Ann", "Tim", "Eva")}
        self.assertEqual(without, {"own-000001", "watercolor"})  # Not always.


class SeriesTests(Told):
    def test_a_series_keeps_its_style_when_he_forgets_it(self):
        seen = []

        def make(film, *a, **k):
            seen.append((film.overall["id"], film.own_styles([])))
            return Told.filmed(film, *a[:3])
        with studio() as artist, mock.patch.object(screenplay.Play, "make", autospec=True, side_effect=make):
            self.box.asked = "Make a series about a button that lies in a new art style"
            worked, text = self.box.run("make_series", {"idea": IDEA, "parts": 3})
            self.assertTrue(worked, text)
            title = Parts(self.box.home).last()["title"]
            self.box.asked = "I do not like it"
            self.ok("forget_style", title="last")
            self.box.asked = "the next part"
            self.box.turn += 1
            self.ok("make_series", series=title)
            self.box.new_style = True  # The schedule wants new ones, and still a story has one look.
            self.ok("make_series", series=title)
            self.box.new_style = False
        self.assertEqual((seen, len(artist.wishes)), ([("own-000001", {"own-000001": DESIGN})] * 3, 1))


class PlanTests(ScheduleTests):
    def test_a_new_style_each_time(self):
        wanted = []
        for wish, what, fresh in (({"what": "sea animals, a new art style each time"}, "sea animals", True), ({"what": "sea animals", "fresh": True}, "sea animals", True), ({"what": "sea animals", "fresh": False}, "sea animals", False)):
            asked = []

            def make_short(box, topic):
                wanted.append((box.new_style, box._wants_new()))
                box.made.append(finished(box.folder / "Shorts" / f"Film {len(wanted)}", facts=self.facts))
                return "Made it."
            self.on(kind="short", **wish)
            self.plan.saved["last"] = ""
            with mock.patch.object(type(self.box), "make_short", make_short), mock.patch.object(self.box, "asker", side_effect=lambda role, request, *a, **k: asked.append(request) or {"topic": "Why do seals clap?"}):
                self.look(2 * len(wanted))
            self.assertIn(f"about: {what}\n", asked[0])
            self.assertEqual(wanted[-1], (fresh, fresh))
        self.assertFalse(self.box.new_style)

    def test_a_schedule_from_before_still_works(self):
        self.on()
        file = self.box.home / "schedule.json"
        old = json.loads(file.read_text())
        old.pop("fresh")
        file.write_text(json.dumps(old))
        plan = self.open()
        self.assertEqual((plan.saved["on"], plan.view()["fresh"], plan.saved["note"]), (True, False, ""))


for name in dir(ScheduleTests):  # They run where they belong.
    if name.startswith("test_"):
        setattr(PlanTests, name, None)


class PageTests(Page):
    test_signing_in_and_out = test_upload = None

    def test_only_the_owner_changes_them(self):
        home = self.box.home
        keep(home, style(), style(2, "Sea Glass"))
        (home / styles.PICTURES).mkdir()
        (home / styles.PICTURES / "own-000001.jpg").write_bytes(b"picture")
        with studio():
            for body in ({"id": "own-000001", "liked": True}, {"id": "own-000001", "forget": True}, {"invent": False}):
                self.assertEqual(self.send("/api/styles", body, owner=False)[0], 403)
            there = json.loads(self.send("/api/styles")[1])
            self.assertEqual((there["invent"], [(s["title"], s["liked"], s["picture"]) for s in there["styles"]]), (True, [("Sea Glass", None, False), ("Midnight Quilt", None, True)]))
            self.assertEqual(self.send("/api/styles/picture?id=own-000001")[0], 200)
            for bad in ("own-000002", "../secret", ""):
                self.assertEqual(self.send(f"/api/styles/picture?id={bad}")[0], 404)
            for liked in (True, False, None):
                self.assertIs(json.loads(self.send("/api/styles", {"id": "own-000001", "liked": liked})[1])["styles"][1]["liked"], liked)
            self.assertFalse(json.loads(self.send("/api/styles", {"invent": False})[1])["invent"])
            self.assertEqual(len(json.loads(self.send("/api/styles", {"id": "own-000001", "forget": True})[1])["styles"]), 1)
            self.assertFalse((home / styles.PICTURES / "own-000001.jpg").exists())
            self.assertEqual(self.send("/api/styles", {"id": "own-000001", "liked": True})[0], 400)

    def test_guests_have_no_way_to_them(self):
        box = GuestToolbox(self.root / "guests", self.root / "shared", None, "Ann")
        for tool, args in (("invent_style", {}), ("rate_style", {"title": "a", "liked": True}), ("forget_style", {"title": "a"})):
            self.assertIn("no tool called", box.run(tool, args)[1])

    def test_they_are_in_the_save_file(self):
        self.assertTrue(savefile._fits(json.dumps([style()]), savefile._kind("own-styles.json")))
        self.assertFalse(savefile._fits(json.dumps([{**style(), "id": "../x"}]), savefile._kind("own-styles.json")))
        self.assertEqual(savefile._kind("own-styles/own-00ab12.jpg"), "picture")
        self.assertIsNone(savefile._kind("own-styles/x.jpg"))


if __name__ == "__main__":
    unittest.main()
