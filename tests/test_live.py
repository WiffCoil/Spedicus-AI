"""A cartoon that can be watched while it is made. The model, the voices and the drawing browser are not needed for these."""
import http.client
import json
import re
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from spedicus.agent import addons, cartoon, live, screenplay, stage_worker, voice_worker, voices
from spedicus.agent.server import make_server
from tests.test_agent import Base, FakeModel
from spedicus.agent.loop import Agent
from tests.test_cartoon import PLAN, SAID, WORM
from tests.test_cartoon import SHOT as WORMS
from tests.test_screenplay import KEEPERS, LAMP

SHOT = {**WORMS, "g_thing": "milk"}
STAGE = Path(cartoon.__file__).with_name("stage")
THINGS = {"things": [{"alive": False, "looks": "white carton", "name": "milk carton"}, {"alive": False, "looks": "tall", "name": "hat"}, {"alive": False, "looks": "white", "name": "fridge"}]}


def speaks(job, out, stopping, told):
    """What voice_worker.py does, without a voice."""
    done = []
    if not job.get("along"):
        told.append(("all", job))
        for number, line in enumerate(job["lines"]):
            (out / f"{number}.wav").write_bytes(f"all {line}".encode())
        return json.dumps([{"lasts": 2.0, "pauses": []} for _ in job["lines"]])
    while True:
        while not (file := out / f"{len(done)}.say").exists():
            if stopping.is_set():
                raise addons.AddonError("Stopped by the user.")
            time.sleep(0.002)
        line = json.loads(file.read_text(encoding="utf-8"))
        if line is None:
            told.append(("along", len(done)))
            return json.dumps(done)
        told.append(("line", line))
        (out / f"{len(done)}.wav").write_bytes(line["say"].encode())
        done.append({"lasts": 2.0, "pauses": []})
        (out / "part").write_text(json.dumps(done[-1]), encoding="utf-8")
        (out / "part").replace(out / f"{len(done) - 1}.json")


