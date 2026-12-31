"""A cartoon that can be watched while it is still being made.

The drawn stage shows any moment of a film as soon as it is asked to, in any browser. So the page does not have to wait for
the video, which takes half an hour: as soon as a line has its picture and its voice, stage/live.js plays it in the chat, with the
voices as the clock. A Reel is one film as far as it is known. It lives in memory only and is gone with the next film or chat,
so a private chat leaves nothing behind.
"""
import contextlib
import functools
import json
import secrets
import sys
import threading
import time
import traceback

from . import addons, shorts
from .voice_worker import patiently

WAIT = 10  # Seconds that a question for news stays open. The player asks again at once.
DAY = 86400  # The voices wait for the director as long as it takes, on any computer. Stop, a failure and the end of the film end them.


def spared(work):
    """What is shown meanwhile is an extra. If it fails, the player says so, and the film itself is still made."""
    @functools.wraps(work)
    def careful(self, *args):
        with self.news:
            if self.broken:
                return
            try:
                work(self, *args)
            except Exception:  # Whatever it is.
                traceback.print_exc(file=sys.stderr)
                self.broken, self.state = True, "failed"
                self._tell()
    return careful


class Reel:
    """One film: the scenes so far, and what they are drawn and spoken with."""

    def __init__(self, film):
        self.film, self.id, self.version = film, secrets.token_hex(16), 0
        self.state = "making"  # Then "whole" once all scenes are there and only the video is still made; at the end "done", "stopped" or "failed".
        self.lines, self.shots, self.spoken, self.scenes = [], [], {}, []
        self.parts, self.things, self.puppets, self.people, self.own = [], {}, {}, {}, {}  # A part is a voice, a thing or a person, and is fetched once by its number.
        self.news, self.broken = threading.Condition(), False

    def _part(self, data, kind):
        self.parts.append((data, kind))
        return len(self.parts) - 1

    def _pack(self, had, name, what):
        """The number of a thing or a person. What was drawn anew gets a new one."""
        if name not in had or had[name][0] is not what:
            had[name] = what, self._part(json.dumps(what).encode(), "application/json")

    @spared
    def direct(self, lines, shots, puppets):
        """What is seen, as far as that is known. Every call brings everything, since a director may still change his mind."""
        self.lines, self.shots = list(lines), list(shots)
        for name, drawn in self.film.drawn.items():
            self._pack(self.things, name, drawn)
        for name, puppet in puppets.items():
            self._pack(self.puppets, name, puppet)
        own = getattr(self.film, "own_styles", None)
        self.own = dict(own) if isinstance(own, dict) else {}  # {id: design} of the art styles of his own that the film uses; see stage/studio.js.
        self.people = {**self.film.crew_too, **(self.film.folk.own if self.film.folk else {})}
        self._splice()

    @spared
    def hear(self, number, voice, sound):
        """The voice of a line. The same line spoken again replaces it."""
        if number not in self.spoken or self.parts[self.spoken[number][1]][0] != sound:
            self.spoken[number] = voice, self._part(sound, "audio/wav")
            self._splice()

    def _splice(self):
        """The scenes from the first to the last that has everything. A later one waits for those before it."""
        ready = next((n for n in range(len(self.shots)) if n not in self.spoken or n >= len(self.lines)), len(self.shots))
        timeline = self.film.timeline(self.lines[:ready], [self.spoken[n][0] for n in range(ready)])
        scenes = [{"shot": shot, **when, "groups": [len(g) for g in shorts.groups(when["words"], self.film.together)], "voice": self.spoken[n][1]}
                  for n, (shot, when) in enumerate(zip(self.shots, timeline))]
        if scenes != self.scenes:
            self.scenes = json.loads(json.dumps(scenes))  # A copy, because the shots are still worked on.
            self._tell()

    def _tell(self):
        self.version += 1
        self.news.notify_all()

    def whole(self):
        with self.news:
            if not self.broken:
                self.state = "whole"
                self._tell()

    def end(self, state):
        with self.news:
            self.state, self.film = state, None  # The film holds on to much more than what is shown.
            self._tell()

    @property
    def over(self):
        return self.film is None

    def view(self, have=-1):
        """Everything but the parts. With the number of what the player has, it waits a little for something new."""
        with self.news:
            if self.state == "making" and self.version == have:
                self.news.wait(WAIT)
            return {"version": self.version, "state": self.state, "scenes": self.scenes, "people": self.people, "own": self.own,
                    "things": {name: number for name, (_, number) in self.things.items()}, "puppets": {name: number for name, (_, number) in self.puppets.items()}}

    def brief(self):
        return {"id": self.id, "state": self.state, "ready": len(self.scenes), "over": self.over}


