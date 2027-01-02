"""The storyboard: first what happens in each picture, and only then the film.

A small model that looks for pictures afterwards picks a word of the line and shows that. "You hold a griffin egg, and it cracks"
became a griffin that sits there. So there are three steps, and each does what it is good at:

- He plans the scenes before he writes (PLAN): who does what, and what is new in it. A line is then told about something that can be seen.
- He draws a storyboard of the finished lines, all at once (BOARD), so that "it" is what the line before talked about.
- The program reads what each line says (read): which thing it happens to and what happens. Then it lays every picture next to
  its line (check): what does not belong is taken out, what is missing is put in, and no picture is shown twice.
"""
import re

from . import cartoon, shorts

PLAN = """You plan a short film before anybody writes a word of it. It answers: {question}
How it really goes, and nothing else is true:
{steps}
What most people do not know: {surprise}
It begins with: {moment}

Make {count} scenes. Each shows the next thing that happens, because of the one before, until the question is answered. No scene shows again what another one showed. \
The first scene is what happens to "you", and the last one goes back to it. In between, look at the things that do it.
- "a_who": the one thing or person that does something in this scene, 1 to 3 words. Something that one can point at.
- "b_does": what we see it do, in a short sentence that begins with it: the real movement, with the thing it does that to.
- "c_new": what the viewer knows after this scene and did not know before, in at most 10 words."""
PLANNER = "You plan short films that explain something true, so that a child understands it. You do each task by filling in a form."
PLANNED = """This is what the pictures show, scene by scene. Line 1 belongs to scene 1, and so on. Each line tells what is seen in its scene and what is new in it, and never what another scene shows. \
Tell it, do not describe it: nobody says "we see" or "the scene". It stays one story: most lines begin with So, But, Then or Now, because the one before leads to them, one of the \
first three asks the question, and the last one begins with So, goes back to line 1 and answers it. The scenes:
{scenes}

"""
BOARD = """A voice tells the lines below, and you draw the storyboard: one picture for each line. Somebody who watches without sound has to understand the story from your pictures alone.

The film answers: {question}
{lines}

For each line:
- "a_about": who or what does something in this line, or has it done to it. If the line says "it", "he" or "they", name what that is. One thing, 1 to 3 words.
- "b_see": what we see happen, as one short sentence that begins with that thing: who does what to what. It shows this line and no other one. Never the same picture twice.
- "c_also": what else has to be in the picture so that one understands it: 0 to 2 things that one could touch, that are in the line or belong to it. Nothing that has nothing to do with it.
- "d_who": the person in it: "you" if the line talks to you or tells what you do, "nobody" if only the thing matters."""
ARTIST = "You draw storyboards for short films that explain something. You do each task by filling in a form."

