"""A story in several parts, each a film of its own, that are posted one after the other.

A small model that is told to go on with a story forgets who was in it, solves everything at once or tells the same part again. So the
whole story is thought up first, then cut into parts of which each ends in the middle of something, and only then is one part after the
other written, with the plan and the last words of the part before in front of him. What a program can check is checked by the program,
and that a part stops where one wants to know more is never left to luck: if he does not get there, the sentence from the plan is put there.
"""
import datetime
import json
import re
import secrets
from pathlib import Path

from . import cartoon, chain, elements, screenplay, shorts, stories

FILE = "series.json"  # In the data folder. The texts are also written into the current folder, to be read.
FEWEST, MOST, USUAL = 2, 12, 5
MOST_PARTS = 60  # Of one series, however often it goes on.
TRIES = 3
form, rows = cartoon.form, cartoon.rows
SENT = "video posted.txt"  # What tools.Toolbox._went writes next to a video that went out.

EXAMPLE = """Title: The Uninvited Bride
People: Olga, a wedding singer, wants to be paid and go home. Viktor, the groom, wants to know whom he is marrying.
The question: Who is the bride?
The secret: The bride is Olga's twin sister, whom Olga has never invited to anything.
Part 1, Nobody Knows Her: Olga sings at a wedding in a castle. Viktor whispers to her that he has never seen the bride before. Olga asks every guest, and nobody knows her. It ends with: The bride lifts her veil, and she has Olga's face.
Part 2, The Locked Room: Olga chases the bride down the hallway and locks her in a room. She wants to prove who the real Olga is, so she looks for her papers. But Viktor holds the wrong one by the hand now. It ends with: The papers are gone, and Olga is locked in herself.
Part 3, The Last Song: Olga climbs out of the window and lets them both sing in front of everybody. The bride sings the lullaby that only one other person knows. Olga stops in the middle of the song. It ends with: Olga moves over and gives her sister the microphone."""
TAKEN = {"Olga", "Viktor"}


class SeriesError(Exception):
    """Something the user should know about."""


def clip(value, most=400):
    return " ".join(str(value or "").split()).strip(' "\u201c\u201d')[:most] if isinstance(value, (str, int, float)) else ""


def sentence(text, most=16):
    """The first sentence of it, if it is short enough to be heard in one breath, or ""."""
    first = next(iter(shorts.split_script(clip(text))), "")
    return first.rstrip(".!?\u2026 ") + (first[-1] if first[-1:] in "!?" else ".") if first and len(first.split()) <= most else ""


# What is kept

def _sound(one):
    return (isinstance(one, dict) and all(isinstance(one.get(k), str) for k in ("id", "title", "idea", "by", "made", "question", "secret", "voice", "music", "channel")) and type(one.get("seconds")) is int
            and isinstance(one.get("cast"), dict) and isinstance(one.get("people"), list) and all(isinstance(p, str) for p in one["people"]) and isinstance(one.get("parts"), list) and one["parts"]
            and all(isinstance(p, dict) and all(isinstance(p.get(k), str) for k in ("title", "happens", "ends", "text", "film", "sent")) for p in one["parts"]))


class Shelf:
    """All series, the oldest first."""

    def __init__(self, home):
        self.file = Path(home) / FILE

    def all(self):
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as exc:  # An empty list would be written over it.
            raise SeriesError(f"The file with your series cannot be read: {self.file}. Move it away to start afresh.") from exc
        found = [s for s in found if _sound(s)] if isinstance(found, list) else []
        for one in found:
            for part in one["parts"]:
                if part["film"] and not part["sent"] and (note := Path(part["film"]).with_name(SENT)).is_file():  # It went out, from the chat or by the schedule.
                    part["sent"] = note.read_text(encoding="utf-8", errors="replace").strip()[:300] or "sent"
        return found

    def save(self, series):
        kept = [s for s in self.all() if s["id"] != series["id"]]
        self.file.parent.mkdir(parents=True, exist_ok=True)
        draft = self.file.with_suffix(".tmp")
        draft.write_text(json.dumps(sorted([*kept, series], key=lambda s: s["made"]), ensure_ascii=False, indent=1), encoding="utf-8")
        draft.replace(self.file)

    def find(self, name):
        """The series that is meant: by its title, or by a part of it. None if there is none like that."""
        there, bare = self.all()[::-1], shorts.bare(name)
        if not bare:
            return None
        same = [s for s in there if shorts.bare(s["title"]) == bare]
        return next(iter(same or [s for s in there if len(bare) > 3 and (bare in shorts.bare(s["title"]) or shorts.bare(s["title"]) in bare)]), None)

    def last(self):
        """The one that was made last, and of those rather one that is not filmed to the end."""
        there = self.all()[::-1]
        return next((s for s in there if to_film(s)), there[0] if there else None)