class LiveTests(Base):
    def setUp(self):
        super().setUp()
        self.box.live = live.Show()
        self.news, self.seen, self.stages, self.sounds = [], [], [], []
        self.box.tell = self.news.append

    def film(self, kind=cartoon.Cartoon, shot=lambda number: SHOT, asked=lambda fields: None):
        says, number = list(SAID), []

        def ask(role, request, shape, **more):
            fields = set(shape["properties"])
            asked(fields)
            if "a_picture" in fields:
                number.append(1)
                return json.loads(json.dumps(shot(len(number))))
            return json.loads(json.dumps(PLAN if "a_first" in fields else {"a_because": "", "b_say": says.pop(0)} if "b_say" in fields else THINGS if "things" in fields else {"people": []} if "people" in fields
                                         else dict.fromkeys(fields, "") if "line_01" in fields else {"parts": WORM} if "parts" in fields else {"title": "You left the milk out", "caption": "And you?", "hashtags": ["milk", "funny", "toon"]}))
        temp = self.root / "temp"
        temp.mkdir(exist_ok=True)
        made = kind(self.box, ask, lambda *_: {"a_parts": "", "b_name": "", "b_choice": "none of them"}, temp)
        made.toon = True
        return made

    def make(self, film, **more):
        def work(folder, worker, *args, stopping, **_):
            job = json.loads(Path(args[0]).read_text(encoding="utf-8"))
            if worker == "voice":
                return speaks(job, Path(args[1]), stopping, self.seen)
            (self.stages if worker == "stage" else self.sounds).append(job)
        with mock.patch.object(addons, "work", work), mock.patch.object(film, "_addon", lambda name: self.root), mock.patch.object(film, "_program", lambda: "ffmpeg"), \
                mock.patch.object(film, "inspect", lambda video, length: length), mock.patch.object(film, "_ffmpeg", lambda *args: (film.temp / "video.mp4").write_bytes(b"film")):
            return film.make("you left the milk out", 40, "puck", "auto", "")

    def until(self, true):
        for _ in range(1000):
            if true():
                return
            time.sleep(0.005)
        self.fail("It did not happen in five seconds.")

    def test_the_first_scenes_are_there_long_before_the_last(self):
        there = []

        def shot(number):
            if number == 3:  # While the third scene is chosen, the first two can be watched.
                self.until(lambda: len(self.box.live.reel.scenes) >= 2)
                there.append(self.box.live.reel.view())
            return SHOT
        self.make(self.film(shot=shot))
        reel, seen = self.box.live.reel, there[0]
        self.assertEqual((seen["state"], len(seen["scenes"])), ("making", 2))
        self.assertEqual(reel.parts[seen["scenes"][0]["voice"]], (PLAN["a_first"].encode(), "audio/wav"))
        self.assertIn("milk", seen["things"])
        self.assertEqual(sum(seen["scenes"][1]["groups"]), len(seen["scenes"][1]["words"]))
        self.assertEqual(reel.state, "done")
        self.assertIsNone(reel.film)
        last = reel.view()["scenes"]
        self.assertEqual((len(last), last[-1]["shot"]["end"]), (len(SAID) + 2, "SUBSCRIBE"))
        self.assertEqual([s["shot"] for s in last], self.stages[-1]["shots"])  # The video has the same pictures at the same times.
        self.assertEqual([(s["start"], s["end"], s["words"]) for s in last], [(t["start"], t["end"], t["words"]) for t in self.stages[-1]["timeline"]])
        self.assertEqual([kind for kind, _ in self.seen], ["line"] * len(last) + ["along"])  # Nothing was recorded twice.

    def test_only_what_a_scene_needs_is_drawn_and_only_then(self):
        film = self.film()
        self.make(film)
        self.assertIn("milk", film.drawn)
        drawing, directing = ([n for n, text in enumerate(self.news) if re.search(what, text)] for what in ("^3. Drawing .*milk", "^4. Directing line 2 "))
        self.assertLess(drawing[0], directing[0])
        told = {w for shot in self.stages[-1]["shots"] for w in cartoon.named(shot)}
        self.assertLessEqual(set(film.drawn), told)
        self.assertEqual(set(self.stages[-1]["book"]), set(film.drawn))

    def test_a_thing_that_cannot_be_drawn_is_in_no_scene(self):
        film = self.film(shot=lambda number: {**SHOT, "g_thing": "fridge"})
        draw = film.draw_thing
        with mock.patch.object(film, "draw_thing", lambda name, looks, alive: (None, False) if name == "fridge" else draw(name, looks, alive)):
            self.make(film)
        self.assertNotIn("fridge", {s[k] for s in self.stages[-1]["shots"] for k in ("thing", "also") if k in s})
        self.assertNotIn("fridge", film.drawn)

    def test_a_director_who_knows_nothing_of_it_is_shown_later(self):
        class Play(cartoon.Cartoon):
            def direct(play, lines, cast):
                self.assertTrue(play.drawn)  # All is drawn before, as it always was.
                self.assertFalse(play.undrawn)
                shots = super().direct(lines, cast)
                self.assertEqual(self.box.live.reel.scenes, [])
                return [{**s, "caption": "x", "enters": ["milk"]} for s in shots]
        self.make(self.film(Play))
        reel = self.box.live.reel
        self.assertEqual((reel.state, len(reel.scenes)), ("done", len(SAID) + 2))
        self.assertEqual((reel.scenes[0]["shot"]["caption"], reel.scenes[0]["shot"]["enters"]), ("x", ["milk"]))  # New fields go through untouched.

    def test_a_story_is_shown_scene_by_scene(self):
        scenes = [{"a_first": first, "b_place": place, "c_night": night, "d_mood": mood, "e_caption": ""} for first, place, night, mood in ((1, "harbor", False, "calm"), (6, "tower room", True, "tense"), (12, "harbor", False, "upbeat"))]
        there = []

        def ask(role, request, shape=None, **how):
            fields = shape["properties"] if shape else {}
            if "shots" in fields:
                if there:  # The next scene is asked for while the one before can be watched already.
                    self.until(lambda: len(self.box.live.reel.scenes) >= there[-1] + 1)
                there.append(len(self.box.live.reel.scenes))
            return {"people": KEEPERS, "things": ["clock"]} if "people" in fields else {"scenes": scenes} if "scenes" in fields else {}
        temp = self.root / "temp"
        temp.mkdir()
        film = screenplay.Play(self.box, ask, None, temp)
        film.given = LAMP
        self.make(film)
        self.assertEqual(there[0], 0)
        self.assertGreaterEqual(len(there), 3)
        self.assertEqual(sorted(set(there)), there)
        self.assertEqual([s["shot"] for s in self.box.live.reel.scenes], self.stages[-1]["shots"])
        self.assertEqual([kind for kind, _ in self.seen], ["line"] * len(self.box.live.reel.scenes) + ["along"])  # Nobody had to say a line twice.
        self.assertLessEqual({"mood", "with_does", "enters", "cut"}, set(self.box.live.reel.scenes[1]["shot"]))

    def test_without_a_page_nothing_changes(self):
        del self.box.live
        film = self.film()
        self.make(film)
        self.assertEqual([kind for kind, _ in self.seen], ["all"])
        self.assertIsNone(film.reel)

    def test_a_director_may_change_his_mind(self):
        class Play(cartoon.Cartoon):
            def goodbye(play, channel):
                self.until(lambda: play.voices.given)
                play.voices.given[0] = {**play.voices.given[0], "say": "Something else."}  # As if the first line had been said another way.
                return super().goodbye(channel)
        self.make(self.film(Play))
        self.assertEqual([kind for kind, _ in self.seen][-1], "all")
        reel = self.box.live.reel
        self.assertEqual(reel.parts[reel.scenes[0]["voice"]][0], f"all {PLAN['a_first']}".encode())

    def test_moods_reach_the_voices_and_the_music(self):
        class Play(cartoon.Cartoon):
            voicing = {"milk": ("onyx", 0.9)}

            def shot(play, *args):
                return {**super().shot(*args), "mood": "tense"}
        self.make(self.film(Play))
        lines = [line for kind, line in self.seen if kind == "line"]
        self.assertEqual(lines[0]["voice"], ["puck", 1])
        self.assertIn(["onyx", 0.9], [l["voice"] for l in lines])
        self.assertEqual(lines[1]["way"]["speed"], voices.MOODS["tense"][0])
        self.assertIn("story", self.sounds[-1])
        self.seen.clear()
        (self.root / "temp").rename(self.root / "old")
        self.make(self.film())  # Any other cartoon sounds as before.
        self.assertEqual({json.dumps(line["way"]) for kind, line in self.seen if kind == "line"}, {"{}"})
        self.assertEqual(self.sounds[-1]["mood"], "upbeat")
        self.assertNotIn("story", self.sounds[-1])

    def test_a_film_that_is_stopped_or_fails_says_so(self):
        def shot(number):
            if number == 3:
                self.until(lambda: len(self.box.live.reel.scenes) >= 2)
                if stop:
                    self.box.stopping.set()
                raise RuntimeError("Stopped by the user." if stop else "The model fell over.")
            return SHOT
        for stop, state in ((False, "failed"), (True, "stopped")):
            (self.root / "temp").exists() and (self.root / "temp").rename(self.root / f"old{state}")
            film = self.film(shot=shot)
            with self.assertRaises(RuntimeError):
                self.make(film)
            self.assertEqual((self.box.live.reel.state, len(self.box.live.reel.scenes)), (state, 2))
            self.assertFalse(film.voices.is_alive())

    def test_the_lines_come_to_the_voice_program_one_by_one(self):
        for number, line in enumerate([{"say": "One.", "voice": ["puck", 1], "way": {}}, {"say": "Two.", "voice": ["heart", 1.2], "way": {"speed": 1.1}}, None]):
            (self.root / f"{number}.say").write_text(json.dumps(line), encoding="utf-8")
        self.assertEqual(list(voice_worker.coming(self.root)), [("One.", ["puck", 1], {}), ("Two.", ["heart", 1.2], {"speed": 1.1})])

    def test_windows_holds_on_to_files(self):
        real, held = Path.replace, []

        def replace(path, target):
            if target.suffix == ".say" and held.count(target) < 2:  # A virus scanner looks at every new file.
                held.append(target)
                raise PermissionError(32, "The process cannot access the file because it is being used by another process")
            return real(path, target)
        with mock.patch.object(Path, "replace", replace):
            self.make(self.film())
        self.assertEqual(len(held), 2 * (len(SAID) + 3))
        self.assertEqual((self.box.live.reel.state, len(self.box.live.reel.scenes)), ("done", len(SAID) + 2))
        self.assertEqual(self.seen[-1][0], "along")
        with mock.patch.object(voice_worker.time, "sleep"), self.assertRaises(PermissionError):  # But not for ever.
            voice_worker.patiently(mock.Mock(side_effect=PermissionError))

    def test_a_voice_program_that_breaks_off_is_started_again(self):
        starts = []

        def work(folder, worker, job, out, stopping, **_):
            first = json.loads(job.read_text(encoding="utf-8"))["from"]
            starts.append(first)
            for number, (say, _, _) in enumerate(voice_worker.coming(out, first), first):
                stopping.is_set()
                if number == 2 and len(starts) == 1:
                    raise addons.AddonError("Out of memory.")
                (out / f"{number}.wav").write_bytes(say.encode())
                (out / f"{number}.json").write_text(json.dumps({"lasts": number + 1, "pauses": []}), encoding="utf-8")
        film = mock.Mock(temp=self.root)
        film.box.stopping = threading.Event()
        job = {"lines": ["One.", "Two.", "Three.", "Four."], "cast": [["puck", 1]] * 4}
        with mock.patch.object(addons, "work", work):
            speaker = live.Voices(film, "puck")
            speaker.start()
            speaker.give(job)
            self.assertEqual([said["lasts"] for said in speaker.of(job)], [1, 2, 3, 4])
        self.assertEqual(starts, [0, 2])
        self.assertEqual([call.args[0] for call in film.reel.hear.call_args_list], [0, 1, 2, 3])
        really = threading.Event.wait
        with mock.patch.object(addons, "work", mock.Mock(side_effect=addons.AddonError("It never works."))) as tried, mock.patch.object(live.threading.Event, "wait", lambda *_: False):
            speaker = live.Voices(film, "puck")
            speaker.start()
            really(speaker._started)  # Python itself waits for that, and the line above has switched all waiting off.
            self.assertIsNone(speaker.of(job))  # speak() tries it once more, and says what is wrong.
        self.assertEqual(tried.call_count, 3)

    def test_the_real_program_for_the_voices_never_stays_behind(self):
        """It runs as on a PC, only that nothing is spoken: in a folder with a space and an accent, until Stop, or until whoever started it is gone."""
        out = self.root / "José Ä b"
        out.mkdir()
        program = "import sys, json, voice_worker as w; from pathlib import Path; w.GONE = 40\nfor line in w.coming(Path(sys.argv[1])): print(json.dumps(line), flush=True)"
        begun = subprocess.Popen([sys.executable, "-X", "utf8", "-c", program, out], cwd=Path(voice_worker.__file__).parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
        (out / "0.say").write_text(json.dumps({"say": "Né!", "voice": ["puck", 1], "way": {}}), encoding="utf-8")
        said, why = begun.communicate(timeout=20)
        self.assertEqual((json.loads(said), why.strip(), begun.returncode), (["Né!", ["puck", 1], {}], b"No more lines came.", 1))
        with mock.patch.object(voice_worker, "GONE", 150), mock.patch.object(voice_worker.time, "sleep"), mock.patch.object(voice_worker, "sign", side_effect=[*range(5), *[5] * 99]) as asked:
            with self.assertRaises(SystemExit):
                list(voice_worker.coming(self.root))
        self.assertGreater(asked.call_count, 5)  # As long as the other one gives a sign, it waits.

    def test_the_browsers_end_with_whoever_wanted_the_film(self):
        browser = mock.Mock()
        with mock.patch.object(stage_worker, "browsers", [browser]), mock.patch.object(stage_worker.os, "_exit") as ended, mock.patch.object(stage_worker.time, "sleep"):
            with mock.patch.object(stage_worker, "outlive", return_value=False):  # Nobody knows, so the film goes on.
                stage_worker.follow(7)
            ended.assert_not_called()
            with mock.patch.object(stage_worker.sys, "platform", "linux"), mock.patch.object(stage_worker.os, "getppid", side_effect=[7, 7, 1]):
                stage_worker.follow(7)
        browser.kill.assert_called_once_with()
        ended.assert_called_once_with(1)

    def test_the_player_never_costs_the_film(self):
        film = self.film()
        with mock.patch.object(live.Reel, "_splice", side_effect=KeyError("words")), mock.patch("traceback.print_exc") as told:
            self.make(film)
        self.assertEqual(told.call_count, 1)
        self.assertTrue(self.box.live.reel.broken)
        self.assertEqual(self.box.live.reel.view()["scenes"], [])
        self.assertIn("parts", self.stages[-1])
        self.assertEqual(self.seen[-1][0], "along")

    def test_a_voice_that_does_not_exist_is_said_at_once(self):
        with self.assertRaisesRegex(cartoon.shorts.ShortError, "no voice called morgan"):
            self.film().make("you left the milk out", 40, "morgan", "auto", "")

    def test_no_two_functions_of_the_page_have_one_name(self):
        """The later one wins without a word. An opened chat once had none of his answers in it, and read them out instead."""
        page = Path(cartoon.__file__).with_name("page.html").read_text(encoding="utf-8")
        names = re.findall(r"^\s*(?:async )?function (\w+)\(", page, re.M)
        self.assertEqual({n for n in names if names.count(n) > 1}, set())

    def test_the_player_has_the_same_stage_as_the_video(self):
        page, stage = (STAGE / "live.html").read_text(encoding="utf-8"), (STAGE / "index.html").read_text(encoding="utf-8")
        wanted = re.search(r":\[('people',[^\]]*'play')\]", stage)[1].replace("'", "").split(",")
        self.assertEqual(re.findall(r'src="/live/stage/(\w+)\.js"', page), [*wanted, "live"])
        self.assertLessEqual({f"{n}.js" for n in wanted}, set(stage_worker.FILES))
        self.assertNotRegex(page, r"<script>|<style| style=| on\w+=")  # The page may run nothing that is written into it.
        self.assertNotRegex((STAGE / "live.js").read_text(encoding="utf-8"), r"innerHTML|insertAdjacent|document\.write|\beval\b|Function\(")


class LiveServerTests(Base):
    def setUp(self):
        super().setUp()
        self.agent = Agent(FakeModel([{"content": "Hello."}]), self.box)
        self.server = make_server(self.agent, 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        film = mock.Mock(drawn={"milk": [{"x": 1}]}, crew_too={}, folk=None, own_styles=lambda shots: {}, together=3, timeline=lambda lines, spoken: [{"start": n * 2.0, "end": n * 2.0 + 2, "words": [["Hi", 0, 1]]} for n, _ in enumerate(lines)])
        self.reel = self.box.live.begin(film)
        self.reel.direct([{"say": "Hi"}], [{"who": "</script><script>alert(1)</script>"}], {})
        self.reel.hear(0, {"lasts": 1, "pauses": []}, b"RIFF")

    def get(self, path, method="GET", body=None, **headers):
        line = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=20)
        self.addCleanup(line.close)
        line.request(method, path, body, {k.replace("_", "-"): v for k, v in headers.items()})
        answer = line.getresponse()
        return answer.status, answer.read(), answer.headers

    def test_the_player_gets_everything_and_the_page_may_do_little(self):
        base = f"/live/{self.reel.id}/"
        status, page, headers = self.get(base)
        rule = headers["Content-Security-Policy"]
        self.assertEqual((status, headers["X-Frame-Options"]), (200, "SAMEORIGIN"))
        self.assertIn("default-src 'none'", rule)
        self.assertIn(f"{base};", rule)  # It can ask for this film, and for nothing else of the server.
        self.assertNotIn("unsafe", rule)
        self.assertNotIn(b"alert", page)
        film = json.loads(self.get(base + "film")[1])
        self.assertEqual((len(film["scenes"]), film["state"]), (1, "making"))
        self.assertEqual(json.loads(self.get(f"{base}part/{film['things']['milk']}")[1]), [{"x": 1}])
        status, sound, headers = self.get(f"{base}part/{film['scenes'][0]['voice']}")
        self.assertEqual((status, sound, headers["Cache-Control"], headers["Cross-Origin-Resource-Policy"]), (200, b"RIFF", "no-store", "same-origin"))
        self.assertEqual(json.loads(self.get("/api/state")[1])["live"], {"id": self.reel.id, "state": "making", "ready": 1, "over": False})

    def test_nobody_else_gets_anything(self):
        base, port = f"/live/{self.reel.id}/", self.server.server_address[1]
        for path in (f"/live/{'0' * 32}/film", f"{base}part/99", f"{base}part/-1", f"{base}part/../film", f"{base}../../api/state", "/live/stage/../server.py", "/live/stage/..%2fserver.py", "/live/stage/three/x.js",
                     "/live/stage/films.json", "/live/stage/index.html", "/live/", "/live/film", f"{base}film/x"):
            self.assertEqual(self.get(path)[0], 404, path)
        for headers in ({"Sec_Fetch_Site": "cross-site"}, {"Sec_Fetch_Site": "same-site"}, {"Origin": "https://evil.example"}, {"Origin": "null"}, {"Host": f"evil.example:{port}"}):
            for path in (base, base + "film", base + "part/0", "/live/stage/play.js"):
                self.assertEqual(self.get(path, **headers)[0], 403, (path, headers))
        self.assertEqual(self.get("/live/stage/play.js", Sec_Fetch_Site="same-origin")[0], 200)

    def test_a_page_that_goes_away_fills_no_window(self):
        from http.server import ThreadingHTTPServer
        with mock.patch.object(ThreadingHTTPServer, "handle_error") as told:
            for wrong, count in ((ConnectionAbortedError(10053, "x"), 0), (KeyError("x"), 1)):
                try:
                    raise wrong
                except Exception:
                    self.server.handle_error(None, None)
                self.assertEqual(told.call_count, count)

    def test_news_comes_as_soon_as_there_is_some(self):
        have, began = self.reel.version, time.monotonic()
        threading.Timer(0.2, self.reel.whole).start()
        film = json.loads(self.get(f"/live/{self.reel.id}/film?have={have}")[1])
        self.assertEqual(film["state"], "whole")
        self.assertLess(time.monotonic() - began, 5)

    def test_it_is_forgotten_with_the_chat(self):
        begun = self.reel
        self.get("/api/new", "POST", json.dumps({"private": True}), Content_Type="application/json")
        self.assertEqual(self.get(f"/live/{begun.id}/film")[0], 404)
        again = self.box.live.begin(mock.Mock())
        self.get("/api/close", "POST", "{}", Content_Type="application/json")
        self.assertEqual(self.get(f"/live/{again.id}/film")[0], 404)
        self.assertIsNone(self.box.live.brief())

    def test_a_film_goes_on_when_the_page_is_loaded_again(self):
        from spedicus.agent import server
        stopped = threading.Event()

        def ask(text, think, aloud):
            self.agent.working = True
            try:
                for _ in range(400):
                    if stopped.is_set():
                        return
                    time.sleep(0.01)
                    yield {"type": "progress", "text": "x" * 5000}
            finally:
                self.agent.working = False

        def leave():
            line = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=20)
            line.request("POST", "/api/chat", json.dumps({"message": "hi"}), {"Content-Type": "application/json"})
            line.getresponse().read(100)
            line.close()
        with mock.patch.object(self.agent, "ask", ask), mock.patch.object(self.agent, "stop", stopped.set), mock.patch.object(server, "AWAY", 0.6):
            leave()
            for _ in range(8):  # The page is back, and asks for news.
                self.assertEqual(self.get("/api/state")[0], 200)
                self.assertFalse(stopped.wait(0.15))
            self.assertTrue(stopped.wait(3))  # Now it is really gone.
            stopped.clear()
            self.assertTrue(self.server.server_address and self.wait_idle())
            self.reel.end("done")  # Without a film to watch, closing the page stops the work at once.
            leave()
            self.assertTrue(stopped.wait(0.5))

    def wait_idle(self):
        for _ in range(500):
            if not json.loads(self.get("/api/state")[1])["busy"]:
                return True
            time.sleep(0.01)

    def test_a_program_ends_with_whoever_waits_for_it(self):
        class Broken:
            def is_set(self):
                raise RuntimeError("no")
        before = set(addons.running)
        with mock.patch.object(addons, "end", wraps=addons.end) as ended, self.assertRaises(RuntimeError):
            addons.run([sys.executable, "-c", "import time; time.sleep(60)"], Broken())
        self.assertIsNotNone(ended.call_args[0][0].poll())
        self.assertEqual(set(addons.running), before)


if __name__ == "__main__":
    unittest.main()