# What can happen to a thing, and how a line says so. The first one that fits is taken, so the more exact ones come first. All of these are drawn, on the
# stage as well as in the art styles. "to" are those that somebody can do to a thing: "the knife cracks the shell" happens to the shell.
DEEDS = {
    "cracks open": (r"crack(?:s|ed|ing)?(?: (?:it |them )?open)?|hatch(?:es|ed|ing)?|split(?:s|ting)?|break(?:s|ing)? open|broke open|pops? open|bursts? open", True),
    "breaks": (r"break(?:s|ing)?|broken?|shatter(?:s|ed|ing)?|smash(?:es|ed|ing)?|snap(?:s|ped)?|crumbl(?:es?|ed|ing)|(?:falls?|comes?|tears?) apart", True),
    "explodes": (r"explod(?:es?|ed|ing)|burst(?:s|ing)?|blow(?:s|ing)? up|blew up|pop(?:s|ped|ping)?", True),
    "freezes": (r"fr(?:eez(?:es?|ing)|oze|ozen)|turns? (?:in)?to ice", True),
    "heats up": (r"heats|heated|heating|warms|warmed|warming|boils|boiled|boiling|cooks|cooked|cooking|bakes|baked|baking|(?:gets?|got|getting|becomes?|became|turns?|grows?|glows?) (?:\w+ )?(?:hot|hotter|warm|warmer|red-hot)", True),
    "melts": (r"melt(?:s|ed|ing)?|thaw(?:s|ed|ing)?|dissolv(?:es?|ed|ing)", True),
    "burns": (r"burn(?:s|ed|t|ing)?|catch(?:es)? fire|on fire|ignit(?:es?|ed|ing)", True),
    "goes dark": (r"go(?:es)? (?:dark|out|black)|went (?:dark|out)|stops? (?:glowing|shining)|dims?|turns? (?:it )?off|switch(?:es)? off", False),
    "glows": (r"glow(?:s|ed|ing)?|light(?:s|ing)? up|lit up|shin(?:es?|ing)|shone|flash(?:es|ed|ing)?|gives? off (?:\w+ )?light|turns? (?:it )?on|switch(?:es)? on|sparkl(?:es?|ing)", True),
    "is built": (r"buil(?:ds?|t|ding)|weav(?:es?|ing)|w(?:ove|oven)|puts? (?:\w+ ){0,3}together", True),
    "multiplies": (r"multipl(?:y|ies|ied)|doubl(?:es?|ed)|pil(?:es?|ed) up|(?:gets?|makes?|there are) (?:more and more|thousands|millions|hundreds)", True),
    "shrinks": (r"shr[iu]nks?|shrank|shrinking|gets? (?:smaller|thinner|narrower)|squeez(?:es?|ed|ing)|narrows?", True),
    "grows": (r"gr[oe]ws?|growing|swell(?:s|ed|ing)?|swollen|puffs? up|expand(?:s|ed|ing)?|stretch(?:es|ed|ing)?|gets? (?:bigger|larger|longer|huge|taller|fatter)|inflat(?:es?|ed|ing)", True),
    "rolls": (r"roll(?:s|ed|ing)?", True),
    "spins": (r"sp[iu]n(?:s|ning)?|twirl(?:s|ing)?|whirl(?:s|ing)?|rotat(?:es?|ing)|turns? (?:a)?round", True),
    "shakes": (r"shak(?:es?|ing)|shook|trembl(?:es?|ing)|wobbl(?:es?|ing)|shiver(?:s|ing)?|vibrat(?:es?|ing)|rattl(?:es?|ing)|bump(?:s|ed|ing)? (?:into|against)|jiggl(?:es?|ing)", True),
    "falls": (r"fall(?:s|ing)?|fell|drop(?:s|ped|ping)?|sink(?:s|ing)?|sank|lands? (?:on|in)|crash(?:es|ed)? down", False),
    "floats away": (r"float(?:s|ed|ing)?|ris(?:es?|ing)|rose|drift(?:s|ed|ing)?|goes up|lifts? off|blows? away|carried (?:away|off|up)", False),
    "hangs": (r"(?:hang(?:s|ing)?|hung|dangl(?:es?|ed|ing))(?! (?:out|on|onto|together|around|up)\b)|over (?:your|their|our|his|her) heads?", False),
    "jumps": (r"jump(?:s|ed|ing)?|hop(?:s|ped|ping)?|leap(?:s|ed)?|bounc(?:es?|ed|ing)", False),
    "flies in": (r"fl(?:y|ies|ew|ying)", False),
    "splashes": (r"splash(?:es|ed|ing)?|spill(?:s|ed|ing)?|leak(?:s|ed|ing)?|drip(?:s|ped|ping)?|pour(?:s|ed|ing)?|squirt(?:s|ed|ing)?|gush(?:es|ed)?|flood(?:s|ed|ing)?", True),
    "slides": (r"slid(?:es?|ing)?|push(?:es|ed|ing)?|shov(?:es?|ed)|mov(?:es?|ed|ing)|pull(?:s|ed|ing)?", True),
    "runs": (r"runs? (?:away|off|along|down|up)|rac(?:es?|ed|ing)|rush(?:es|ed|ing)?|speeds?|zooms?|flow(?:s|ed|ing)?|travel(?:s|ed|ing)?|escap(?:es?|ed|ing)", False)}
