"""BUT and THEREFORE: whether one thing in a story leads to the next.

If one can only say "and then" between two things that happen, they stand beside each other, and the story could as well go without one of them. Between
two that belong together one can say "therefore", because the first one makes the second one happen, or "but", because something goes against it. Trey Parker
and Matt Stone, who make South Park, look through their stories in that way.

Told to do so, a small model says yes and strings things together as before. Asked whether it did, it says yes again. So he has to name for every step the
step that it comes from, and why, and a program looks whether that is true. Only what hangs in the air is thought up anew, one step at a time, and only if
the new step has to do with the one before and takes nothing away that is needed later. A good story stays as it is.
"""
import re

from . import shorts, stories

LINKS = ("THEREFORE", "BUT", "AND THEN")
CAUSE = re.compile(r"^\W*(?:so|therefore|because|since|now that)\b(?! (?:far|long|much|many)\b)|\b(?:because|that is why|that was why|which (?:is|was) why|which (?:made|meant)|so that|, so)\b", re.I)
STRUNG = re.compile(r"^\W*(?:and )?(?:then|next|after(?:wards| that)|later|a (?:little|bit|while) later|meanwhile|at the same time|also|another (?:time|day))\b(?! (?:he|she|they|it|I|\w+) (?:saw|noticed|understood|remembered|found out)\b)", re.I)
# The story of the baker in stories.py, taken apart. What is loose in it is loose on purpose: he shall see that such an answer is allowed.
SHOWN = """1. Mara had promised to bake the bread for her sister's wedding at noon.
2. Every night she fed her grandmother's old jar of dough.
3. In the morning the snow was up to the windows, and the yeast had not been delivered.
4. She ran to the shop, but it was closed because of the snow.
5. While she was gone, her oven went out.
6. A cat walked past the window.
7. She burned her two kitchen chairs to get the oven hot again."""
ANSWER = """2: from 0, "nothing before it", AND THEN
3: from 1, "she has promised bread and cannot bake it without yeast", BUT
4: from 3, "the yeast is missing", THEREFORE
5: from 4, "she ran to the shop and nobody fed the oven", BUT
6: from 0, "nothing before it", AND THEN
7: from 5, "the oven went out", THEREFORE"""
LONGEST = 14  # Steps. More of them do not fit into one question for a small model.


def content(text, *known):
    """The words that say what it is about. That Otto is in both sentences does not tie them together: he is in all of them."""
    people = stories.telling(" ".join(stories.names(f"so {text}").union(*(stories.names(f"so {k}") for k in known))))
    return stories.telling(text) - stories.LITTLE - people


def numbered(steps):
    return "\n".join(f"{n}. {s}" for n, s in enumerate(steps, 1))


