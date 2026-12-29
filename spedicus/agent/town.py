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
FAKES = ["sponge", "sock", "banana", "bucket", "bread", "shoe", "toaster", "lemon", "carrot", "broom", "basket", "balloon", "pineapple", "pumpkin", "cheese", "watermelon", "potato", "toilet paper"]

STORY = """You write a short cartoon in the style "In this town, everybody ...". A voice tells it as "I", one line at a time, and every line gets its own moving picture.
One strange rule is normal for the whole town. Only "I" am different, and nobody may find out.
- Everything is about that ONE rule and that one thing. Nothing else strange happens.
- Every line follows from the line before, and is sillier.
- The rule grows: first people do it at work, then in the most private moments, then it is the law.
- I am caught by what I took myself: it does what the real thing never does. It melts, rolls, smells, or somebody eats it.
- At the end something from a line before comes back and turns everything around.
- Every line is something that a camera can film: somebody does something, or something moves, falls or breaks.
- 4 to 12 short spoken words, very plain, told with a serious face. Never explain a feeling."""
# Worked examples: how it turns around at the end, the thing, what I take instead, where it is worn, who is the strictest, and every line. The model sees one of them, one that shares nothing with
# the idea. With a single one for everybody, every town had a bird, every fake got wet in the rain, and every end was the same.
TOLD = [
    {"turn": "better", "thing": "pigeon", "fake": "potato", "where": "on the head", "leader": "king", "lines": [
        "In this town, everybody wears a pigeon on their head.",
        "The teacher has a pigeon. Even the firefighter has one.",
        "At night the pigeons get the bed. The people sleep on the floor.",
        "If your pigeon flies away, you have to leave the town.",
        "Everybody does it. Except me.",
        "So I painted a potato grey and put it on my head.",
        "It worked for three years. Then it rained, and the paint came off.",
        "Your pigeon is a vegetable!",
        "The whole town ran after me.",
        "So I climbed on a roof and held up my potato.",
        "Then all the pigeons flew to me. They only wanted a potato.",
        "Now everybody wears a potato on their head. Except me."]},
    {"turn": "better", "thing": "cactus", "fake": "pineapple", "where": "in the hands", "leader": "cook", "lines": [
        "In this town, everybody carries a cactus everywhere.",
        "The doctor holds a cactus. The cook stirs the soup with one.",
        "At night they all hug their cactus. Every bed says ouch.",
        "If you put your cactus down, you have to sit on it.",
        "Everybody does it. Except me.",
        "So I painted a pineapple green and carried that.",
        "It worked for a month. Then juice ran down my arm.",
        "Your cactus smells like dessert!",
        "The whole town ran after me with forks.",
        "So I cut up my pineapple and threw everybody a slice.",
        "Then they all took a bite. For once, nobody said ouch.",
        "Now everybody carries a pineapple everywhere. Except me."]},
    {"turn": "everyone", "thing": "lobster", "fake": "carrot", "where": "on the head", "leader": "king", "lines": [
        "In this town, everybody wears a lobster on their head.",
        "The mom has a lobster. The police officer has a bigger one.",
        "At a wedding, the lobsters kiss first.",
        "If your lobster falls off, you have to live in the sea.",
        "Everybody does it. Except me.",
        "So I gave a carrot little legs and put it on my head.",
        "It worked for a year. Then a rabbit bit into it.",
        "Lobsters do not crunch!",
        "The whole town chased me into the sea.",
        "So I threw my carrot at the king.",
        "Then his lobster fell off. The king had a carrot, too.",
        "In this town, everybody wears a carrot on their head. Nobody talks about it."]},
    {"turn": "everyone", "thing": "fish", "fake": "shoe", "where": "in the hands", "leader": "boss", "lines": [
        "In this town, everybody carries a fish everywhere.",
        "The boss talks into a fish. The teacher writes with one.",
        "At dinner the fish gets a chair. The people stand.",
        "If you lose your fish, you have to swim to work.",
        "Everybody does it. Except me.",
        "So I took an old shoe. It smells the same.",
        "It worked for two weeks. Then my fish lost its laces.",
        "Since when do fish have laces?",
        "The whole town chased me, and every fish slapped me.",
        "So I climbed on a table and waved my shoe.",
        "Then I looked down. Everybody had only one shoe on.",
        "In this town, everybody carries a shoe everywhere. Nobody talks about it."]},
    {"turn": "alone", "thing": "chicken", "fake": "sponge", "where": "on the head", "leader": "grandma", "lines": [
        "In this town, everybody wears a chicken on their head.",
        "The queen has a chicken. The knight has one on his helmet.",
        "At school the chickens sit in front. They get the best grades.",
        "If your chicken lays no egg, you have to lay one.",
        "Everybody does it. Except me.",
        "So I glued feathers on a sponge and wore that.",
        "It worked all winter. Then I sneezed, and bubbles came out.",
        "Chickens do not make bubbles!",
        "The whole town ran after me, and the chickens were faster.",
        "So I threw the sponge away and got a real chicken.",
        "Then everybody put their chicken down. They were tired of eggs.",
        "Now nobody wears a chicken on their head. Except me."]},
    {"turn": "alone", "thing": "snail", "fake": "bread", "where": "in the hands", "leader": "farmer", "lines": [
        "In this town, everybody carries a snail everywhere.",
        "The doctor asks the snail first. The boss asks it twice.",
        "In the office, nobody may go home before the snail.",
        "If you walk faster than your snail, you have to start again.",
        "Everybody does it. Except me.",
        "So I rolled up some bread and gave it eyes.",
        "It worked for a week. Then all the ducks followed me.",
        "Your snail has butter on it!",
        "The whole town came after me. It took them all day.",
        "So I fed the ducks and found a real snail.",
        "Then everybody put their snail down and ran for the bus.",
        "Now nobody carries a snail anymore. Except me."]},
    {"turn": "crowned", "thing": "snake", "fake": "sock", "where": "on the head", "leader": "queen", "lines": [
        "In this town, everybody wears a snake on their head.",
        "The grandma knits hats for her snake. The wizard's has a beard.",
        "At the hospital, the doctor asks the snake where it hurts.",
        "If your snake leaves you, you have to do the hissing.",
        "Everybody does it. Except me.",
        "So I drew eyes on a sock and put it on my head.",
        "It worked for years. Then the queen came too close.",
        "Your snake smells like feet!",
        "The whole town chased me through the park.",
        "So I put my hand in the sock and let it talk.",
        "Then the queen gave my sock her crown. No snake ever talked before.",
        "Now my sock is the queen. And it has a new rule."]},
    {"turn": "crowned", "thing": "turtle", "fake": "watermelon", "where": "in the hands", "leader": "boss", "lines": [
        "In this town, everybody carries a turtle everywhere.",
        "The police officer stops cars with a turtle. The pirate has two.",
        "At the beach, the turtle gets the towel. You get the sand.",
        "If you drop your turtle, it gets your house.",
        "Everybody does it. Except me.",
        "So I took a watermelon and painted a face on it.",
        "It worked all summer. Then it rolled down the hill.",
        "Turtles are not that fast!",
        "The whole town ran down the hill after us.",
        "So I jumped on my watermelon and rolled even faster.",
        "Then the boss clapped. My watermelon was the fastest turtle ever.",
        "Now my watermelon is the boss. And it has a new rule."]}]