INTO = r"(?:go(?:es)?|gets?|went|flow(?:s|ed)?|rush(?:es|ed)?|runs?|falls?|fell|slid(?:es?)|slips?|seeps?|sinks?|mov(?:es?|ed)|travels?|pour(?:s|ed)?|soaks?|climbs?|crawls?|enters?|disappears?|vanish(?:es)?|drops?|flies|flew)(?: \w+)? (?:into|inside|in)"
OUT = r"(?:com(?:es?|ing)|came|gets?|leaks?|shoots?|shot|shooting|flow(?:s|ed)?|rush(?:es|ed)?|pops?|bursts?|spills?|pour(?:s|ed)?|jumps?|flies|flew|escap(?:es?|ed)|crawls?|climbs?|drips?|squirts?|falls?|fell|floats?)(?: \w+)? (?:out|from)(?: of)?"
NOT = re.compile(r"\b(?:not|never|no|nothing|cannot|without|nobody|stops?|instead of)\b|n't\b", re.I)
OBJECT = re.compile(r"\W*(?:(?:open|up|down|out|apart|off|on|away|against|into) )?(?:(?:the|an?|your|its|his|her|their|my|our|this|that|these|those|some|every|each|any|more|all|one|two|three|many|both)\b|it\b|them\b)", re.I)
PASSIVE = re.compile(r"\b(?:is|are|was|were|gets?|got|been|being|be)(?: \w+)? $", re.I)
SHUT = re.compile(r" (?:shut|closed|tight|at|back|out of|a (?:photo|picture|selfie)|your fingers)\b", re.I)  # "Your eyes snap shut": nothing breaks there.
LIMB = re.compile(r"\b(?:necks?|joints?|knees?|knuckles?|elbows?|wrists?|ankles?|hands?|fingers?|toes?|thumbs?|foot|feet|backs?|spines?|shoulders?|hips?|jaws?|jaw bones?|ears?)$")
BROKE = re.compile(r"\b(?:brok|break|shatter|smash|crush|burst|explo)", re.I)
IT = {"it", "they", "them", "this", "that", "he", "she", "one"}
WHOLE = {name: re.compile(rf"\b(?:{words})\b", re.I) for name, (words, _) in DEEDS.items()} | {"goes in": re.compile(rf"\b{INTO}\b", re.I), "comes out": re.compile(rf"\b{OUT}\b", re.I)}
NEW = ["hangs", "cracks open", "rolls", "heats up", "freezes", "goes dark", "is built", "slides", "goes in", "comes out"]  # What a film that explains can show and a cartoon could not.
SOUNDS = {"hangs": "creak", "cracks open": "snap", "rolls": "whoosh", "heats up": "whoosh", "freezes": "stop", "goes dark": "stop", "is built": "pop", "slides": "whoosh", "goes in": "pop", "comes out": "pop"}
HELD = ("holds", "eats", "throws", "gives", "looks closely", "hugs")
HANDY = ("cracks open", "goes dark", "glows", "heats up", "freezes", "shakes", "melts", "grows", "shrinks", "breaks")  # What can happen to a thing in a hand.


# What the picture shows already does not happen a second time: a cracked screen does not break.
DONE = re.compile(r"(?:broken|cracked|burnt|torn|spilled|melted|open|empty|flat|wilted|fallen|leaking|curdled|rotten|dripping|clogged|crashed)\b")