def to_film(series):
    """The number of the first part without a film, or 0. What was sent is done, even if its film is gone."""
    return next((n for n, p in enumerate(series["parts"], 1) if not p["sent"] and not (p["film"] and Path(p["film"]).is_file())), 0)


def to_send(series):
    """The number of the first part that has not gone out, or 0. Never one after it, or people would see the end first."""
    return next((n for n, p in enumerate(series["parts"], 1) if not p["sent"]), 0)


def again(home, which, number):
    """The owner did not like this part: it is written and filmed anew, by the same plan. The film that is there stays on the disk."""
    shelf = Shelf(home)
    series = next((s for s in shelf.all() if s["id"] == which), None)
    if series and 0 < number <= len(series["parts"]) and not series["parts"][number - 1]["sent"]:
        series["parts"][number - 1].update(text="", film="")
        shelf.save(series)


def went(home, which, number, how):
    """This part is out."""
    shelf = Shelf(home)
    series = next((s for s in shelf.all() if s["id"] == which), None)
    if series and 0 < number <= len(series["parts"]) and not series["parts"][number - 1]["sent"]:
        series["parts"][number - 1]["sent"] = how[:300] or "sent"
        shelf.save(series)


def listed(series):
    """What the user and the model need to know about it."""
    state = lambda p: "posted or sent" if p["sent"] else f"filmed: {p['film']}" if p["film"] and Path(p["film"]).is_file() else "written, not filmed" if p["text"] else "planned"
    return f"{series['title']}, {len(series['parts'])} parts\n" + "\n".join(f"Part {n}, {p['title']}: {state(p)}" for n, p in enumerate(series["parts"], 1))


# Thinking it up and writing it

