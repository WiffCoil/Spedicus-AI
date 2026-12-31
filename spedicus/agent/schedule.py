"""Make and post a video on fixed days, while Spedicus is running.

It is off until the owner turns it on in Settings, and no tool of the model reaches it. The first videos wait for
the owner's yes. Everything is written down before it is done, so that a restart never makes or posts something twice:
when in doubt it posts nothing and says so.
"""
import copy
import datetime
import json
import re
import secrets
import threading
import time
from pathlib import Path

from . import explain, inspiration, series, shorts, styles
from .youtube import WHO, PostError, read_post

KINDS, SITES = ("short", "cartoon", "story", "series"), {"tiktok": "TikTok", "youtube": "YouTube"}
FIRST, MOST_FIRST = 3, 10  # Videos that wait for a yes before it goes by itself.
GIVE_UP = 3  # Failures in a row. After that it turns itself off.
QUIET = 120  # Seconds without a chat before a video is begun. Nobody can chat while one is made.
EVERY = 20  # Seconds between two looks at the clock.
OPEN = ("waiting", "yes", "posting", "failed", "held")  # The next part of a series waits until this one is out or gone from the list.
KEPT, TOPICS = 12, 40  # Finished videos shown in Settings, and old topics that are not taken again.
STATES = ("making", "waiting", "yes", "posting", "posted", "held", "failed")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
USUAL = {"on": False, "days": [], "time": "18:00", "what": "", "kind": "short", "where": "tiktok", "who": "private", "first": FIRST,
         "fresh": False, "approved": 0, "failed": 0, "last": "", "note": "", "topics": [], "videos": []}
IDEA = ("You choose what the next video of somebody's channel is about.", "The channel is about: {what}\nThese videos exist already:\n{had}\n\nChoose one new {kind}. "
        "It has to fit the channel and be about something else than the ones above. Write it in one plain sentence of at most 15 words.")
CHOICE = {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]}


def _sound(what):
    """Whether a file on the disk can be this schedule. A damaged one must not post anything."""
    return (isinstance(what, dict) and all(type(what.get(k)) is type(v) for k, v in USUAL.items()) and _fits(what)
            and all(isinstance(t, str) for t in what["topics"]) and what["approved"] >= 0
            and all(isinstance(v, dict) and all(isinstance(v.get(k), str) for k in ("id", "state", "video", "where", "who", "told", "made"))
                    and v["state"] in STATES and v["where"] in SITES and v["who"] in WHO for v in what["videos"]))


def _fits(what):
    return (all(type(d) is int and 0 <= d <= 6 for d in what["days"]) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", what["time"])
            and what["kind"] in KINDS and what["where"] in SITES and what["who"] in WHO and 1 <= what["first"] <= MOST_FIRST)


def doubts(video):
    """What stands in the way of posting a video by itself: facts that nobody could confirm, or None."""
    try:
        found = video.with_name("facts.txt").read_text(encoding="utf-8")
    except OSError:
        return "Its facts.txt is missing, so nobody can say whether its facts are right."
    bad = [l for l in found.splitlines() if l.startswith("NOT CONFIRMED")]
    if not bad:
        return None
    return "These facts could not be confirmed: " + (" ".join(l.partition(": ")[2] for l in bad if l != shorts.UNCONFIRMED) or "all of them, because no source could be reached.")



def unsure(video):
    """What the owner should look at before this one goes out, or "". Nothing in it is known to be wrong, but nobody has read it yet, so it does not go by itself."""
    found = video.with_name("facts.txt").read_text(encoding="utf-8").splitlines()
    alone = [say.partition(": ")[2] for say, why in zip(found, found[1:]) if why.strip().startswith(f"{explain.COMMON}:")]
    return " ".join([l.partition(": ")[2] for l in found if l.startswith("LOOK AT THIS: ")] + ["No source that he read says this, so look whether it is right: " + " ".join(alone)] * bool(alone))