class Chain:
    def __init__(self, teller, steps, idea=""):
        self.teller, self.steps, self.idea = teller, list(steps), idea
        self.links = [(0, "", "")] * len(self.steps)  # For each step: the one it comes from, how, and why.
        self.changed = []

    def about(self, text):
        return content(text, *self.steps)

    def look(self, least=4):
        """Asks what each step comes from. False if there is no usable answer."""
        count = len(self.steps)
        if not least <= count <= LONGEST:
            return False
        made = self.teller.reads(
            "You look through a story like a strict editor. You do each task by filling in a form.",
            f"In a story, each thing happens because of one before it (THEREFORE), or goes against it (BUT). If neither is true, one can only say AND THEN, and that is a mistake. A story in steps:\n{SHOWN}\n\nAn editor wrote:\n{ANSWER}\n\n"
            f"Now this one:\n{numbered(self.steps)}\n\nFill in one row for each step from 2 to {count}, in order:\n- \"a_from\": the number of the earlier step without which it would not have happened, or 0.\n"
            '- "b_why": what in that step makes it happen or is upset by it, in at most 12 words that are taken from that step.\n- "c_link": THEREFORE, BUT or AND THEN. Be strict.',
            stories.form(rows=stories.rows(stories.form(a_from={"type": "integer", "minimum": 0, "maximum": count - 1}, b_why={"type": "string", "maxLength": 120}, c_link=[*LINKS]), count - 1, count - 1)))
        found = made.get("rows") if isinstance(made, dict) else None
        if not isinstance(found, list) or len(found) != count - 1 or not all(isinstance(r, dict) for r in found):
            return False
        for n, row in enumerate(found, 2):
            start, why, link = row.get("a_from"), " ".join(str(row.get("b_why") or "").split()), row.get("c_link")
            self.links[n - 1] = (start if type(start) is int and 0 < start < n else 0, link if link in LINKS else "AND THEN", why)
        return True

    def tied(self, n):
        """Whether step n really comes from the one that he named: they have something in common besides the people, or the reason names something of it."""
        start, link, why = self.links[n - 1]
        if not start or link == "AND THEN":
            return False
        step, cause = self.steps[n - 1], self.about(self.steps[start - 1])
        return bool(cause & (self.about(step) | self.about(why)) or CAUSE.search(step) or link == "BUT" and stories.TURN.search(step))

    def needed(self, n):
        """What is in step n for the first time and turns up again later. Without it, the end would come out of nowhere."""
        return self.about(self.steps[n - 1]) - self.about(" ".join(self.steps[:n - 1])) & self.about(" ".join(self.steps[n:]))

    def loose(self):
        """The steps that hang in the air. At the beginning something may only be there, if it is used later on."""
        early = max(2, len(self.steps) // 3)
        return [n for n in range(2, len(self.steps) + 1) if not self.tied(n) and not (n <= early and (self.needed(n) or any(self.links[m - 1][0] == n and self.tied(m) for m in range(n + 1, len(self.steps) + 1))))]

    def turns(self, n):
        return self.links[n - 1][1] == "BUT" or bool(stories.TURN.search(self.steps[n - 1]))

    def flat(self):
        """The step in the middle of the longest stretch in which nothing goes against anybody, or 0. Only THEREFORE is a plan that works, and no story."""
        best, row = [], []
        for n in range(2, len(self.steps)):  # The last one is the end, and that has rules of its own.
            row = [] if self.turns(n) else [*row, n]
            best = max(best, row, key=len)
        return best[len(best) // 2] if len(best) >= 5 else 0

    def think(self, n, links):
        """Step n anew, so that it hangs on the one before and the next one can still follow. True if there is a better one."""
        old, before, fault = self.steps[n - 1], self.steps[n - 2], ""
        after, needed = self.steps[n] if n < len(self.steps) else "", self.needed(n)
        ways = {"THEREFORE": "THEREFORE: it happens because of what somebody did in the step before", "BUT": "BUT: it goes against what somebody wants or has just done"}
        for _ in range(2):
            self.teller._go_on()
            made = self.teller.reads(
                self.teller.role("", self.teller.hooked), f"A story in steps:\n{numbered(self.steps)}\n\n" + (f'Between step {n - 1} and step {n} one can only say "and then".' if len(links) > 1 else f"Around step {n} everything goes as planned, and that is dull.")
                + f" Write step {n} again in one sentence of at most 25 words, so that one can say this in front of it:\n" + "\n".join(f"- {ways[link]}." for link in links)
                + "\nIt is something that somebody does or that one can see. The same people, nobody new, no luck." + (f" These things in it are needed later: {', '.join(sorted(self.plain(old, needed)))}." if needed else "")
                + (f' After it comes: "{after}" That has to follow from it.' if after else " It is the end of the story.")
                + f'\nFill in:\n- "a_because": what in step {n - 1} it comes from.\n- "b_link": {" or ".join(links)}.\n- "c_step": the new sentence.' + fault,
                stories.form(a_because={"type": "string", "maxLength": 120}, b_link=[*links], c_step={"type": "string", "maxLength": 240}), steady=False)
            new = stories.whole(re.sub(r"^\W*(?:step )?\d+[.:)]\s*|^\W*(?:therefore|but|and then)\s*[:,]\s*", "", " ".join(str((made or {}).get("c_step") or "").split()), flags=re.I))
            new = new[:1].upper() + new[1:]
            wrong = self.wrong(n, new, before, needed)
            if not wrong:
                self.steps[n - 1], self.links[n - 1] = new, (n - 1, made["b_link"] if made.get("b_link") in links else links[0], " ".join(str(made.get("a_because") or "").split()))
                self.changed.append((old, new))
                return True
            fault = f"\nYour last one was not good: {wrong}"
        return False

    def plain(self, text, stems):
        return {w for w in shorts.bare(text).split() if stories.telling(w) & stems}

    def wrong(self, n, new, before, needed):
        """What a program can see is wrong with a new step, or ""."""
        size, known = len(new.split()), f"{self.idea} {' '.join(self.steps)}"
        if not 4 <= size <= 40:
            return "It has to be one whole sentence."
        if any(shorts.bare(new) == shorts.bare(s) for s in self.steps):
            return "That is there already."
        if late := stories.names(f"so {new}") - stories.capitals(known) - OFTEN:
            return f"{' and '.join(sorted(late))} is not in the story."
        if stories.LUCK.search(new) or STRUNG.search(new):
            return "It just happens. Somebody has to cause it."
        if not self.about(new) & self.about(before):
            return f'It has nothing to do with "{before}" Take up something that is in it.'
        if gone := needed - stories.telling(new):
            return f"This is missing, and it is needed later: {', '.join(sorted(self.plain(self.steps[n - 1], gone)))}."
        return ""

    def leave_out(self, n):
        old = self.steps.pop(n - 1)
        self.links.pop(n - 1)
        self.links = [(start - (start >= n) if start != n else 0, link, why) for start, link, why in self.links]
        self.changed.append((old, ""))

    def tighten(self, most):
        """Puts right what hangs in the air, and then what is flat. Whatever cannot be put right is left out if nobody misses it."""
        if not self.look():
            return False
        done, tried = 0, set()
        while done < most and (n := next((n for n in self.loose() if self.steps[n - 1] not in tried), 0)):
            done += 1
            tried.add(self.steps[n - 1])
            if not self.think(n, LINKS[:2]) and not self.needed(n) and 5 < len(self.steps) > n and all(self.links[m - 1][0] != n for m in range(n + 1, len(self.steps) + 1)):
                self.leave_out(n)
        if done < most and (n := self.flat()):
            self.think(n, ("BUT",))
        return bool(self.changed)

    def text(self):
        """The steps as one tells them, with the little word in front where a new one has none."""
        new, out = {b for _, b in self.changed}, []
        for step, (_, link, _) in zip(self.steps, self.links):
            first = step.split()[0]
            if step in new and not CAUSE.search(step) and not stories.TURN.search(step) and (first in stories.capitals(" ".join(s.partition(" ")[2] for s in self.steps)) or first in OFTEN):
                step = ("But " if link == "BUT" else "So ") + (step[0].lower() + step[1:] if first in OFTEN and first != "I" else step)
            out.append(step)
        return " ".join(out)

    def board(self):
        """For people who want to see how he built it."""
        rows = [f"   {self.steps[0]}"] if self.steps else []
        for n, step in enumerate(self.steps[1:], 2):
            rows.append(f"{(self.links[n - 1][1] if self.tied(n) else 'AND').rjust(9)}  {step}")
        return "\n".join(rows)


OFTEN = set("I He She They It We The A An His Her Their In On At When As While Now There Nobody Everybody Somebody You Your My Our Its That This These Those Then But So And Or Yet If Because Since Until Before "
            "Every Each One Two Three All No Not Only Even Still Again Through Under Over Behind Inside Outside From With Without By For To Out Up Down People Something Nothing Instead Once Both Some".split())


def strung(sentences):
    """The sentences that only begin with "then" or "later", if there are too many of them."""
    found = [s for s in sentences if STRUNG.search(s)]
    return found if len(found) > 2 and len(found) > .2 * len(sentences) else []


def tighten(teller, told, idea="", most=3, right=None):
    """A telling in which one thing leads to the next. right: says whether it is still the story that was asked for."""
    chain = Chain(teller, shorts.split_script(told), idea)
    if chain.tighten(most):
        new = chain.text()
        if (not right or right(new)) and stories.soundness(new) >= stories.soundness(told) - .05:
            told = new
        else:
            return told, None  # What he changed did not make it better.
    return told, chain if any(link for _, link, _ in chain.links) else None


def gaps(teller, paragraphs, most=3):
    """Where a story that is there already only goes "and then": [(paragraph, what is wrong, whether a new paragraph is better)]."""
    text = {"type": "string", "maxLength": 160}
    made = teller.reads("You read a story carefully and answer only from what it says.", "\n\n".join(f"[{n}] {p}" for n, p in enumerate(paragraphs, 1))
                        + '\n\nWhat happens in it, step by step and in order? For each step:\n- "a_paragraph": the number of the paragraph.\n- "b_happens": who does what, in one short sentence with words from the story.',
                        stories.form(steps=stories.rows(stories.form(a_paragraph={"type": "integer", "minimum": 1, "maximum": len(paragraphs)}, b_happens=text), 4, LONGEST)))
    steps = []
    for row in (made.get("steps") if isinstance(made, dict) and isinstance(made.get("steps"), list) else []):
        at, says = (row.get("a_paragraph"), " ".join(str(row.get("b_happens") or "").split())) if isinstance(row, dict) else (0, "")
        if type(at) is int and 1 <= at <= len(paragraphs) and (not steps or at >= steps[-1][0]) and len(stories.telling(says) & stories.telling(paragraphs[at - 1])) >= max(1, len(stories.telling(says)) / 2):
            steps.append((at, says if re.search(r"[.!?]$", says) else says + "."))
    chain, found = Chain(teller, [s for _, s in steps]), []
    if not chain.look():
        return []
    for n in chain.loose():
        at, before = steps[n - 1][0], steps[n - 2][1]
        if at not in [f[0] for f in found]:
            cause = chain.about(before)
            found.append((at, f'Between "{before}" and "{steps[n - 1][1]}" one can only say "and then". Write it so that the second thing happens because of the first one, or goes against it, and one can see why.',
                          lambda new, old, cause=cause: len(stories.telling(new) & cause) > len(stories.telling(old) & cause) or bool(CAUSE.search(new) and not CAUSE.search(old))))
    if not found and (n := chain.flat()):
        at, step = steps[n - 1]
        found.append((at, f'Everything goes as planned around "{step}" Something goes against them there: BUT. It comes from what they did before, and it makes the next thing harder.', lambda new, old: len(stories.TURN.findall(new)) > len(stories.TURN.findall(old))))
    return found[:most]