class Writer:
    def __init__(self, box, ask):
        self.box, self.ask, self.shelf = box, ask, Shelf(box.home)
        self.teller = stories.Teller(box, ask)

    def plan(self, idea, count, seconds, voice="heart", music="auto", channel="", by="user"):
        """A new series, planned to its end and not written yet."""
        if stories.open_wish(idea):
            idea = stories.invent(self.box.home, idea)
        self.box.tell("1. Thinking up the whole story.")
        told = self.tell(idea, count)
        self.box.tell(f"1. Planning the {count} parts.")
        made = self.cut(f"The story: {idea}\nWhat happens in it, from the beginning to the end:\n{told}", told, count, idea)
        title = re.sub(r"[.!?:]+(?= |$)", "", made["title"])
        while self.shelf.find(title) and shorts.bare(self.shelf.find(title)["title"]) == shorts.bare(title):  # Two of one name could not be told apart.
            number = re.search(r" (\d+)$", title)
            title = f"{title[:number.start()]} {int(number[1]) + 1}" if number else f"{title} 2"
        series = {"id": secrets.token_hex(6), "title": title, "idea": idea, "by": by, "made": datetime.datetime.now().isoformat(timespec="microseconds"), "question": made["question"], "secret": made["secret"], "people": made["people"],
                  "parts": made["parts"], "cast": {}, "voice": voice, "music": music, "channel": channel, "seconds": seconds}
        self.shelf.save(series)
        return series

    def tell(self, idea, count):
        """All of it in one breath, first: parts that are thought up one by one lead nowhere."""
        hook, fault, best, known = not stories.GENTLE.search(idea), "", "", f"{idea} {' '.join(self.box.facts())}"
        tales = stories.fitting(idea)
        for number in range(TRIES):
            self.teller._go_on()
            tale = tales[number]
            try:
                last = self.teller.tell_once(idea, 70 * min(14, 2 * count + 3), "", fault, (tale["of"], tale["told"]), hook)
            except RuntimeError:
                self.teller._go_on()
                continue
            if stories.copied(last, [tale], known):
                fault = "\nYour last one was not good: It copies the example."
                continue
            last = stories.rename(last, known, [tale])
            best = best or last
            if not (wrong := self.teller.astray(last, idea)):
                return self.teller.hang(last, idea, 2)
            fault = f"\nYour last one was not good: {wrong}"
        if len(best.split()) < 40:
            raise SeriesError("The model did not come up with a story that is long enough for several parts. Try again, or say more about who it is about and what happens.")
        if missing := stories.elsewhere(idea, best):
            raise SeriesError(f"The model kept telling of something else and not of {' and '.join(missing[:4])}, so there is no series. Try again, or say more about who it is about and what happens.")
        return best

    def cut(self, about, told, count, idea, first=1, people=()):
        """The parts: {"title", "question", "secret", "people", "parts"}. A program cuts the telling by itself if the model fills in nothing that can be used."""
        text = lambda most: {"type": "string", "maxLength": most}
        fault, best, asked = "", None, False
        for _ in range(TRIES):
            made = self.teller.reads(self.teller.role("", not stories.GENTLE.search(idea)), f"You plan a series: one story in several short films, which people see one after the other, a day apart. This is the plan of a series in 3 parts:\n\n{EXAMPLE}\n\nNow this one, with other people and other things.\n{about}\n\n"
                                     f"Plan {count} parts of it{f', from part {first} on' if first > 1 else ''}. Between two parts one can say BUT or THEREFORE, never only AND THEN: each part comes from what somebody did in the one before. Nothing happens twice. Fill in:\n"
                                     '- "a_title": the title of the whole series, 2 to 6 words, which gives nothing away.\n- "b_people": at most 4 people or animals. "a_name": one short name. "b_who": who they are. "c_wants": what they want.\n'
                                     '- "c_question": what everybody wants to know until the last part, as a question.\n- "d_secret": the answer to it, which only comes out in the last part.\n'
                                     f'- "e_parts": exactly {count} of them, in order. "a_title": 2 to 5 words. "b_happens": in 2 to 4 sentences, who does what, and what that leads to. "c_ends": the last thing that is seen or said in it, in one sentence of at most 14 words with a name in it. '
                                     "Except in the last part, it is something new that makes everything worse or strange, in the middle of it: a door opens, somebody lies, something is not what it was. Nobody solves it there. Only the last part answers the question." + fault,
                                     form(a_title=text(60), b_people=rows(form(a_name=text(30), b_who=text(60), c_wants=text(100)), 1, 4), c_question=text(120), d_secret=text(200),
                                          e_parts=rows(form(a_title=text(50), b_happens=text(500), c_ends=text(140)), count, count)), steady=False)
            plan = self.read(made, count, people)
            wrong = self.wrong(plan, count, told, idea)
            if plan["parts"] and len(plan["parts"]) == count and (not best or not wrong):
                best = plan
            if not wrong and not asked:  # Asked once: a second plan is worth the time, and a third one is not.
                asked, row = True, chain.Chain(self.teller, [f"{p['happens']} {p['ends']}" for p in plan["parts"]], idea)
                if row.look(2) and (loose := row.loose()):
                    wrong = f'Between part {loose[0] - 1} and part {loose[0]} one can only say "and then". Part {loose[0]} happens because of what somebody did in part {loose[0] - 1} (THEREFORE), or goes against it (BUT).'
            if not wrong:
                break
            fault = f"\nYour last plan was not good: {wrong}"
        best = best or self.by_hand(told, count, people)
        best["title"] = best["title"] or " and ".join(sorted(stories.names(told) or {"A story"})[:2])
        return best

    @staticmethod
    def read(made, count, people=()):
        made = made if isinstance(made, dict) else {}
        listed_ = lambda key: [r for r in made[key] if isinstance(r, dict)] if isinstance(made.get(key), list) else []
        who = [f"{clip(p.get('a_name'), 40)}, {clip(p.get('b_who'), 80)}. Wants: {clip(p.get('c_wants'), 140)}." for p in listed_("b_people") if clip(p.get("a_name"))]
        old = {p.partition(",")[0] for p in people}
        return {"title": clip(made.get("a_title"), 60), "question": clip(made.get("c_question"), 140), "secret": clip(made.get("d_secret"), 240), "people": [*people, *(w for w in who if w.partition(",")[0] not in old)][:6],
                "parts": [{"title": re.sub(r"^(?:part|episode|chapter) \w+\W*", "", clip(p.get("a_title"), 60), flags=re.I) or f"Part {n}", "happens": clip(p.get("b_happens"), 700), "ends": clip(p.get("c_ends"), 200), "text": "", "film": "", "sent": ""}
                          for n, p in enumerate(listed_("e_parts")[:count], 1)]}

    @staticmethod
    def wrong(plan, count, told, idea):
        """What a program can see is wrong with a plan, or ""."""
        parts, said = plan["parts"], " ".join(f"{p['happens']} {p['ends']}" for p in plan["parts"])
        if len(parts) != count:
            return f"It has {len(parts)} parts. Plan exactly {count}."
        if taken := sorted(TAKEN & stories.capitals(said) - stories.capitals(f"{idea} {told}")):
            return f"{' and '.join(taken)} is from the example. Take the people of this story."
        for n, part in enumerate(parts, 1):
            if len(part["happens"].split()) < 8 or len(part["ends"].split()) < 3:
                return f"Part {n} says too little. Tell who does what in it, and how it ends."
            if n < count and (stories.SWEET.search(part["ends"]) or stories.HAPPY.match(part["ends"]) or stories.LESSON.match(part["ends"])):
                return f'Part {n} ends with "{part["ends"]}" Then nobody wants to see the next one. End it in the middle of the trouble.'
            for m, other in enumerate(parts[:n - 1], 1):
                mine, theirs = (stories.telling(p["happens"]) for p in (part, other))
                if shorts.bare(part["ends"]) == shorts.bare(other["ends"]) or len(mine & theirs) > .8 * min(len(mine), len(theirs)):
                    return f"Part {n} is nearly the same as part {m}. Something new has to happen in it."
        if not stories.telling(said) & stories.telling(told):
            return "It is another story. Plan the one that is told above."
        return ""

    @staticmethod
    def by_hand(told, count, people=()):
        said = shorts.split_script(told)
        if len(said) < 2 * count:
            raise SeriesError(f"The model gave no plan that can be used, and what it told is too short for {count} parts. Try again, or take fewer parts.")
        pieces = [said[len(said) * n // count:len(said) * (n + 1) // count] for n in range(count)]
        return {"title": "", "question": "", "secret": "", "people": [*people] or [f"{n}, who is in the story." for n in sorted(stories.names(told))[:4]],
                "parts": [{"title": f"Part {n}", "happens": " ".join(piece), "ends": piece[-1], "text": "", "film": "", "sent": ""} for n, piece in enumerate(pieces, 1)]}

    def more(self, series, count, wish=""):
        """The story goes on after its end, with the same people."""
        done = len(series["parts"])
        if done + count > MOST_PARTS:
            raise SeriesError(f"{series['title']} has {done} parts already, and {MOST_PARTS} is the most. Begin a new series.")
        self.box.tell(f"1. Planning {count} more parts.")
        so_far = "\n".join(f"Part {n}: {p['happens']} It ended with: {p['ends']}" for n, p in enumerate(series["parts"], 1))
        about = (f"The series: {series['title']}\nThe people in it:\n" + "\n".join(series["people"]) + f"\nThese parts are out already:\n{so_far[-6000:]}\n\nNow it goes on. Something from those parts comes back and is not over after all. {wish}")
        made = self.cut(about, so_far, count, f"{series['idea']} {wish}", done + 1, series["people"])
        series.update(question=made["question"] or series["question"], secret=made["secret"], people=made["people"], parts=[*series["parts"], *made["parts"]])
        self.shelf.save(series)
        return series

    def write(self, series, number):
        """The text of one part, and it is kept at once, so that nothing is lost if he is stopped."""
        part, count = series["parts"][number - 1], len(series["parts"])
        if part["text"]:
            return part["text"]
        self.box.tell(f"1. Writing part {number} of {count}.")
        before, last = series["parts"][:number - 1], number == count
        idea, words = series["idea"], max(50, round((series["seconds"] - 3) * shorts.PACE * .92) - (len(self.recap(series, number).split())))
        plan = " ".join(f"{p['happens']} {p['ends']}" for p in series["parts"][:number])
        known = f"{idea} {' '.join(series['people'])} {plan} {' '.join(p['text'] for p in before)}"
        tales = stories.fitting(f"{idea} {part['happens']}")
        so_far = "\n".join(f"Part {n}: {p['happens']} It ended with: {p['ends']}" for n, p in enumerate(before, 1))[-5000:]
        fault, best, score = "", "", None
        for attempt in range(TRIES):
            tale = tales[attempt]
            raw = self.teller.reads(
                self.teller.role("", not stories.GENTLE.search(idea)), f"You write a story that is filmed as an animated film at once. The story of {tale['of']} was filmed like this:\n\n{tale['filmed']}\n\nTake no names, things or jokes from that one.\n"
                f"You write part {number} of {count} of the series {series['title']}. The people in it:\n" + "\n".join(series["people"]) + (f"\n\nWhat happened before, and everybody has seen it:\n{so_far}\nThe last words of part {number - 1} were: {' '.join(shorts.split_script(before[-1]['text'])[-3:])}" if before else "")
                + f"\n\nOnly this happens in part {number}: {part['happens']}\nThe last sentence is this moment: {part['ends']}\n"
                + (f"This is the last part. It answers the question: {series['question']} The answer: {series['secret']}\n" if last and series["secret"] else "" if last else "Stop there, in the middle of it. Nobody solves it, explains it or says what comes next.\n")
                + f"\nWrite it the same way:\n- About {words} words, not more. Every sentence has at most 14 words, and one can see what happens in it.\n- Only the people above. Two or three places. Say where they are when they go somewhere.\n"
                "- They talk to each other: 6 to 10 spoken sentences of at most 10 words, in quotation marks, and always with who says it.\n" + elements.HINT
                + ("- It goes on right after the last part. Do not tell again what happened.\n" if before else "- The first sentence is in the middle of the trouble.\n") + "Write only the story, without a title." + fault, None, steady=False) or ""
            text = stories.unborrowed(stories.unpreached(stories.clean(raw, "\n".join(p["text"] for p in before)), idea), [tale])
            wrong = "It copies the example." if stories.copied(raw, [tale], known) else self.teller.unfilmable(raw, text, words, known, known) or self.slips(series, number, text, known)
            faults = [] if wrong else [f for f in stories.weak(text, f"{idea} {known}") if number == 1 or "only says who or where" not in f]
            rank = (not wrong, -len(faults), min(len(text.split()), words))
            if len(text.split()) >= 40 and (score is None or rank > score):
                best, score = text, rank
            if not wrong and (not faults or attempt):  # What is only weak is worth one more try, and no more.
                break
            fault = f"\nYour last try was not good: {wrong or ' '.join(faults[:2])}"
        if not best:
            raise SeriesError(f"The model wrote nothing for part {number} that can be used. Everything before it is kept, so ask for the series again to go on from there.")
        part["text"] = best if last or self.gets_there(best, part["ends"]) else f"{best}\n\n{sentence(part['ends'], 40)}"
        self.shelf.save(series)
        return part["text"]

    @staticmethod
    def gets_there(text, ends):
        """Whether it stops at the moment that was planned for its end."""
        wanted = stories.telling(ends) - stories.LITTLE
        wanted = wanted - stories.telling(" ".join(stories.names(f"so {ends}"))) or wanted  # That Hanno is there says nothing: he is in every sentence.
        return len(wanted & stories.telling(" ".join(shorts.split_script(text)[-3:]))) >= max(1, len(wanted) / 2.5)

    def slips(self, series, number, text, known):
        part, before, last = series["parts"][number - 1], series["parts"][:number - 1], number == len(series["parts"])
        if new := stories.names(text) - stories.capitals(known):
            return f"{', '.join(sorted(new))} is not in this series. Use only the people of the series."
        for n, old in enumerate(before, 1):
            if len(stories.runs(text) & stories.runs(old["text"])) > 6:
                return f"It tells part {n} once more. Everybody has seen that. Go on from there."
        open_ = stories.telling(f"{known} {series['question']}") | stories.LITTLE
        hidden = stories.telling(series["secret"]) - open_
        if not last and len(hidden) > 1 and len(hidden & stories.telling(text)) > .6 * len(hidden):
            return f"It gives away what only the last part may tell: {series['secret']}"
        return "" if last or self.gets_there(text, part["ends"]) else f"It does not end where it should. The last sentence is this moment: {part['ends']}"

    @staticmethod
    def recap(series, number):
        """One sentence for everybody who has not seen the part before, or has forgotten it."""
        said = sentence(series["parts"][number - 2]["ends"]) if number > 1 else ""
        if not said:
            return ""
        first = said.split()[0]
        named = first in stories.capitals(" ".join(series["people"])) or first == "I" or first.isupper() and len(first) > 1
        return f"Last time, {said if named else said[0].lower() + said[1:]}"

    def film(self, series, number, temp):
        """(folder, length, notes) of a part. Everybody looks and sounds as in the first one."""
        part, count = series["parts"][number - 1], len(series["parts"])
        text = self.write(series, number)
        play = screenplay.Play(self.box, self.box.asker, self.box.judge, temp)
        play.given = "\n\n".join(t for t in (f"Title: {series['title']}", self.recap(series, number), text) if t)
        play.part = {"number": number, "of": count, "title": series["title"], "name": part["title"], "question": series["question"], "cast": series["cast"], "looks": series.setdefault("looks", {}), "own": series.setdefault("own", {})}
        play.overall = {**elements.flat(self.box.home), **series["own"]}.get(series.get("style"))  # As it was when the series began, whatever he forgot or changed since.
        folder, _, length = play.make(series["idea"], series["seconds"], series["voice"], series["music"], series["channel"])
        part["film"] = str(folder / "video.mp4")
        self.shelf.save(series)
        return folder, length, play.notes