class Schedule:
    def __init__(self, agent, desk, path, now=datetime.datetime.now):
        self.agent, self.desk, self.path, self.now = agent, desk, Path(path), now
        self.lock, self.wake = threading.RLock(), threading.Event()
        self.busy = self.over = False
        self.doing = ""  # What it is at, in words.
        self.saved = copy.deepcopy(USUAL)
        try:
            found = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(found, dict):
                found.setdefault("fresh", False)  # From before there were styles of his own.
            if not _sound(found):
                raise ValueError
            self.saved = found
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            self.saved["note"] = "The schedule could not be read, so it is off. Set it again."
        self._broke_off()

    def _broke_off(self):
        """Nothing is going on, so what still says so was cut off: Spedicus was closed, the PC went off or the disk is full."""
        for video in self.saved["videos"]:
            if video["state"] == "making":
                video.update(state="failed", told="It broke off while he made it.")
            elif video["state"] == "posting":
                video.update(state="failed", told=f"It broke off on its way to {SITES[video['where']]}. Look there first. Try again only if it did not arrive.")

    def _save(self):
        draft = self.path.with_suffix(".tmp")
        draft.write_text(json.dumps(self.saved, ensure_ascii=False), encoding="utf-8")
        draft.replace(self.path)

    # What the owner sees and sets.

    def view(self):
        with self.lock:
            videos, saved = [], self.saved
            for video in reversed(saved["videos"]):
                title = text = ""
                if video["video"]:
                    try:  # The owner may have edited it meanwhile.
                        title, text = read_post(Path(video["video"]).parent)
                    except (PostError, OSError, ValueError):
                        pass
                videos.append({**video, "title": title, "text": text, "site": SITES[video["where"]]})
            return {**{k: saved[k] for k in ("on", "days", "time", "what", "kind", "where", "who", "first", "fresh", "approved", "note")}, "videos": videos, "doing": self.doing,
                    "next": self._next(), "series": self._titles(), "ready": {site: self._account(site).connected for site in SITES}, "online": self.agent.toolbox.online}

    def _titles(self):
        """The series that are not out to the end, to choose from."""
        try:
            return [s["title"] for s in series.Shelf(self.agent.toolbox.home).all() if series.to_send(s)]
        except series.SeriesError:
            return []

    def brief(self):
        """For the button on the page: is there something to look at?"""
        with self.lock:
            return {"on": self.saved["on"], "doing": self.doing, "waiting": sum(v["state"] == "waiting" for v in self.saved["videos"]),
                    "trouble": bool(self.saved["note"]) or any(v["state"] in ("held", "failed") for v in self.saved["videos"])}

    def _account(self, site):
        return getattr(self.agent.toolbox, site)

    def _at(self, day):
        return datetime.datetime.combine(day, datetime.time.fromisoformat(self.saved["time"]))

    def _next(self):
        today = self.now().date()
        for day in (today + datetime.timedelta(n) for n in range(8)):
            if self.saved["on"] and day.weekday() in self.saved["days"] and day.isoformat() > self.saved["last"]:
                return self._at(day).isoformat()
        return None

    def set(self, wish):
        """What the owner chose in Settings."""
        if not isinstance(wish, dict):
            raise ValueError("Bad request")
        with self.lock:
            new = {**self.saved, **{k: wish[k] for k in ("on", "days", "time", "what", "kind", "where", "who", "first", "fresh") if k in wish}}
            if any(type(new[k]) is not type(USUAL[k]) for k in USUAL) or not _fits(new):
                raise ValueError("Something in the schedule is not filled in right. Look at the days, the time and the number.")
            new["days"], new["what"] = sorted(set(new["days"])), " ".join(new["what"].split())[:300]
            if new["on"]:
                if not new["days"]:
                    raise ValueError("Choose at least one day.")
                if not self.agent.toolbox.online:
                    raise ValueError("Spedicus was started offline, so it cannot post.")
                if not self._account(new["where"]).connected:
                    raise ValueError(f"Connect {SITES[new['where']]} first. It is higher up on this page.")
            if any(new[k] != self.saved[k] for k in ("what", "kind", "where", "who")):  # The owner said yes to something else.
                new["approved"] = 0
            new["approved"] = min(new["approved"], new["first"])
            # A time that is over today does not count any more, and neither does a day before today.
            now, today = self.now(), self.now().date()
            done = self.saved["last"] == today.isoformat()
            self.saved, new["note"], new["failed"] = new, "", 0
            new["last"] = (today if done or now >= self._at(today) else today - datetime.timedelta(1)).isoformat()
            if not new["on"]:
                self._halt()
            self._save()
        self.wake.set()

    def _halt(self):
        """Nothing goes on by itself: what has a yes but is not on its way yet waits again."""
        for video in self.saved["videos"]:
            if video["state"] == "yes":
                video["state"] = "waiting"
        self.stop()

    def answer(self, which, yes):
        """The owner's yes or no to a video. A no takes it off the list; the file stays."""
        with self.lock:
            video = next((v for v in self.saved["videos"] if v["id"] == which), None)
            if not video:
                raise ValueError("That video is no longer on the list.")
            if video["state"] in ("making", "posting"):
                raise ValueError("Spedicus is busy with it. Stop that first.")
            if not yes:
                self.saved["videos"].remove(video)
                if video["state"] == "waiting" and video.get("part"):
                    series.again(self.agent.toolbox.home, *video["part"])  # Without this part nobody could follow the story, so there will be a better one.
            elif video["state"] == "waiting":
                video["state"], self.saved["approved"] = "yes", min(self.saved["first"], self.saved["approved"] + 1)
            elif video["state"] == "failed" and video["video"]:
                video["state"] = "yes"
            elif video["state"] != "yes":
                raise ValueError("The schedule does not post this one. Ask for it in the chat if you want it posted all the same.")
            self._save()
        self.wake.set()

    def seen(self):
        with self.lock:
            self.saved["note"] = ""
            self._save()

    def shows(self, path):
        with self.lock:
            return bool(path) and any(v["video"] == path for v in self.saved["videos"])

    # Its work

    def start(self):
        threading.Thread(target=self._live, daemon=True).start()

    def close(self):
        self.over = True
        self.stop()
        self.wake.set()

    def stop(self):
        """Drop what it is at, if it is at something."""
        with self.lock:
            if self.busy:
                self.agent.stop()

    def _live(self):
        while not self.over:
            self.wake.clear()
            try:
                self.tick()
            except Exception as exc:  # Such as a full disk. It is told on the page and looked at again later.
                self.saved["note"] = f"The schedule had a problem: {exc}"
            self.wake.wait(EVERY)

    def tick(self):
        """Look at the clock and the list, and do at most one thing."""
        self._missed()
        video = next((v for v in self.saved["videos"] if v["state"] == "yes"), None)
        if not video and (not self._due() or time.monotonic() - self.desk.used < QUIET):
            return
        if self.agent.leak or self.agent.toolbox.private or not self.desk.lock.acquire(timeout=EVERY):  # Later, then.
            return
        try:
            with self.lock:  # The owner may have changed their mind meanwhile.
                if self.over or self.agent.toolbox.private or not (video["state"] == "yes" and video in self.saved["videos"] if video else self._due()):
                    return
                self.agent.toolbox.stopping.clear()
                self.busy = True
            if video:
                self._post(video)
            else:
                self._make()
        finally:
            with self.lock:
                self.busy, self.doing = False, ""
                self._broke_off()
            self.desk.leave()

    def _due(self):
        now, today = self.now(), self.now().date()
        return self.saved["on"] and today.weekday() in self.saved["days"] and now >= self._at(today) and today.isoformat() > self.saved["last"]

    def _missed(self):
        """Days that went by while Spedicus was off or busy are not made up for, or a holiday would end in a flood."""
        with self.lock:
            if not self.saved["on"]:
                return
            today = self.now().date()
            gone = [d for d in (today - datetime.timedelta(n) for n in range(1, 8)) if d.weekday() in self.saved["days"] and d.isoformat() > self.saved["last"]]
            if gone:
                self.saved["last"] = gone[0].isoformat()
                self.saved["note"] = f"No video was made on {DAYS[gone[0].weekday()]}, because Spedicus was off or busy. It goes on with the next day."
                self._save()

    def _box(self):
        """The same tools, but nothing of it gets into the chat that is open."""
        box = copy.copy(self.agent.toolbox)
        box.live, box.scheduled = None, True  # Nobody waits for these films in the chat.
        box.made, box.said, box.refused, box.wished, box.asked, box.turn, box.chat, box.tell = [], [], {}, {}, "", 0, None, self._tell
        box.fresh = None
        return box

    def _tell(self, text):
        self.doing = "Making a video for your schedule. " + re.sub(r"^\d+\. ", "", text)

    def _stopped(self):
        return self.agent.toolbox.stopping.is_set()

    def _failed(self, video, why):
        with self.lock:
            stopped = self._stopped()
            video.update(state="failed", told="You stopped it." if stopped and not video["video"] else re.sub(r"^Error: ", "", why)[:600])
            if not stopped:
                self.saved["failed"] += 1
                if self.saved["failed"] >= GIVE_UP and self.saved["on"]:
                    self.saved["on"] = False
                    self.saved["note"] = f"The schedule turned itself off, because it did not work {GIVE_UP} times in a row. The last problem: {video['told']}"
            self._save()

    def _next_part(self, what):
        """(the series whose turn it is, the number of its next part, why there is none today). No series and no reason: a new one is begun."""
        shelf = series.Shelf(self.agent.toolbox.home)
        there = shelf.all()
        same = [s for s in there if shorts.bare(s["title"]) == shorts.bare(what)] if what else []
        if same and not series.to_send(same[-1]):
            return None, 0, f"All {len(same[-1]['parts'])} parts of {same[-1]['title']} are out. Ask Spedicus in the chat for more parts of it, or change here what the schedule is about."
        mine = same[-1] if same else next((s for s in there if s["by"] == "schedule" and series.to_send(s)), None)  # What was begun in the chat is only posted if its title stands here.
        if not mine:
            return None, 0, ""
        number = series.to_send(mine)
        held = next((v for v in self.saved["videos"] if (v.get("part") or [""])[0] == mine["id"] and v["state"] in OPEN and v["video"]), None)
        return mine, number, "" if not held else (f"No new video was made: part {held['part'][1]} of {mine['title']} " + (
            "waits for your yes or no" if held["state"] == "waiting" else "has not gone out yet") + ", and the parts go out one after the other.")

    def _make(self):
        with self.lock:
            saved = self.saved
            saved["last"] = self.now().date().isoformat()  # Before anything is made: whatever happens now, this day is done.
            unanswered, left = sum(v["state"] == "waiting" for v in saved["videos"]), saved["first"] - saved["approved"]
            if unanswered >= (left if left > 0 else max(FIRST, saved["first"])):  # Later ones can wait too, if there is something to look at.
                saved["note"] = f"No new video was made on {DAYS[self.now().weekday()]}: {unanswered} {'waits' if unanswered == 1 else 'wait'} for your yes or no."
                return self._save()
            story, number = None, 0
            if saved["kind"] == "series":
                try:
                    story, number, why = self._next_part(saved["what"])
                except series.SeriesError as exc:
                    why = str(exc)
                if why:
                    saved["note"] = why
                    return self._save()
            video = {"id": secrets.token_hex(8), "state": "making", "video": "", "where": saved["where"], "who": saved["who"], "told": "", "made": self.now().isoformat(timespec="minutes")}
            finished = [v for v in saved["videos"] if v["state"] in ("posted", "held", "failed")]
            saved["videos"] = [v for v in saved["videos"] if v not in finished[:max(0, len(finished) - KEPT)]] + [video]
            what, kind, had = saved["what"], saved["kind"], saved["topics"][-TOPICS:]
            fresh = saved["fresh"] or styles.new_one(what)  # "Sea animals, in a new art style each time" is about sea animals.
            what = styles.without(what) if what else ""
            what = "" if styles.new_one(what) else what
            self._save()
        self._tell("Choosing what it is about.")
        box = self._box()
        box.new_style = fresh
        if not self._account(video["where"]).connected:  # Better now than after half an hour of work.
            return self._failed(video, f"{SITES[video['where']]} is not connected any more. Connect it again in Settings.")
        try:
            topic = "your idea"
            if kind == "series" and (story or not what):
                topic = ""
            elif kind == "short" and (about := explain.about_animals(f"{what} video")) and (known := explain.own_idea(box.home, about=about)):  # Facts that were checked, as long as there are new ones.
                topic = known
            elif kind == "story" and (not what or inspiration.wanted(f"a story from {what}") and not inspiration.about(what)):  # Old books or quarrels as on Reddit: he finds the idea there, and by dice if nothing is said.
                topic = ""
            elif what or kind == "cartoon":
                role, request = IDEA
                topic = box.asker(role, request.format(what=what or "funny things that go wrong in everyday life", had="\n".join(f"- {t}" for t in had) or "None yet.",
                                                       kind="question or topic with true facts that can be looked up" if kind == "short" else "made-up story in several parts, with somebody who wants something and what stands in the way" if kind == "series" else "made-up story with two or three people, one of whom wants something, and what stands in the way" if kind == "story" else "funny thing that goes wrong, for a made-up cartoon"),
                                  CHOICE, steady=False)["topic"].strip()[:300]
            if story and series.to_film(story) != number:  # It was filmed in the chat already.
                box.made.append(Path(story["parts"][number - 1]["film"]))
                worked, text = True, ""
            else:
                worked, text = box.run(*{"short": ("make_short", {"topic": topic}), "cartoon": ("make_cartoon", {"idea": topic}), "story": ("animate_story", {"idea": topic, "ideas_from": inspiration.wanted(f"a story from {what}")}), "series": ("make_series", {"series": story["title"]} if story else {"idea": topic})}[kind])
            if not worked or not box.made:
                return self._failed(video, text)
            title, _ = read_post(box.made[-1].parent)
            if kind == "series":
                part = next(([s["id"], n, s["title"]] for s in series.Shelf(self.agent.toolbox.home).all() for n, p in enumerate(s["parts"], 1) if p["film"] == str(box.made[-1])), None)
                if not part:
                    return self._failed(video, "The film was made, but it could not be found in the list of series.")
                video["part"], title = part[:2], part[2]
            bad = doubts(box.made[-1])
            look = "" if bad else unsure(box.made[-1])
        except (RuntimeError, OSError, ValueError, PostError, series.SeriesError) as exc:
            return self._failed(video, str(exc))
        with self.lock:
            video.update(video=str(box.made[-1]), state="held" if bad else "waiting", told=f"{bad} You can still ask for it in the chat." if bad else look)
            self.saved["topics"] = [*(t for t in self.saved["topics"] if t != title), title][-TOPICS:]
            # The settings count as they are now, not as they were when it began.
            alone = not bad and not look and self.saved["on"] and self.saved["approved"] >= self.saved["first"] and not self._stopped()
            self.saved["failed"] = self.saved["failed"] if alone else 0
            self._save()
        if alone:
            self._post(video)

    def _post(self, video):
        site, path = SITES[video["where"]], Path(video["video"])
        if not self._account(video["where"]).connected:
            return self._failed(video, f"{site} is not connected any more. Connect it again in Settings, then try again.")
        if path.is_file() and (bad := doubts(path)):
            with self.lock:
                video.update(state="held", told=f"{bad} You can still ask for it in the chat.")
                return self._save()
        with self.lock:
            if video not in self.saved["videos"] or self._stopped():  # A no or a stop in the last moment.
                video["state"] = "waiting"
                return self._save()
            video["state"] = "posting"  # Written down first. If the PC goes off now, nobody posts it a second time by themselves.
            self._save()
        self.doing = f"Sending a video to {site}."
        worked, text = self._box().run(*(("send_to_tiktok", {"video": video["video"]}) if video["where"] == "tiktok" else
                                         ("post_video", {"video": video["video"], "visibility": video["who"]})))
        if not worked:
            return self._failed(video, text)
        with self.lock:
            video.update(state="posted", told=text.splitlines()[0] if video["where"] == "youtube" else "In your TikTok inbox, and not posted yet. Open TikTok on your phone, tap the message in "
                         "the inbox, paste the text, switch on the label for AI-generated content and post it.")
            self.saved["failed"] = 0
            self._save()
        if video.get("part"):
            series.went(self.agent.toolbox.home, *video["part"], f"{site}, by the schedule")