class Show:
    """What the page can play now. The server gives one to the toolbox; without it, films are made as if nobody could watch."""
    reel = None

    def begin(self, film):
        self.clear()
        self.reel = Reel(film)
        return self.reel

    def clear(self):
        """Forget the film. Its player has fetched everything it needs once the film was finished."""
        if self.reel and not self.reel.over:
            self.reel.end("stopped")
        self.reel = None

    def brief(self):
        return self.reel.brief() if self.reel else None

    def find(self, key):
        return self.reel if self.reel and secrets.compare_digest(self.reel.id, key) else None


class Voices(threading.Thread):
    """Records the lines while the film is still being directed: the voices run on the processor, and the chat model mostly on the graphics card.
    How a line is said can depend on its scene, so each one goes to the program that speaks once its scene is chosen. That program loads its model only once."""

    def __init__(self, film, voice):
        super().__init__(daemon=True)
        self.film, self.voice, self.enough, self.told, self.spoken = film, voice, threading.Event(), 0, []
        self.given = []  # What it was asked to say, as in the job for all lines at once.
        self.signed, self.whole = 0, False

    def is_set(self):
        """addons.run asks this many times a second, to know whether to stop. So it is also the moment to pick up what is ready,
        and to let the program that speaks know that somebody is still here. Whatever happens here, it has to come to an answer: otherwise nobody would end that program."""
        try:
            if time.monotonic() - self.signed > 5:
                (self.film.temp / "here").touch()
                self.signed = time.monotonic()
            self.pick_up()
        except (OSError, ValueError):
            pass  # Next time.
        return self.enough.is_set() or self.film.box.stopping.is_set()

    def pick_up(self):
        while (note := self.film.temp / f"{self.told}.json").is_file():
            said, sound = json.loads(patiently(lambda: note.read_text(encoding="utf-8"))), patiently((self.film.temp / f"{self.told}.wav").read_bytes)
            self.film.reel.hear(self.told, said, sound)
            self.spoken.append(said)
            self.told += 1

    def _give(self, line):
        draft = self.film.temp / "next"
        patiently(lambda: draft.write_text(json.dumps(line), encoding="utf-8"))
        patiently(lambda: draft.replace(self.film.temp / f"{len(self.given)}.say"))  # Never seen half written.
        self.given.append(line)

    @staticmethod
    def _each(job):
        """The lines of a job, one by one, as they look once they were written down and read again."""
        return json.loads(json.dumps([{"say": say, "voice": who, "way": way} for say, who, way in zip(job["lines"], job["cast"], job.get("ways") or [{}] * len(job["lines"]))]))

    def give(self, job):
        """Have the lines said that are new in this job."""
        for line in self._each(job)[len(self.given):]:
            self._give(line)

    def run(self):
        for attempt in range(3):  # If the program breaks off, for want of memory perhaps, another one goes on where it was. Otherwise nothing more could be watched until the end.
            file = self.film.temp / f"along{attempt}.json"
            try:
                self.pick_up()
                file.write_text(json.dumps({"along": True, "from": self.told, "voice": self.voice, "speed": shorts.SPEED}), encoding="utf-8")
                addons.work(self.film._addon("voice"), "voice", file, self.film.temp, stopping=self, timeout=DAY)
                self.pick_up()
                self.whole = True
                return
            except Exception:  # speak() tries once more, and then says what is wrong.
                if self.enough.wait(attempt) or self.film.box.stopping.is_set():
                    return

    def of(self, job):
        """What was recorded, if all of it is what is wanted. If something has changed since, this stops, so that two programs never write the same files."""
        wanted = self._each(job)
        if fits := wanted[:len(self.given)] == self.given:
            self.give(job)
            self._give(None)
        else:
            self.enough.set()
        self.join()
        return self.spoken if fits and self.whole else None


@contextlib.contextmanager
def follow(film):
    """While this film is made, it can be watched, if there is a page and its stage is the drawn one. However it ends, the player hears of it."""
    show = getattr(film.box, "live", None)
    film.reel = show.begin(film) if show and not film.solid and not film.style else None
    state = "failed"
    try:
        yield
        state = "done"
    finally:
        if film.voices:  # The folder that it writes to is about to be deleted.
            film.voices.enough.set()
            film.voices.join()
        if film.reel:
            film.reel.end("stopped" if state == "failed" and film.box.stopping.is_set() else state)
