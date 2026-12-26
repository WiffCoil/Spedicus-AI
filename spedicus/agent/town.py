"""Cartoons in the style "In this town, everybody ...": one strange rule, a whole town that follows it, and one who does not.

The rule comes first and gets sillier with every line. The one who tells it is the only exception, hides it, is found out,
and at the end the rule turns around. It is written and checked line by line, like every cartoon in cartoon.py. The town
itself is a crowd on the stage that does the same thing all at once.
"""
import json
import random
import re

from . import cartoon, shorts

STYLE = r"\bin (this|my|our|that) town\b"
WHERE = ["on the head", "in the hands", "none"]
WAYS = ["stands", "walks", "runs", "jumps", "dances"]

# What I can take instead, so that nobody notices. All of it can be shown.
FAKES = ["sponge", "sock", "banana", "bucket", "bread", "shoe", "toaster", "lemon", "carrot", "broom", "basket", "balloon", "pineapple", "pumpkin", "cheese", "watermelon", "toilet paper"]

STORY = """You write a short cartoon in the style "In this town, everybody ...". A voice tells it as "I", one line at a time, and every line gets its own moving picture.
One strange rule is normal for the whole town. Only "I" am different, and nobody may find out.
- Everything is about that ONE rule and that one thing. Nothing else strange happens.
- Every line follows from the line before, and is sillier.
- Every line is something that a camera can film: somebody does something, or something moves, falls or breaks.
- 4 to 12 short spoken words, very plain, told with a serious face. Never explain a feeling."""
# One worked example: what everybody does, the thing, what I take instead, and every line.
TOLD = ("wears a pigeon on their head", "pigeon", "potato", [
    "In this town, everybody wears a pigeon on their head.",
    "The teacher has a pigeon. Even the firefighter has one.",
    "At night the pigeons get the bed. The people sleep on the floor.",
    "If your pigeon flies away, you have to leave the town.",
    "Everybody does it. Except me.",
    "So I painted a potato grey and put it on my head.",
    "It worked for three years. Then it rained.",
    "That is not a pigeon!",
    "The whole town ran after me.",
    "So I climbed on a roof and held up my potato.",
    "All the pigeons flew to me. They only wanted a potato.",
    "Now everybody wears a potato on their head. Except me."])
EXAMPLE = r"\b(pigeon|potato)"
EXCEPT = "Everybody does it. Except me."
# Where a line happens, if it says so, and otherwise by what it is for. A town that never leaves one street is no town.
SCENES = [("restaurant", r"dinner|lunch|breakfast|soup|restaurant|waiter|\beats?\b|meal|table"), ("bedroom", r"\bnight|\bbeds?\b|asleep|sleep|pillow"),
          ("park", r"wedding|bride|groom|picnic|party"), ("school", r"school|teacher|class"), ("hospital", r"doctor|hospital|patient|nurse"), ("farm", r"farmer|barn"),
          ("kitchen", r"\bcooks?\b|kitchen|oven|bak(es?|ing)\b"), ("office", r"\bboss\b|office|meeting"), ("beach", r"ocean|beach|\bsea\b"), ("shop", r"shop|store|cashier"), ("roof", r"\broof")]
USUAL = {"town": "street", "me": "hallway", "trick": "kitchen", "found": "street", "says": "street", "chase": "park", "hold": "roof", "last": "street"}
LOOSE = r"^(live|living|real|big|huge|giant|small|tiny|little|glowing|shiny|wet|fresh|raw|whole|pet|baby) (?=\w)"  # A live jellyfish is a jellyfish, and there is a picture of that.
GLOWS = r"\b(glow\w*|shin(es?|ing|y)|sparkl\w+|lights? up)\b"
KEEPS = 40  # So many towns are remembered.
# What each line after the first is for: (who is seen, the task, how it has to begin). The second and ninth are left out of a short one.
BEATS = [("town", "Two people of the town with their {thing} at work, as if it were normal. Take two of these: {people}.", r"(the|even)\b"),
         ("town", "How far they take it: at night, at a wedding or at dinner. Sillier than the line before. Begin with \"At\".", r"(at|on|in|when|every|even|the)\b"),
         ("town", "What the town does to somebody without a {thing}. Strict and silly. Begin with \"If you\".", r"(if|without|whoever|no)\b"),
         ("me", EXCEPT, ""),
         ("trick", "I have no {thing}, so I take a {fake} instead and make it look like a {thing}. Begin with \"So I\" and say {fake}.", r"so i\b"),
         ("found", "It worked for a while. Then something happens to my {fake} in front of everybody. Two short sentences.", ""),
         ("says", "The {leader} sees that it is only a {fake}, and shouts it at me, out loud, in at most 6 words.", ""),
         ("chase", "What the whole town does to me now, all together. Begin with \"The whole town\".", r"(the|all|everybody|they)\b"),
         ("hold", "My last, craziest idea with my {fake}, while they are after me. Begin with \"So I\" and say {fake}.", r"so i\b"),
         ("town", "The surprise: they see my {fake} and like it better than the {thing}. What do they do? Begin with \"Then\".", r"(then|and|all|suddenly|the|everybody)\b"),
         ("last", "", "")]