FRAME = set("this town everybody everyone wears wear carries carry head hands everywhere except strange rule cartoon video about where make people".split())  # What every idea of this kind says shares nothing.
# How far they take it. One for each town, or it is always at night.
WHEN = ["At night", "At a wedding", "At dinner", "At the beach", "At the hospital", "At school", "In the office", "In the barn", "At the restaurant"]
EXCEPT = "Everybody does it. Except me."
# Where a line happens, if it says so, and otherwise by what it is for. A town that never leaves one street is no town.
SCENES = [("restaurant", r"dinner|lunch|breakfast|soup|restaurant|waiter|\beats?\b|meal|\btables?\b"), ("bedroom", r"\bnight|\bbeds?\b|asleep|sleep|pillow"),
          ("park", r"wedding|bride|groom|picnic|party"), ("school", r"school|teacher|class"), ("hospital", r"doctor|hospital|patient|nurse"), ("farm", r"farmer|barn"),
          ("kitchen", r"\bcooks?\b|kitchen|oven|bak(es?|ing)\b"), ("office", r"\bboss\b|\boffice\b|meeting"), ("beach", r"ocean|beach|\bsea\b"), ("shop", r"shop|store|cashier"), ("roof", r"\broof")]
USUAL = {"town": "street", "me": "hallway", "trick": "kitchen", "found": "street", "says": "street", "chase": "park", "hold": "roof", "last": "street"}
LOOSE = r"^(live|living|real|big|huge|giant|small|tiny|little|glowing|shiny|wet|fresh|raw|whole|pet|baby) (?=\w)"  # A live jellyfish is a jellyfish, and there is a picture of that.
GLOWS = r"\b(glow\w*|shin(es?|ing|y)|sparkl\w+|lights? up)\b"
KEEPS = 40  # So many towns are remembered.
# What each line after the first is for: (who is seen, the task, how it has to begin). The second and ninth are left out of a short one.
BEATS = [("town", "Two people of the town with their {thing} at work, as if it were normal. Take two of these: {people}.", r"(the|even)\b"),
         ("town", "How far they take it: the {thing} is more important than the people. Sillier than the line before. Begin with \"{when}\".", r"(at|on|in|when|every|even|the)\b"),
         ("town", "The law: what you have to do if you lose your {thing} or have none. Strict and silly, and sillier than the line before. Begin with \"If you\".", r"(if|without|whoever|no)\b"),
         ("me", EXCEPT, ""),
         ("trick", "I have no {thing}, so I take a {fake} instead and make it look like a {thing}. Begin with \"So I\" and say {fake}.", r"so i\b"),
         ("found", "It worked for a while. Then my {fake} does something in front of everybody that a {thing} never does. Two short sentences.", ""),
         ("says", "The {leader} saw that, and shouts at me what is wrong with my {thing}, out loud, in at most 6 words.", ""),
         ("chase", "What the whole town does to me now, all together. Begin with \"The whole town\".", r"(the|all|everybody|they)\b"),
         ("hold", "My last, craziest idea with my {fake}, while they are after me. Begin with \"So I\" and say {fake}.", r"so i\b"),
         ("turn", "", r"(then|and|all|suddenly|the|everybody)\b"),
         ("last", "", "")]
