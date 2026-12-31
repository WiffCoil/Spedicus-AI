"""An end that nobody saw coming, although it was there to be seen all the time.

Told to surprise, a small model brings in something new at the end: a stranger, a dream, a treasure. That is no surprise, because nobody could have known. So he first
reads his own story without its end and says what everybody expects now. Then he thinks up several ends, each around something from the beginning. A program chooses: the
more of the beginning is in it and the less of what everybody expects, the better. His own first end stays, unless another one is clearly better.
"""
import re

from . import chain, shorts, stories

BETTER = .25  # By how much. About one thing from the beginning, or a quarter of what was expected.
TOLD = re.compile(r"\b(?:ends?|ending|finally|at last|twist|until)\b", re.I)  # Who says how it ends gets that end.
DREAM = re.compile(r"\b(?:only|just|all) (?:been )?(?:a|in (?:a|his|her)) (?:dream|joke|game|prank)\b|\bwoke up\b|\bnever (?:been )?real\b", re.I)


def score(end, early, guesses, about):
    """How good an end is: from -1, just what everybody expects, to 1, all made of the beginning and foreseen by nobody."""
    words = about(end)
    if not words:
        return -1
    seen = max((len(words & about(g)) / len(words) for g in guesses), default=0)
    return min(2, len(words & about(early))) / 2 - seen


def wrong(end, steps, idea):
    """What a program can see is wrong with it, or ""."""
    known, before = f"{idea} {' '.join(steps)}", " ".join(steps[:-1])
    if not 4 <= len(end.split()) <= 30:
        return "It has to be one sentence of at most 25 words."
    if any(shorts.bare(end) == shorts.bare(s) for s in steps):
        return "That is there already."
    if late := stories.names(f"so {end}") - stories.capitals(known) - chain.OFTEN:
        return f"{' and '.join(sorted(late))} is not in the story."
    if stories.LUCK.search(end) or DREAM.search(end) or stories.rescued(f"{before} {end}") and not stories.rescued(" ".join(steps)):
        return "It comes from outside. It has to come from what was there."
    if stories.SWEET.search(end) or stories.LESSON.match(end) or stories.HAPPY.match(end):
        return "It is a nice end or a lesson. End with what somebody does or what one sees."
    return ""


def turn(teller, told, idea):
    """(the telling with the better end, the old end and what everybody expected), or (told, None) if his own end stays."""
    steps = shorts.split_script(told)
    if not 5 <= len(steps) <= 2 * chain.LONGEST or TOLD.search(idea) or stories.GENTLE.search(idea):
        return told, None
    text, about = {"type": "string", "maxLength": 200}, chain.Chain(teller, steps, idea).about
    early, most = steps[:max(2, len(steps) // 3)], "\n".join(steps[:-1])
    made = teller.reads("You watch many films, and you mostly guess right how they end.", f"This story stops before its end:\n{most}\n\nWhat does everybody expect now? Give the two most likely ends, each in one sentence, with words from the story.",
                        stories.form(ends=stories.rows(text, 2, 2)))
    guesses = [g for g in made.get("ends") or [] if isinstance(g, str) and about(g)] if isinstance(made, dict) and isinstance(made.get("ends"), list) else []
    if not guesses:
        return told, None
    made = teller.reads(teller.role("", True), f"A story without its end:\n{most}\n\nEverybody expects this:\n" + "\n".join(f"- {g}" for g in guesses) + "\nSo it must not end like that. Think of 4 other ends. Each one takes something that was seen "
                        "at the beginning and shows that it was different from what one believed: who really did it, what the thing really is, what somebody really wanted, or who pays for it now.\nThe beginning was:\n" + "\n".join(early)
                        + "\n\nIt follows from what they did themselves. Nobody new, no luck, no dream, and nobody explains it.\nFill in for each:\n- \"a_thing\": what from the beginning it is about.\n- \"b_believed\": what one believed about it.\n"
                        '- "c_end": the last sentence of the story, at most 25 words: what somebody does or says, or what one sees.',
                        stories.form(ends=stories.rows(stories.form(a_thing=text, b_believed=text, c_end=text), 4, 4)), steady=False)
    found = []
    for row in made.get("ends") if isinstance(made, dict) and isinstance(made.get("ends"), list) else []:
        end = stories.whole(" ".join(str(row.get("c_end") or "").split())) if isinstance(row, dict) else ""
        end = re.sub(r"^\W*(?:the )?end\s*:\s*", "", end, flags=re.I)
        end = end[:1].upper() + end[1:]
        if not wrong(end, steps, idea):
            found.append(end)
    rate = lambda end: score(end, " ".join(early), guesses, about)
    best = max(found, key=rate, default="")
    if not best or rate(best) < rate(steps[-1]) + BETTER:
        return told, None
    return f"{told[:told.rindex(steps[-1])]}{best}" if steps[-1] in told else " ".join([*steps[:-1], best]), {"old": steps[-1], "new": best, "expected": guesses}