def read(say, there, last=""):
    """[(where, what happens, to which thing, with which other thing)]: what a line says that things do, in its order.
    there: [(from, to, thing)] counted in words, everything drawable in the line. last: what the line before was about, for "it" and "they".
    A deed whose thing cannot be shown is left out: "the knife breaks its rooms" breaks no knife."""
    found, taken = [], []

    def count(text):
        return len(shorts.bare(text).split())

    for deed, look in (("goes in", WHOLE["goes in"]), ("comes out", WHOLE["comes out"]), *((d, WHOLE[d]) for d in DEEDS)):
        for hit in look.finditer(say):
            if any(hit.start() < b and a < hit.end() for a, b in taken):
                continue
            if hit[0].lower() == "leaking" and re.match(r" (?!(?:from|out|into|through|onto|on|in|at|all|down|and)\b)\w", say[hit.end():]):
                continue  # "A spark met leaking hydrogen": no spark splashes there.
            if hit[0].lower().startswith("snap") and SHUT.match(say[hit.end():]) or deed == "goes in" and re.search(r"\bout in\b", hit[0], re.I):
                taken.append(hit.span())  # "Your hair falls out in the shower" goes into no shower.
                continue
            clause = max((m.end() for m in re.finditer(r"[.!?;:]\s", say[:hit.start()])), default=0)
            ahead = say[clause:hit.start()]
            near = re.split(r",|\b(?:and|but|so|because|until|when|while|if|then)\b", ahead)[-1]
            if NOT.search(near):  # "It never cracks" shows no crack.
                taken.append(hit.span())
                continue
            here, start, after = count(say[:hit.start()]), count(say[:clause]), count(say[:hit.end()])
            before = [q for q in there if start <= q[0] and q[1] <= here]
            behind = [q for q in there if q[0] >= after]
            word = next((w for w in reversed(shorts.bare(near).split()) if w in IT), "")
            subject = before[-1][2] if before else ""
            close = count(say[:clause] + ahead[:len(ahead) - len(near)])
            mine = [q for q in before if q[0] >= close]
            if not mine and shorts.bare(near).split() and not word:  # Somebody else does it: "you", or a thing that cannot be shown.
                subject = ""
            elif mine:
                subject = mine[0][2] if len(mine) == 1 else mine[-1][2]
            elif word:
                subject = subject or last
            elif before and not shorts.bare(near).split():  # "The tick drinks your blood and swells": the tick does both. So does "it".
                first = shorts.bare(re.split(r",", say[clause:])[0]).split()
                lead = next((n for n, w in enumerate(first[:4]) if w in IT), None)
                if before[0][0] - start <= 3 and before[0][0] - start < (lead if lead is not None else 9):
                    subject = before[0][2]
                elif lead is not None and last:
                    subject = last
            if deed in ("goes in", "comes out"):
                other = next((q[2] for q in behind if q[0] - after < 5), "")
                if subject and other and other != subject:
                    found.append((hit.start(), deed, subject, other))
                    taken.append(hit.span())
                continue  # Without the other thing it is an ordinary movement, and one of the next ones.
            thing, gives = subject, DEEDS[deed][1] and not (deed == "explodes" and re.match(r" (?:on|in|at|when|as)\b", say[hit.end():])) or "off" in hit[0].lower().split()
            if gives and not PASSIVE.search(ahead) and (own := OBJECT.match(say[hit.end():])):
                whole = own[0].split()[-1].lower() in ("it", "them")
                patient = next((q[2] for q in behind if q[0] - after < 5), "")
                thing = (last or subject) if whole and not before else before[-1][2] if whole else patient
            taken.append(hit.span())
            if LIMB.search(thing) and deed in ("cracks open", "breaks", "explodes") and not BROKE.search(hit[0]):
                deed = "shakes"  # A neck that cracks makes a sound. It does not lie there in two halves.
            if thing and not (DONE.match(thing) and deed in ("cracks open", "breaks", "explodes", "burns", "melts")):
                found.append((hit.start(), deed, thing, ""))
    return sorted(found)


def planned(film, count, steps, moment):
    """The scenes of the film as [(who, what it does, what is new)], or [] if his plan goes round in circles."""
    text = {"type": "string", "maxLength": 100}
    made = film.ask(PLANNER, PLAN.format(question=film.question, steps="\n".join(f"- {s}" for s in steps[:-1]), surprise=steps[-1], moment=moment, count=count),
                    cartoon.form(scenes=cartoon.rows(cartoon.form(a_who={"type": "string", "maxLength": 28}, b_does=text, c_new=text), count, count)))
    scenes, names = [], {w for s in steps for w in re.findall(r"(?<=[\w,] )[A-Z]\w+", s)}  # "The Book shows": only what the facts write that way is a name.
    for row in made.get("scenes") or []:
        who, does, new = (" ".join(str(row.get(k, "")).split()) for k in ("a_who", "b_does", "c_new"))
        does = re.sub(r"^(?:they|it|he|she)\b\s+(?=\w)", "", does, flags=re.I) if who else does  # "Old storytellers" and "they paint it" are "Old storytellers paint it".
        if who and not set(shorts.bare(who).split()) & set(shorts.bare(does).split()[:4]):  # "Griffin" and "The griffin sits on it" are one.
            does = f"{who} {does}"
        does = re.sub(r"(?<=\w )[A-Z][a-z]+", lambda m: m[0] if m[0] in names else m[0].lower(), does)
        if does and not any(film.same(does, other) for _, other, _ in scenes):
            scenes.append((who, does, new))
    return scenes if len(scenes) > 3 else []