# How it can turn around: the task for the surprise, what has to be heard in it, and how it is told if the model does not find one. The last line and what is seen follow from it.
TURNS = {"better": ("The surprise: they find out that my {fake} can do something that a {thing} cannot, and they like it better.", "", "Then the {leader} threw the {thing} away and took my {fake}."),
         "everyone": ("The surprise: the {leader} has only a {fake}, too, and so has everybody. Say {fake}, and how one sees it.", "{fake}", "Then the {leader}'s {thing} fell down. It was a {fake}, too."),
         "alone": ("The surprise: just now, when I have a {thing} at last, the whole town stops having one, for a silly reason. Everybody puts theirs down.", r"\b(off|down|away|back|stop\w*|no more|threw|sold|over|gone|left|without|lost|forgot|tired|enough)\b", "Then everybody put their {thing} down and went home."),
         "crowned": ("The surprise: they think that my {fake} is the greatest {thing} of all, and the {leader} gives it the crown. Say {fake}.", "{fake}", "Then the {leader} gave my {fake} a crown.")}
REAL = "I give up what I took instead, and get a real {thing} at last. Begin with \"So I\" and say {thing}."  # What I do last if I am to be alone with it.
BACK = " If you can, something from line 2, 3 or 4 comes back. Begin with \"Then\"."


def telling(text):
    """The words of a text that say what it is about."""
    return {cartoon.one(w) for w in shorts.bare(text).split() if len(w) > 2 and w not in cartoon.COMMON} - FRAME


