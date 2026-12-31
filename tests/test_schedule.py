import datetime
import json
import threading
import unittest
from unittest import mock
from urllib.parse import quote

from spedicus.agent import explain, shorts
from spedicus.agent.guests import Desk, GuestToolbox
from spedicus.agent.loop import Agent
from spedicus.agent.schedule import Schedule
from spedicus.agent.tools import Toolbox
from tests.test_agent import Base, FakeModel
from tests.test_tiktok import KEY, SECRET, TikTok, film
from tests.test_youtube import SignInTests as Page

MONDAY = datetime.datetime(2026, 12, 28, 12, 0)
DOUBT = f"{shorts.UNCONFIRMED}\n\nOK: Fine.\nNOT CONFIRMED: It has nine lives.\n"


class ScheduleTests(Base):
    def setUp(self):
        super().setUp()
        self.site = TikTok(self)
        self.box.tiktok._save({"key": KEY, "secret": SECRET, "refresh": "keep0"})
        self.agent, self.desk, self.time = Agent(FakeModel([{"content": '{"topic": "Why do cats purr?"}'}]), self.box), Desk(), MONDAY
        self.topics, self.facts, self.wrong, self.while_making = [], shorts.CONFIRMED, "", lambda: None

        def make_short(box, topic):
            self.topics.append(topic)
            self.while_making()
            if self.wrong:
                raise RuntimeError(self.wrong)
            box.made.append(film(box.folder / "Shorts" / f"Film {len(self.topics)}", facts=self.facts))
            return "Made it."
        patch = mock.patch.object(Toolbox, "make_short", make_short)
        patch.start()
        self.addCleanup(patch.stop)
        self.plan = self.open()

    def open(self):
        """As after a start of Spedicus."""
        return Schedule(self.agent, self.desk, self.box.home / "schedule.json", lambda: self.time)

    def on(self, **more):
        self.plan.set({"on": True, "days": [0, 2, 4], "time": "18:00", **more})

    def look(self, day=0, hour=18, minute=0):
        """What happens when it looks at the clock so many days after that Monday."""
        self.time = MONDAY.replace(hour=hour, minute=minute) + datetime.timedelta(day)
        self.desk.used, self.site.got = -1e9, b""
        self.site.states = ["SEND_TO_USER_INBOX"]
        self.plan.tick()

    def states(self):
        return [v["state"] for v in self.plan.saved["videos"]]

    def yes(self, number=-1, yes=True):
        self.plan.answer(self.plan.saved["videos"][number]["id"], yes)

    def approve_all(self):
        for day in (0, 2, 4):
            self.look(day)
            self.yes()
            self.look(day, 19)

    def test_off_until_the_owner_turns_it_on(self):
        self.look()
        self.assertEqual(self.topics, [])
        for wrong in ({"days": []}, {"days": [7]}, {"days": ["0"]}, {"time": "25:00"}, {"first": 0}, {"first": True}, {"where": "home"}, {"kind": "x"}, {"who": "all"}, {"on": "yes"}):
            with self.assertRaises(ValueError):
                self.on(**wrong)
        with self.assertRaisesRegex(ValueError, "Connect YouTube"):
            self.on(where="youtube")
        self.assertFalse(self.plan.view()["on"])
        self.assertNotIn("schedule", " ".join(s["function"]["name"] for s in self.box.specs))  # The model has no tool for it.

    def test_the_first_ones_wait_and_then_it_goes_alone(self):
        self.on()
        self.look(hour=17, minute=59)
        self.assertEqual(self.topics, [])
        self.look()
        self.assertEqual((self.states(), self.site.begun), (["waiting"], None))
        self.look(minute=1)  # Once a day.
        self.assertEqual(self.topics, ["your idea"])
        self.look(1)  # Tuesday is not one of its days.
        self.assertEqual(len(self.topics), 1)
        self.yes()
        self.look(1, 19)
        self.assertEqual(self.states(), ["posted"])
        self.assertIn("not posted yet", self.plan.view()["videos"][0]["told"])
        self.look(2), self.yes(), self.look(2, 19)
        self.look(4)
        self.assertEqual(self.states(), ["posted", "posted", "waiting"])
        self.yes(), self.look(4, 19)
        self.site.begun = None
        self.look(7)  # The fourth one.
        self.assertEqual(self.states(), ["posted"] * 4)
        self.assertIsNotNone(self.site.begun)
        self.assertEqual((self.box.made, self.box.asked, self.desk.lock.locked()), ([], "", False))  # Nothing of it is in the chat.

    def test_a_no_does_not_count_and_nothing_piles_up(self):
        self.on()
        self.look(), self.look(2), self.look(4)
        self.look(7)
        self.assertEqual((len(self.topics), self.states()), (3, ["waiting"] * 3))
        self.assertIn("3 wait for your yes", self.plan.view()["note"])
        self.yes(yes=False)
        self.assertEqual((self.plan.saved["approved"], len(self.states())), (0, 2))
        self.assertTrue((self.box.folder / "Shorts" / "Film 3" / "video.mp4").exists())

    def test_unconfirmed_facts_never_go_out(self):
        self.on()
        self.approve_all()
        self.facts, self.site.begun = DOUBT, None
        self.look(7)
        self.assertEqual((self.states()[-1], self.site.begun), ("held", None))
        self.assertIn("nine lives", self.plan.view()["videos"][0]["told"])
        with self.assertRaises(ValueError):
            self.yes()
        self.facts = shorts.CONFIRMED
        self.look(9)
        self.assertEqual(self.states()[-1], "posted")
        # Nor one whose facts are gone, or that were changed after it was made.
        self.on(what="cats"), self.look(11), self.yes()
        (self.box.folder / "Shorts" / f"Film {len(self.topics)}" / "facts.txt").unlink()
        self.site.begun = None
        self.look(11, 19)
        self.assertEqual((self.states()[-1], self.site.begun), ("held", None))

    def test_what_nobody_could_look_up_waits_for_a_yes(self):
        self.on()
        self.approve_all()
        self.site.begun = None
        for n, (facts, told) in enumerate(((f"{shorts.CONFIRMED}\n\nOK: Fine.\n    A page: Fine.\n\nLOOK AT THIS: {shorts.UNANSWERED} this question.\n", "No page was found"),
                                           (f"{explain.CHECKED}\n\nOK: Cats are lazy.\n    {explain.COMMON}: So it is.\n", "Cats are lazy."))):
            self.facts = facts
            self.look(7 + 2 * n)
            self.assertEqual((self.states()[-1], self.site.begun), ("waiting", None))
            self.assertIn(told, self.plan.view()["videos"][0]["told"])
        self.look(11), self.look(14)  # They do not pile up either.
        self.assertEqual(self.states().count("waiting"), 3)
        self.assertIn("3 wait for your yes", self.plan.view()["note"])
        self.yes(), self.look(14, 19)
        self.assertEqual(self.states()[-1], "posted")

    def test_missed_days_are_not_made_up_for(self):
        self.on()
        self.plan = self.open()
        self.look(30, 10)  # Four weeks off. That is a Wednesday, before its time.
        self.assertEqual(self.topics, [])
        self.assertIn("Monday", self.plan.view()["note"])
        self.look(30)
        self.look(30, 20)
        self.assertEqual(len(self.topics), 1)
        self.plan = self.open()
        self.look(30, 21)
        self.assertEqual(len(self.topics), 1)  # A restart on the same day makes no second one.

    def test_a_time_that_is_over_today_does_not_count(self):
        self.time = MONDAY.replace(hour=19)
        self.on()
        self.look(0, 20)
        self.assertEqual(self.topics, [])
        self.assertEqual(self.plan.view()["next"], "2026-12-30T18:00:00")
        self.look(2)
        self.on(time="22:00")  # Moved to later on the same day: that day has had its video.
        self.look(2, 23)
        self.assertEqual(len(self.topics), 1)

    def test_a_restart_in_the_middle_never_posts_twice(self):
        self.on()
        self.look()
        for state, told in (("posting", "Look there first"), ("making", "broke off")):
            self.plan.saved["videos"][0]["state"] = state
            self.plan._save()
            self.plan = self.open()
            self.look(0, 20)
            self.assertEqual((self.states(), self.site.begun), (["failed"], None))
            self.assertIn(told, self.plan.view()["videos"][0]["told"])
        self.yes()  # The owner looked and it was not there.
        self.plan = self.open()  # A yes survives.
        self.look(0, 21)
        self.assertEqual(self.states(), ["posted"])
        self.plan.saved["videos"][0]["state"], self.site.begun = "yes", None  # Even if the list were wrong.
        self.look(0, 22)
        self.assertEqual((self.states(), self.site.begun), (["failed"], None))
        self.assertIn("Already sent", self.plan.view()["videos"][0]["told"])

    def test_failures_are_told_and_not_repeated(self):
        self.on()
        self.wrong = "No voice."
        self.look(), self.look(0, 19)
        self.assertEqual((len(self.topics), self.states()), (1, ["failed"]))
        self.assertEqual(self.plan.view()["videos"][0]["told"], "No voice.")
        self.assertTrue(self.plan.brief()["trouble"])
        self.look(2), self.look(4)
        self.assertFalse(self.plan.view()["on"])
        self.assertIn("turned itself off", self.plan.view()["note"])
        self.look(7)
        self.assertEqual(len(self.topics), 3)

    def test_posting_that_fails_is_told_and_not_repeated(self):
        self.on()
        self.approve_all()
        self.site.refuse = (403, "spam_risk_too_many_pending_share")
        self.look(7), self.look(7, 19), self.look(7, 20)
        self.assertEqual((self.states()[-1], len(self.topics)), ("failed", 4))
        self.assertIn("takes no more", self.plan.view()["videos"][0]["told"])
        self.look(9), self.look(11)
        self.assertFalse(self.plan.view()["on"])
        self.assertEqual(self.states().count("posted"), 3)

    def test_no_work_without_an_account(self):
        self.on()
        self.box.tiktok.path.unlink()
        self.look()
        self.assertEqual((self.topics, self.states()), ([], ["failed"]))
        self.assertIn("not connected", self.plan.view()["videos"][0]["told"])

    def test_stopping_and_turning_off(self):
        self.on(first=1)
        self.look(), self.yes(), self.look(0, 19)
        self.assertEqual(self.plan.saved["approved"], 1)
        self.while_making, self.site.begun = lambda: self.plan.set({"on": False}), None
        self.look(2)
        self.assertEqual((self.states()[-1], self.site.begun), ("waiting", None))  # It was made, but goes nowhere.
        self.assertTrue(self.box.stopping.is_set())
        self.yes()
        self.plan.set({"on": False})  # Also takes back a yes that is not on its way yet.
        self.look(2, 19)
        self.assertEqual(self.states()[-1], "waiting")

        def stopped():
            self.plan.stop()
            self.wrong = "Stopped by the user."
        self.while_making = stopped
        self.on()
        self.look(4)
        self.assertEqual((self.plan.view()["videos"][0]["told"], self.plan.saved["failed"]), ("You stopped it.", 0))

    def test_other_wishes_need_a_new_yes(self):
        self.on()
        self.approve_all()
        self.assertEqual(self.plan.view()["approved"], 3)
        self.on(time="17:00")
        self.assertEqual(self.plan.view()["approved"], 3)
        self.on(what="cats")
        self.assertEqual(self.plan.view()["approved"], 0)
        self.look(7)
        self.assertEqual((self.topics[-1], self.states()[-1]), ("Why do cats purr?", "waiting"))
        self.assertIn("Three hearts", self.agent.llm.seen[-1][-1]["content"])  # It knows what there is already.

    def test_it_waits_for_the_owner(self):
        self.on()
        self.time = MONDAY.replace(hour=18)
        self.desk.take(), self.desk.leave()
        self.plan.tick()  # They chatted a moment ago.
        self.agent.reset(private=True)
        self.desk.used = -1e9
        self.plan.tick()
        self.assertEqual(self.topics, [])
        self.agent.reset()
        self.look()
        self.assertEqual(len(self.topics), 1)

    def test_a_damaged_file_turns_it_off(self):
        self.on()
        good = json.loads(self.plan.path.read_text())
        for text in ("{oops", "[]", json.dumps({**good, "first": 0}), json.dumps({**good, "approved": "9"}), json.dumps({**good, "videos": [{"id": 1}]})):
            self.plan.path.write_text(text)
            self.plan = self.open()
            self.assertFalse(self.plan.view()["on"])
            self.assertIn("could not be read", self.plan.view()["note"])

    def test_a_full_disk_posts_nothing(self):
        self.on()
        self.look(), self.yes()
        with mock.patch.object(self.plan, "_save", side_effect=OSError("full")), self.assertRaises(OSError):
            self.look(0, 19)
        self.assertEqual((self.states(), self.site.begun, self.desk.lock.locked()), (["failed"], None, False))

    def test_animal_facts_and_stories_from_old_books(self):
        self.on(what="animal facts")
        self.look()
        self.yes()
        self.look(0, 19)
        self.assertIn("animal", explain.CARDS[self.topics[0]])  # One that was checked, and not what the model thinks of.
        got = []

        def animate(box, **args):
            got.append(args)
            box.made.append(film(box.folder / "Shorts" / f"Story {len(got)}", facts=self.facts))
            return "Made it."
        with mock.patch.object(Toolbox, "animate_story", animate):
            for day, what in ((2, "old books"), (4, "Reddit stories"), (7, ""), (9, "a cat who runs a hotel")):
                self.on(kind="story", what=what)
                self.look(day)
                self.yes()
                self.look(day, 19)
        self.assertEqual([a["ideas_from"] for a in got], ["books", "reddit", "", ""])
        self.assertEqual([bool(a["idea"]) for a in got], [False, False, False, True])