def told(scenes):
    """The scenes as a part of the request for the story."""
    return PLANNED.format(scenes="\n".join(f"{n}. {does.rstrip('.')}. New: {new}" for n, (_, does, new) in enumerate(scenes, 1)))


def drawn(film, lines):
    """His storyboard: for each line {"about", "see", "also", "who"}. What he forgot is empty."""
    row = cartoon.form(a_about={"type": "string", "maxLength": 30}, b_see={"type": "string", "maxLength": 110}, c_also={"type": "array", "maxItems": 2, "items": {"type": "string", "maxLength": 24}}, d_who=["you", "nobody", "somebody else"])
    made = film.ask(ARTIST, BOARD.format(question=film.question or film.topic, lines="\n".join(f"{n}. {l['say']}" for n, l in enumerate(lines, 1))),
                    cartoon.form(pictures=cartoon.rows(row, len(lines), len(lines)))).get("pictures") or []
    made = [r if isinstance(r, dict) else {} for r in made[:len(lines)]] + [{}] * (len(lines) - len(made))
    return [{"about": str(r.get("a_about") or ""), "see": " ".join(str(r.get("b_see") or "").split()), "also": [str(x) for x in r.get("c_also") or []], "who": r.get("d_who", "")} for r in made]


def check(shots, lines, flat=False, huge=()):
    """Lays every picture next to its line and puts it right. Returns what was changed, in words.
    lines[n]["may"]: everything the line talks about, "it" and "they" included. "named": what it names itself. "plan": (what happens, to what, with what)."""
    changed = []
    for number, (shot, line) in enumerate(zip(shots, lines), 1):
        may, named, plan, told = line.get("may") or (), list(line.get("named", ())), line.get("plan"), []
        for part in ("thing", "also"):
            if shot[part] and may and shot[part] not in may:
                told.append(f"took out the {shot[part]}, which the line does not talk about")
                shot[part] = ""
        if plan:
            does, thing, other = plan
            if (shot["thing"], shot["thing_does"]) != (thing, does):
                told.append(f"the {thing} {does}" + (f" ({other})" if other else ""))
            was = shot["thing"]
            shot.update(thing=thing, thing_does=does, when=line.get("when") or shot["when"], also=other or (shot["also"] if shot["also"] != thing else "") or (was if was != thing and was in named else ""))
            if shot["does"] in HELD and (thing in huge or does not in HANDY):  # What rolls away is not in a hand.
                shot["does"] = "points"
            if other and flat:
                shot["who"] = "nobody"  # Both are needed, and the way between them.
        elif not shot["thing"] and (new := next(iter(named), "") or not shot.get("only_people") and next((p for p in line.get("props", ())), "")):
            shot["thing"] = new
            told.append(f"put in the {new}")
        if shot["also"] == shot["thing"]:
            shot["also"] = ""
        if not shot["also"] and (missing := next((n for n in named if n != shot["thing"]), "")):
            shot["also"] = missing
            told.append(f"put in the {missing}, which the line names")
        if told:
            changed.append(f"{number}. {'; '.join(told)}.")
    return changed


def fresh(shots, huge=()):
    """Nobody looks at the same picture twice. If nothing new happens, one sees who lives through it."""
    changed = []
    for number, (last, shot) in enumerate(zip(shots, shots[1:]), 2):
        if all(shot[k] == last[k] for k in ("thing", "thing_does", "also", "who", "does", "place")):
            if shot["who"] == "nobody":
                shot.update(who="you", does="points" if shot["thing"] in huge or shot["also"] else "looks closely")
            else:
                shot.update(does=next(d for d in ("thinks", "points") if d != shot["does"]), camera="close on face" if last["camera"] != "close on face" else "zoom out")
            changed.append(f"{number}. Another picture than the one before.")
    return changed