def example(idea, seen=(), dice=random):
    """The worked example for this idea: one that shares nothing with it, and of them one that turns around as no town did lately."""
    shares = [len(telling(idea) & telling(" ".join(e["lines"]))) for e in TOLD]
    free = [e for e, many in zip(TOLD, shares) if many == min(shares)]
    last = {turn: max((n for n, t in enumerate(seen, 1) if t == turn), default=0) for turn in TURNS}
    long_ago = min(last[e["turn"]] for e in free)
    return dice.choice([e for e in free if last[e["turn"]] == long_ago])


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
    turn, does, told = "", "", None  # How it turns around, what everybody does, and the example that the model sees.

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
            (self.box.home / "towns.json").write_text(json.dumps([*self.towns(), {"thing": self.thing, "fake": self.fake, **({"turn": self.turn} if self.turn else {})}][-KEEPS:], indent=1), encoding="utf-8")
        except OSError:
            pass  # The film matters more.

    def scene(self, line, part):
        """Where a line happens."""
        at_once = part in ("says", "turn", "last")  # Everybody is there, whoever the line names: the boss with a crown does not wear it in his office.
        return next((place for place, sign in SCENES if not at_once and re.search(sign, line, re.I)), USUAL.get(part, "street"))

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
            elif self.used(thing) and not self.used(idea):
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

    def used(self, text):
        """Whether a text takes the thing of the example, or what is taken instead of it."""
        return bool(self.told and re.search(rf"\b({self.told['thing']}|{self.told['fake']})", text, re.I))

    def close(self):
        """The last line, which turns the first one around."""
        if self.turn == "everyone":
            return f"In this town, everybody {self.having(self.fake)}. Nobody talks about it."
        if self.turn == "alone":
            return f"Now nobody {re.sub(r' everywhere$', ' anymore', self.does or self.having(self.thing))}. Except me."
        if self.turn == "crowned":
            return f"Now my {self.fake} is the {self.leader}. And it has a new rule."
        return f"Now everybody {self.having(self.fake)}. Except me."

    def having(self, thing):
        a = "" if thing in ("bread", "broccoli", "cheese", "toilet paper") else "an " if thing[0] in "aeiou" else "a "
        return f"wears {a}{thing} on their head" if self.where == "on the head" else f"carries {a}{thing} everywhere"

    def story(self, idea, seconds):
        self.box.tell("1. Making up the town.")
        from . import folk  # It takes its lists from cartoon.py.
        old = self.towns()
        dice = random.Random(f"{idea} {len(old)}")
        self.told = example(idea, [t.get("turn") for t in old], dice)
        self.turn, shown = self.told["turn"], self.told["lines"]
        numbered = "\n".join(f"{n}. {say}" for n, say in enumerate(shown, 1))
        role = (f"{cartoon.ROLE}\n\n{STORY}{self.kept_wishes}\n\nAn example. The thing: {self.told['thing']}. What I take instead: {self.told['fake']}.\n{numbered}\n\n"
                "That example is used up: never take its things, its lines or its jokes. Now a new cartoon.")
        people = [n for n in folk.ready() if n != "you"]
        leaders = [n for n in ("king", "boss", "teacher", "grandma", "queen", "farmer") if n in people] or people
        self.does = does = self.rule(idea, role, dice.sample([f for f in FAKES if f != self.told["fake"] and not re.search(rf"\b{f}", idea, re.I) and f not in [t["fake"] for t in old[-6:]]], 7), leaders)
        self.trouble, self.wants, self.players = "", "", (self.leader,)
        others = [n for n in people if n != self.leader]
        self.crowd = tuple(dice.sample(others, min(6, len(others))))
        lines = [{"say": f"In this town, everybody {does}.", "who": "narrator", "part": "town"}]
        when = dice.choice([w for w in WHEN if not telling(w) & telling(f"{idea} {shown[2]}")] or WHEN)
        beats = [beat for n, beat in enumerate(BEATS) if seconds >= 30 or n not in (1, 7 if self.turn == "alone" else 8)]  # Who is alone with it at the end must have got it.
        for part, task, begins in beats:
            self.box.tell(f"1. Writing line {len(lines) + 1} of {len(beats) + 1}.")
            if part == "me":
                say = EXCEPT
            elif part == "last":
                say = self.close()
            else:
                task = REAL if part == "hold" and self.turn == "alone" else TURNS[self.turn][0] + BACK if part == "turn" else task
                say = self.town_line(role, [line["say"] for line in lines], part, self.filled(task, people=", ".join(self.crowd), when=when), begins)
            if say:
                lines.append({"say": say, "who": self.leader if part == "says" else "narrator", "part": part})
        if len(lines) < 6:
            raise shorts.ShortError("The story did not work out. Try again, or describe the town in more words.")
        self.remember()
        return self.proofread(lines)

    def filled(self, text, **more):
        return text.format(leader=self.leader, thing=self.thing, fake=self.fake, **more)

    def wrong(self, say, before, part, begins):
        """What is wrong with a line for its place in the story, or ""."""
        taken, mine = "That is taken from the example. Make up your own.", re.search(r"\b(I|I'm|me|my)\b", say)
        held = self.thing if part == "hold" and self.turn == "alone" else self.fake if part in ("trick", "hold") else ""
        needs = TURNS[self.turn or "better"][1] if part == "turn" else ""
        return (cartoon.line_fault(say, False, before)
                or (self.told and cartoon.copied(say, self.told["lines"]) and part != "chase" and taken)
                or (self.used(say) and not self.used(before[0]) and taken)
                or (cartoon.copied(say, before) and "That is almost the same as a line before. Something new has to happen.")
                or (re.search(r"except me", say, re.I) and 'Do not say "except me" here.')
                or (begins and not re.match(begins, say, re.I) and "It does not begin as it should.")
                or (held and held.split()[-1] not in say.lower() and f"Say what I do with the {held}.")
                or (part == "town" and mine and 'This line is about the town, not about "I".')
                or (len(before) == 1 and not any(n in say.lower() for n in self.crowd) and f"Take two of these people: {', '.join(self.crowd)}.")
                or (part == "town" and not re.search(rf"{re.escape(self.thing.split()[-1])}|\b(it|its|one|ones|they|them|theirs?)\b", say, re.I) and f"Say what they do with the {self.thing}.")
                or (needs and not re.search(needs.format(fake=re.escape(self.fake.split()[-1])), say, re.I)
                    and (f"Say that everybody puts the {self.thing} away." if self.turn == "alone" else f"Say {self.fake}, or nobody sees the surprise."))
                or (part == "says" and len(say.split()) > 8 and "Say it in at most 6 words.") or "")

    def town_line(self, role, before, part, task, begins):
        """The next line, held to what it is for."""
        told, fault, best = "\n".join(f"{n}. {say}" for n, say in enumerate(before, 1)), "", ""
        for go in range(cartoon.TRIES + 1):
            self._go_on()
            made = self.ask(role, f"What everybody has: {self.thing}. What I take instead: {self.fake}.\nThe story so far:\n{told}\n\nNow line {len(before) + 1}. {task}\n"
                                  f"- \"a_because\": in at most 12 words, why this comes from the lines before.\n- \"b_say\": the line itself.{fault}",
                            cartoon.form(a_because=str, b_say=str), steady=False)
            say = re.sub(r"^(\d+\.|[\w ]{2,20}:)\s+", "", " ".join(made["b_say"].split())).strip('"')
            if not (wrong := self.wrong(say, before, part, begins)):
                return say
            best = best or (say if re.search(r"\w", say) and len(say.split()) <= 15 and not self.used(say) and not re.search("except me", say, re.I) and not cartoon.copied(say, before) else "")
            fault = f"\nYour last try was \"{say}\". {wrong}"
        return self.filled(TURNS[self.turn or "better"][2]) if part == "turn" else best  # Without its surprise the last line makes no sense, so it is told in any case.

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
        real, turn = theirs, self.turn or "better"
        theirs = {"better": fake if part == "last" else theirs, "everyone": fake, "alone": "", "crowned": theirs}[turn] if part in ("turn", "last") else theirs
        shot["place"], shot["night"] = self.scene(line["say"], part), bool(re.search(cartoon.NIGHT, line["say"], re.I))
        if way := {"town": self.way, "last": self.way, "chase": "runs", "says": "points", "found": "stares", "turn": {"alone": self.way, "crowned": "jumps"}.get(turn, "stares")}.get(part):
            first = len(line["say"]) % 3
            feels = {"chase": "angry", "says": "angry", "found": "surprised", "turn": {"better": "surprised", "everyone": "embarrassed"}.get(turn, "happy")}.get(part, "proud")
            here = [n for n in dict.fromkeys([*self.named(line["say"]), *self.crowd[first:], *self.crowd[:first]]) if n != (self.leader if part == "says" else "")]
            shot["crowd"] = {"who": here[:4], "glows": bool(theirs) and part != "last" and self.glows, "way": way, "where": self.where if theirs else "none", "thing": theirs, "feels": feels,
                             "lead": theirs if part == "says" and self.where == "on the head" else ""}
            shot.update(camera="zoom out" if before and before["camera"] == "push in" else "push in", size="big", near=False)
            if self.where != "none" and theirs or part in ("chase", "says", "turn") or part == "last" and turn != "better":  # Everybody has one already, so no other stands about.
                shot.update(thing="", thing_does="sits", also="")
        if part == "town":
            shot.update({"who": "nobody", "with": "", "does": "stands"})
            if shot["thing"] and shot["thing_does"] not in ("jumps", "multiplies", "grows", "flies in", "spins"):
                shot["thing_does"] = "jumps"
        elif part == "says":
            shot.update({"who": self.leader, "with": "you", "does": "points", "feels": "angry", "with_feels": "scared", "speaker": self.leader})
        elif part in ("turn", "last") and (turn == "crowned" or turn == "everyone" and part == "turn"):  # The new king alone in the middle, or everybody with what I thought only I had.
            shot.update({"who": "nobody", "with": "", "does": "stands", "thing": fake if turn == "crowned" or self.where == "none" else "", "thing_does": "jumps", "thing_feels": "proud", "size": "big", "also": ""})
        elif part in ("turn", "found", "chase", "last"):
            shot.update({"who": "you", "with": "", "does": "runs" if part == "chase" else "stands", "feels": "proud" if part == "last" and turn == "everyone" else "embarrassed" if part == "last" else "surprised" if part == "turn" else "scared"})
        elif part == "me":  # He tells it himself.
            shot.update({"who": "you", "with": "", "does": "stands", "feels": "embarrassed", "speaker": "you", "thing": "", "also": ""})
        elif part == "hold" and turn == "alone" and real:
            shot.update({"who": "you", "with": "", "feels": "proud"})
        elif part == "hold" and fake:
            shot.update({"who": "you", "with": "", "does": "throws" if re.search(r"\b(throw|threw|toss)", line["say"], re.I) else "holds", "feels": "scared", "thing": fake, "thing_does": "sits", "size": "big", "also": ""})
        else:
            shot.update({"who": "you", "with": ""})
        mine = fake if part in ("trick", "found") or part == "turn" and turn == "better" or part == "last" and turn == "everyone" else real if turn == "alone" and part in ("hold", "turn", "last") else ""
        if mine:  # He wears what he took instead, or the real one at last.
            if self.where == "on the head":
                shot["crowd"] = {**(shot.get("crowd") or {"who": [], "way": "stands", "where": "none", "thing": "", "feels": "calm"}), "lead": mine}
                shot.update(thing="", thing_does="sits", also="", does="stands", feels="scared" if part == "found" else "proud" if part == "trick" else shot["feels"])
            else:
                shot.update(thing=mine, thing_does="sits", does="holds", size="big", also="")
        if shot["camera"] in cartoon.CLOSE:
            shot["camera"] = "push in"
        if mine and not (shot.get("crowd") or {"who": 1})["who"]:  # What he wears has to be in the picture, and he is alone in it, so close.
            shot["camera"] = "still"
        return shot

    def wrap(self, idea, lines):
        return {**super().wrap(idea, lines), "title": lines[0]["say"].rstrip(".")[:90]}