class PageTests(Page):
    test_signing_in_and_out = test_upload = None

    def test_only_the_owner_sets_it(self):
        plan = self.server.schedule
        self.box.tiktok._save({"key": KEY, "secret": SECRET, "refresh": "keep0"})
        wish = {"set": {"on": True, "days": [1], "time": "09:00"}}
        for body in (wish, {"id": "a", "yes": True}, {"stop": True}, {"seen": True}):
            self.assertEqual(self.send("/api/schedule", body, owner=False)[0], 403)
        self.assertFalse(plan.saved["on"])
        self.assertEqual(self.send("/api/schedule", {"set": {"on": True}})[0], 400)
        self.assertEqual(self.send("/api/schedule", {"id": "a", "yes": True})[0], 400)
        status, view = self.send("/api/schedule", wish)
        self.assertEqual((status, json.loads(view)["on"], json.loads(view)["first"]), (200, True, 3))
        self.assertNotIn(SECRET, view)
        self.assertEqual(json.loads(self.send("/api/state")[1])["schedule"], {"on": True, "doing": "", "waiting": 0, "trouble": False})
        video = film(self.box.folder / "Shorts" / "A")
        self.assertEqual(self.send("/file?path=" + quote(str(video)))[0], 404)
        plan.saved["videos"].append({"id": "b", "state": "waiting", "video": str(video), "where": "tiktok", "who": "private", "told": "", "made": "2026-12-28T18:00"})
        self.assertEqual(json.loads(self.send("/api/schedule")[1])["videos"][0]["title"], "Three hearts")
        self.assertTrue(plan.shows(str(video)))
        self.assertEqual(json.loads(self.send("/api/schedule", {"id": "b", "yes": True})[1])["videos"][0]["state"], "yes")
        self.assertEqual(json.loads(self.send("/api/schedule", {"set": {"on": False}})[1])["videos"][0]["state"], "waiting")

    def test_guests_have_no_way_to_it(self):
        box = GuestToolbox(self.root / "guests", self.root / "shared", None, "Ann")
        for tool, args in (("send_to_tiktok", {"video": "a"}), ("post_video", {"video": "a", "visibility": "public"})):
            worked, text = box.run(tool, args)
            self.assertFalse(worked)
            self.assertIn("no tool called", text)

    def test_the_chat_says_why_it_has_to_wait(self):
        plan, began, end = self.server.schedule, threading.Event(), threading.Event()
        self.box.tiktok._save({"key": KEY, "secret": SECRET, "refresh": "keep0"})
        plan.now = lambda: MONDAY
        plan.set({"on": True, "days": [0], "time": "18:00"})
        plan.now = lambda: MONDAY.replace(hour=18)

        def make_short(box, topic):
            began.set()
            end.wait(20)
            raise RuntimeError("Stopped by the user.")
        with mock.patch.object(Toolbox, "make_short", make_short):
            work = threading.Thread(target=plan.tick)
            work.start()
            self.assertTrue(began.wait(20))
            status, told = self.send("/api/chat", {"message": "hi"})
            self.assertEqual(status, 409)
            self.assertIn("schedule", told)
            self.assertEqual(self.send("/api/schedule", {"stop": True})[0], 200)
            self.assertTrue(self.box.stopping.is_set())
            end.set()
            work.join(20)
        self.assertEqual(plan.view()["videos"][0]["told"], "You stopped it.")
        self.assertEqual(self.send("/api/chat", {"message": "hi"})[0], 200)


del Base, Page
if __name__ == "__main__":
    unittest.main()