def is_town(text):
    return bool(re.search(STYLE, text, re.I))


def as_you(say):
    """The same line about "you", as the director's rules know it."""
    for old, new in ((r"\bI'm\b|\bI am\b", "you are"), (r"\bI\b|\bme\b", "you"), (r"\bmy\b", "your"), (r"\bMy\b", "Your")):
        say = re.sub(old, new, say)
    return say


class Town(cartoon.Cartoon):
    """One cartoon about a town with a strange rule."""

    rules = cartoon.DIRECT + '\n"I" and "me" in the lines is "you" in the form.'
    thing, fake, where, way, leader, crowd, glows = "", "", "none", "stands", "boss", (), False

    def towns(self):
        """The towns that were made already, so that the next one is new."""
        try:
            made = json.loads((self.box.home / "towns.json").read_text(encoding="utf-8"))
            return [t for t in made if isinstance(t, dict) and isinstance(t.get("thing"), str) and isinstance(t.get("fake"), str)]
        except (OSError, ValueError, TypeError):
            return []

    def remember(self):
        if self.box.private:
            return
        try:
            (self.box.home / "towns.json").write_text(json.dumps([*self.towns(), {"thing": self.thing, "fake": self.fake}][-KEEPS:], indent=1), encoding="utf-8")
        except OSError:
            pass  # The film matters more.

    def scene(self, line, part):
        """Where a line happens."""
        return next((place for place, sign in SCENES if re.search(sign, line, re.I)), USUAL.get(part, "street"))

    def named(self, say):
        """The people that a line talks about."""
        return [n for n in dict.fromkeys([*self.crowd, *self.people]) if n not in ("you", "nobody") and re.search(rf"\b{re.escape(n)}s?\b", say, re.I)]

    def rule(self, idea, role, fakes, leaders):
        """What everybody does. The user's own words count; otherwise the town wears or carries something, so that one sees it at once."""
        own = re.search(r"\b(?:everybody|everyone) (?!has a strange)(\w+s\b.{3,60})", idea, re.I)
        own, fault, before = own[1].strip(" .!") if own else "", "", [t["thing"] for t in self.towns()][-12:]
        for go in range(cartoon.TRIES):
            self._go_on()
            plan = self.ask(role, f"Idea: {idea}\nFill in:\n- \"a_thing\": the one thing or animal that everybody in this town has. One or two plain words"
                                  + (f" from this rule: everybody {own}." if own else ", as the idea wants it. It is silly to have it with you all day." + (f" Not again: {', '.join(before)}." if before else ""))
                                  + "\n- \"b_where\": where they have it: on the head is funniest, or in the hands.\n- \"c_way\": how the town moves.\n- \"d_fake\": what I take instead, because it looks a little "
                                  f"like it.\n- \"e_leader\": who is the strictest about the rule.{fault}",
                            cartoon.form(a_thing=str, b_where=WHERE if own else WHERE[:2], c_way=WAYS, d_fake=fakes, e_leader=leaders), steady=False)
            thing = re.sub(r"^(the|a|an|their|your|my) ", "", " ".join(plan["a_thing"].split()).strip(" .").lower())
            thing = re.sub(LOOSE, "", thing)
            if not 1 <= len(thing.split()) <= 3:
                fault = "\nYour last a_thing was no single thing. One or two words."
            elif own and not {cartoon.one(w) for w in thing.split()} & {cartoon.one(w) for w in shorts.bare(own).split()}:
                fault = f"\nThere is no {thing} in the rule. Take a thing that the rule names."
            elif re.search(EXAMPLE, thing) and not re.search(EXAMPLE, idea, re.I):
                fault = "\nThat is the example. Take something else."
            elif not own and cartoon.one(thing) in before and not re.search(rf"\b{re.escape(cartoon.one(thing))}", idea, re.I):
                fault = f"\nThere was a town with a {thing} already. Take something else."
            elif thing == plan["d_fake"]:
                fault = f"\nThe town has the {thing} already, so I need something else instead."
            else:
                break
        self.thing, self.fake, self.where, self.way, self.leader = cartoon.one(thing), plan["d_fake"], plan["b_where"], plan["c_way"], plan["e_leader"]
        if own:
            self.where = "on the head" if re.search(r"\bheads?\b", own, re.I) else "in the hands" if re.search(r"\b(carr(y|ies)|holds?|walks a)\b", own, re.I) else "none"
        return own or self.having(self.thing)

    def having(self, thing):
        a = "" if thing in ("bread", "broccoli", "cheese", "toilet paper") else "an " if thing[0] in "aeiou" else "a "
        return f"wears {a}{thing} on their head" if self.where == "on the head" else f"carries {a}{thing} everywhere"

    def story(self, idea, seconds):
        self.box.tell("1. Making up the town.")
        from . import folk  # It takes its lists from cartoon.py.
        does, thing, fake, shown = TOLD
        numbered = "\n".join(f"{n}. {say}" for n, say in enumerate(shown, 1))
        role = (f"{cartoon.ROLE}\n\n{STORY}{self.kept_wishes}\n\nAn example. In this town, everybody {does}. The thing: {thing}. What I take instead: {fake}.\n{numbered}\n\n"
                "That example is used up: never take its things, its lines or its jokes. Now a new cartoon.")
        old = self.towns()
        dice, people = random.Random(f"{idea} {len(old)}"), [n for n in folk.ready() if n != "you"]
        leaders = [n for n in ("king", "boss", "teacher", "grandma", "queen", "farmer") if n in people] or people
        does = self.rule(idea, role, dice.sample([f for f in FAKES if not re.search(rf"\b{f}", idea, re.I) and f not in [t["fake"] for t in old[-6:]]], 7), leaders)
        self.trouble, self.wants, self.players = "", "", (self.leader,)
        others = [n for n in people if n != self.leader]
        self.crowd = tuple(dice.sample(others, min(6, len(others))))
        lines = [{"say": f"In this town, everybody {does}.", "who": "narrator", "part": "town"}]
        beats = [beat for n, beat in enumerate(BEATS) if seconds >= 30 or n not in (1, 8)]
        for part, task, begins in beats:
            self.box.tell(f"1. Writing line {len(lines) + 1} of {len(beats) + 1}.")
            if part == "me":
                say = EXCEPT
            elif part == "last":
                say = f"Now everybody {self.having(self.fake)}. Except me."
            else:
                say = self.town_line(role, [line["say"] for line in lines], part, task.format(leader=self.leader, thing=self.thing, fake=self.fake, people=", ".join(self.crowd)), begins)
            if say:
                lines.append({"say": say, "who": self.leader if part == "says" else "narrator", "part": part})
        if len(lines) < 6:
            raise shorts.ShortError("The story did not work out. Try again, or describe the town in more words.")
        self.remember()
        return self.proofread(lines)

    def town_line(self, role, before, part, task, begins):
        """The next line, held to what it is for."""
        told, fault, best = "\n".join(f"{n}. {say}" for n, say in enumerate(before, 1)), "", ""
        taken = "That is taken from the example. Make up your own."
        for go in range(cartoon.TRIES + 1):
            self._go_on()
            made = self.ask(role, f"What everybody has: {self.thing}. What I take instead: {self.fake}.\nThe story so far:\n{told}\n\nNow line {len(before) + 1}. {task}\n"
                                  f"- \"a_because\": in at most 12 words, why this comes from the lines before.\n- \"b_say\": the line itself.{fault}",
                            cartoon.form(a_because=str, b_say=str), steady=False)
            say = re.sub(r"^(\d+\.|[\w ]{2,20}:)\s+", "", " ".join(made["b_say"].split())).strip('"')
            mine = re.search(r"\b(I|I'm|me|my)\b", say)
            wrong = (cartoon.line_fault(say, False, before)
                     or (cartoon.copied(say, TOLD[3]) and part != "chase" and taken)
                     or (re.search(EXAMPLE, say, re.I) and not re.search(EXAMPLE, before[0], re.I) and taken)
                     or (cartoon.copied(say, before) and "That is almost the same as a line before. Something new has to happen.")
                     or (re.search(r"except me", say, re.I) and 'Do not say "except me" here.')
                     or (begins and not re.match(begins, say, re.I) and "It does not begin as it should.")
                     or (part in ("trick", "hold") and self.fake.split()[-1] not in say.lower() and f"Say what I do with the {self.fake}.")
                     or (part == "town" and len(before) < 4 and mine and 'This line is about the town, not about "I".')
                     or (len(before) == 1 and not any(n in say.lower() for n in self.crowd) and f"Take two of these people: {', '.join(self.crowd)}.")
                     or (part == "says" and len(say.split()) > 8 and "Say it in at most 6 words."))
            if not wrong:
                return say
            best = best or (say if re.search(r"\w", say) and len(say.split()) <= 15 and not re.search(EXAMPLE + "|except me", say, re.I) and not cartoon.copied(say, before) else "")
            fault = f"\nYour last try was \"{say}\". {wrong}"
        return best

    def cast(self, lines):
        """What everybody has and what I take instead are there in any case."""
        found = super().cast(lines)
        self.glows = any(re.search(GLOWS, line["say"], re.I) and self.thing in line["say"].lower() for line in lines)
        other = {n: v for n, v in found.items() if not any(set(mine.split()) & set(n.split()) for mine in (self.thing, self.fake))}
        return {**{name: {"alive": False, "looks": name} for name in (self.thing, self.fake)}, **dict(list(other.items())[:3])}

    def actors(self, cast):
        there = super().actors(cast)
        self.players = tuple(dict.fromkeys((self.leader, *self.players)))
        return there

    def shot(self, made, line, cast, before):
        """What the director chose, with the town and the one who tells it where they belong."""
        part, shot = line.get("part", "me"), super().shot(made, {**line, "say": as_you(line["say"])}, cast, before)
        theirs, fake = (name if name in cast else "" for name in (self.thing, self.fake))
        theirs = fake if part == "last" else theirs
        shot["place"], shot["night"] = self.scene(line["say"], part), bool(re.search(cartoon.NIGHT, line["say"], re.I))
        if way := {"town": self.way, "last": self.way, "chase": "runs", "says": "points", "found": "stares"}.get(part):
            turn = len(line["say"]) % 3
            feels = {"chase": "angry", "says": "angry", "found": "surprised"}.get(part, "proud")
            here = [n for n in dict.fromkeys([*self.named(line["say"]), *self.crowd[turn:], *self.crowd[:turn]]) if n != (self.leader if part == "says" else "")]
            shot["crowd"] = {"who": here[:4], "glows": bool(theirs) and part != "last" and self.glows, "way": way, "where": self.where if theirs else "none", "thing": theirs, "feels": feels,
                             "lead": theirs if part == "says" and self.where == "on the head" else ""}
            shot.update(camera="zoom out" if before and before["camera"] == "push in" else "push in", size="big", near=False)
            if self.where != "none" and theirs or part in ("chase", "says"):  # Everybody has one already, so no other stands about.
                shot.update(thing="", thing_does="sits", also="")
        if part == "town":
            shot.update({"who": "nobody", "with": "", "does": "stands"})
            if shot["thing"] and shot["thing_does"] not in ("jumps", "multiplies", "grows", "flies in", "spins"):
                shot["thing_does"] = "jumps"
        elif part == "says":
            shot.update({"who": self.leader, "with": "you", "does": "points", "feels": "angry", "with_feels": "scared", "speaker": self.leader})
        elif part in ("found", "chase", "last"):
            shot.update({"who": "you", "with": "", "does": "runs" if part == "chase" else "stands", "feels": "embarrassed" if part == "last" else "scared"})
        elif part == "me":  # He tells it himself.
            shot.update({"who": "you", "with": "", "does": "stands", "feels": "embarrassed", "speaker": "you", "thing": "", "also": ""})
        elif part == "hold" and fake:
            shot.update({"who": "you", "with": "", "does": "throws" if re.search(r"\b(throw|threw|toss)", line["say"], re.I) else "holds", "feels": "scared", "thing": fake, "thing_does": "sits", "size": "big", "also": ""})
        else:
            shot.update({"who": "you", "with": ""})
        if part in ("trick", "found") and fake:  # He wears what he took instead.
            if self.where == "on the head":
                shot["crowd"] = {**(shot.get("crowd") or {"who": [], "way": "stands", "where": "none", "thing": "", "feels": "calm"}), "lead": fake}
                shot.update(thing="", thing_does="sits", also="", does="stands", feels="proud" if part == "trick" else "scared")
            else:
                shot.update(thing=fake, thing_does="sits", does="holds", size="big", also="")
        if shot["camera"] in cartoon.CLOSE:
            shot["camera"] = "push in"
        return shot

    def wrap(self, idea, lines):
        return {**super().wrap(idea, lines), "title": lines[0]["say"].rstrip(".")[:90]}
