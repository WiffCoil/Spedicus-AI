"""What in a story is not happening here and now: a dream, a memory, an old legend, a plan. Each gets an art style of its own, so that one sees at once what it is.

Everything else in the film keeps the usual look. Words in the story say where such a passage begins, so nothing turns into a watercolor for no reason. The model
may say how far it goes and which style suits it best; without a usable answer, words decide that as well. The styles are painted by stage/brush.js.
"""
import re

from . import styles

# Styles that need solid things to be seen at all, such as folded paper, change nothing on the drawn stage.
FLAT = {s["id"]: s for s in styles.ALL if "font" in s and s["id"] not in ("folded", "dollhouse", "balloon", "felt", "toon")}


def flat(home):
    """The same with those that he invented. Each of them can be painted on the drawn stage."""
    return {**FLAT, **{s["id"]: s for s in styles.own(home)}}


# For which kinds one of his own styles may be right, and what in its title or its idea says so. A memory or a plan has a look that everybody understands at once, so it keeps that.
OWN_FOR = {"nightmare": "nightmare dark black shadow storm fear night", "dream": "dream dreams sleep night moon stars cloud clouds sea floating soft", "legend": "legend old ancient gold carved temple tapestry stone king myth", "imagination": "imagination toy candy play crayon paper magic",
           "magic": "magic spell glow glowing crystal stars witch"}
SMALL = set("with from that this they them their there have what when into onto over like made make look looks style color colors colored line lines where while your some then than were very every each thing things".split())
MOST, LONGEST = 3, 6  # Such passages in one film, and lines in one of them.

# kind: (what it is, the words with which it begins, the styles that suit it, the best first)
KINDS = {
    "nightmare": ("a bad dream", r"\bnightmares?\b|\bbad dream\b", ("noir", "woodblock", "shadow")),
    "dream": ("what somebody dreams while asleep", r"\bdream(?:ed|t|s)? (?:that|he|she|they|it|I)\b|\bin (?:his|her|the|that|a|their|my) dream\b|\b(?:began|started) to dream\b", ("watercolor", "paper", "glass")),
    "memory": ("what happened long before, and somebody remembers or tells now", r"\bremember(?:ed|s)? (?:how|the (?:day|night|time|summer|winter)|when)\b|\b(?:years|summers|winters) (?:ago|before|earlier)\b|\bback then\b|"
               r"\bwhen (?:he|she|they|I) (?:was|were|had been) (?:still )?(?:little|small|young|a (?:little |small |young )?(?:boy|girl|child|kid))\b", ("rubber", "line", "watercolor")),
    "legend": ("an old tale or legend that is told inside the story", r"\blegend (?:says|said|has it|tells|told|goes)\b|\b(?:the|an) (?:old|ancient) (?:story|tale|legend|song|book|map) (?:says|said|tells|told|goes|went)\b|\bthey say that (?:long|once|hundreds)\b|\bcenturies ago\b|"
               r"\b(?:hundred|thousand)s? (?:of )?years ago\b", ("manuscript", "shadow", "woodblock", "glass")),
    "imagination": ("what somebody only imagines or pretends", r"\b(?:imagined|pictured|pretended|daydreamed|daydreams)\b|\bin (?:his|her|my|their) (?:mind|imagination|head),? (?:he|she|it|there|the|I|they)\b", ("crayon", "paper", "clay", "blocks")),
    "plan": ("a plan, before anybody carries it out", r"\b(?:the|his|her|their|my|this) plan (?:was|is|went)\b|\b(?:here is|here's) (?:the|my) plan\b|\b(?:drew|sketched|unrolled) (?:a|the|his|her) (?:\w+ )?(?:plan|plans|blueprint)\b", ("blueprint", "chalkboard", "line")),
    "game": ("inside a video game", r"\b(?:in|into|inside) (?:the|a|his|her) (?:(?:video|computer|arcade) )?game(?! of\b)\b|\blevel (?:one|two|three|ten|\d+)\b", ("pixel", "blocks")),
    "seen through": ("what is inside somebody or something, as a machine sees it", r"\bx-?ray\w*\b|\bscanner (?:showed|shows|beeped)\b", ("xray", "blueprint")),
    "magic": ("a spell or a vision", r"\b(?:cast|spoke|whispered|muttered) (?:a|the|his|her) (?:\w+ )?spell\b|\bthe spell (?:hit|struck|worked|began)\b|\b(?:had|saw) a vision\b|\bcrystal ball (?:showed|shows|glowed)\b", ("neon", "glass", "watercolor")),
}
# What stands in the story makes one of them the right one.
SUITS = (("woodblock", r"\b(?:japan\w*|samurai|ninja|geisha|kimono)\b"), ("manuscript", r"\b(?:knights?|kings?|queens?|castles?|monks?|dragons?)\b"), ("shadow", r"\b(?:campfire|puppets?|sultan|desert)\b"), ("glass", r"\b(?:church|cathedral|angels?|saints?)\b"),
         ("crayon", r"\b(?:crayons?|kindergarten|toddler)\b"), ("clay", r"\b(?:clay|pottery|potter)\b"), ("chalkboard", r"\b(?:teacher|school|classroom|professor|chalk)\b"), ("poster", r"\b(?:postcard|travel poster|vacation)\b"), ("stitch", r"\b(?:quilt|embroider\w*|tapestry)\b"),
         ("blocks", r"\btoy (?:blocks|bricks)\b"))
OVER = re.compile(r"\b(?:wok\w*|wakes?|awoke|opened (?:his|her|their|my) eyes|shook (?:his|her|the|my) head|blinked|back (?:in|at|to) (?:the|his|her) (?:real|present|kitchen|room|bed)|now|today|tonight|this time|these days|ever since|suddenly the phone|the (?:alarm|doorbell|phone)|"
                  r"the (?:dream|vision|game|legend|memory|tale|story) (?:was|is|had) (?:over|gone|ended)|game over|in reality|in truth|but really)\b", re.I)
ASK = """Some lines of this story show what is not happening here and now: {kinds}. Such a passage gets its own art style in the film, so that everybody sees at once what it is.
Fill in one row for each passage:
- "a_first" and "b_last": the numbers of its first and last line. It ends where the story is back in the here and now. A passage is short, one to six lines.
- "c_kind": what it is.
- "d_style": the art style that suits it best: {styles}.

An example, from another story:
1. Otto fell asleep on the sofa.
2. He dreamed that the sofa could swim.
3. It swam out to sea with him.
4. Then the doorbell rang.
The passage: 2 to 3, dream, Watercolor."""


def begins(say, first=False):
    """What kind of passage begins with this line, or "". The first line of a story sets the scene, and is no memory."""
    if re.search(r"\b(?:not|never|n't|no longer|couldn't|cannot) (?:\w+ )?(?:remember|imagine|dream)|\b(?:always|only|had long) dreamed (?:of|about)", say, re.I):
        return ""
    return next((kind for kind, (_, sign, _) in KINDS.items() if re.search(sign, say, re.I) and not (first and kind in ("memory", "legend"))), "")


def ends(lines, at):
    """The line after the last one of the passage that begins there, as far as words tell it."""
    kind, scene = begins(lines[at]["say"]), lines[at].get("scene")
    most = min(len(lines), at + (LONGEST if kind in ("dream", "nightmare", "game") else 4 if kind == "legend" else 3))
    return next((n for n in range(at + 1, most) if lines[n].get("scene") != scene or OVER.search(lines[n]["say"]) or lines[n]["who"] != lines[at]["who"] and kind in ("memory", "legend", "plan")), most)


def fitting(kind, text, own):
    """(those of his own styles that suit this passage, those that he may take as well), the best first. Not the ones that nobody liked."""
    words = lambda t: {w for w in re.findall(r"[a-z]{4,}", str(t).lower())} - SMALL
    if kind not in OWN_FOR:
        return [], []
    about, there = words(text) | words(OWN_FOR[kind]), [s for s in own.values() if s.get("liked") is not False]
    shared = {s["id"]: len(about & words(f"{s['title']} {s['note']} {s.get('idea', '')}")) for s in there}
    there.sort(key=lambda s: (-shared[s["id"]], not s.get("liked")))
    return [s for s in there if shared[s["id"]] > 1], [s for s in there if shared[s["id"]] < 2]


def style_for(kind, text, wish="", own=None):
    """The style of a passage: the one that the story asks for, the one that he chose, or the best for its kind."""
    good = KINDS[kind][2]
    said = next((s for s, sign in SUITS if re.search(sign, text, re.I) and (s in good or s in ("poster", "stitch", "clay", "crayon"))), "")
    own = own or {}
    chosen = next((s for s in own.values() if wish and styles.plain(s["title"]) == styles.plain(wish)), None) or (styles.find(wish) if wish else None)
    right, _ = fitting(kind, text, own)
    return said or (chosen["id"] if chosen and (chosen["id"] in FLAT or chosen["id"] in own) else right[0]["id"] if right and sum(map(ord, text)) % 2 else good[0])


def passages(lines, fill, looks=None, own=None):
    """[{"first", "last", "kind", "style"}] for the lines of a film, numbered from 0. fill asks the model to fill in a form, and gives {} if it could not.
    looks: {kind: style} of the parts of a series before this one, where a memory looks like a memory every time. It is added to.
    own: {id: style} of those that he invented. They are among what he may choose, if one suits the story or now and then, and never the only choice."""
    own = own or {}
    looks = {} if looks is None else looks
    signs = {n: kind for n, line in enumerate(lines) if (kind := begins(line["say"], n == 0))}
    if not signs:
        return []
    kinds = list(dict.fromkeys(signs.values()))
    offered = list(dict.fromkeys(s for k in kinds for s in KINDS[k][2])) + [s for s, sign in SUITS if any(re.search(sign, l["say"], re.I) for l in lines)]
    offered = {FLAT[s]["title"]: FLAT[s]["note"] for s in dict.fromkeys(offered)}
    whole_ = " ".join(l["say"] for l in lines)
    for kind in kinds if own else ():
        right, others = fitting(kind, whole_, own)
        offered |= {s["title"]: s["note"] or s.get("idea", "") for s in [*right[:2], *(others[:1] if sum(map(ord, whole_)) % 3 == 0 else [])]}
    row = {"a_first": int, "b_last": int, "c_kind": kinds, "d_style": [*offered]}
    made = fill(ASK.format(kinds="; ".join(f"{k} ({KINDS[k][0]})" for k in kinds), styles="; ".join(f"{t} ({note})" for t, note in offered.items()))
                + "\n\nNow this story:\n" + "\n".join(f"{n}. {l['say']}" for n, l in enumerate(lines, 1)), row, min(MOST, len(signs)))
    made = [m for m in made if isinstance(m, dict)] if isinstance(made, list) else []
    found, taken = [], -1
    for at, kind in signs.items():
        if at <= taken or len(found) == MOST:
            continue
        end = ends(lines, at)
        whole = lambda m, k: m[k] if type(m.get(k)) is int else -9
        mine = next((m for m in made if abs(whole(m, "a_first") - 1 - at) <= 1 and whole(m, "b_last") > at), {})
        if mine:  # Where it says that one wakes up, or a new scene begins, it is over whatever the model says.
            stop = next((n for n in range(at + 1, len(lines)) if lines[n].get("scene") != lines[at].get("scene") or OVER.search(lines[n]["say"])), len(lines))
            end = min(whole(mine, "b_last"), stop, at + LONGEST)
        text = " ".join(l["say"] for l in lines[at:end])
        looks[kind] = style = looks[kind] if looks.get(kind) in FLAT or looks.get(kind) in own else style_for(kind, text, mine.get("d_style") if isinstance(mine.get("d_style"), str) else "", own)
        found.append({"first": at, "last": end - 1, "kind": kind, "style": style})
        taken = end - 1
    # If nearly everything were a dream, the usual look would be the exception, and nobody would understand it.
    size = lambda: sum(p["last"] - p["first"] + 1 for p in found)
    for p in reversed(found):
        if size() > .5 * len(lines):
            p["last"] = min(p["last"], p["first"] + 1)
    while found and size() > .6 * len(lines):
        found.pop()
    return found


# What the one who writes the story is told about it.
HINT = ("- If the story needs a dream, a memory, an old legend, a plan or something that is only imagined, let it be at most one, two or three sentences long, and begin it with words such as \"Years ago\", \"He dreamed that\", "
        "\"The legend says that\" or \"She imagined\". The film shows it in an art style of its own.\n")


def told(passages_, own=None):
    there = {**FLAT, **(own or {})}
    return "; ".join(f"the {p['kind']} in lines {p['first'] + 1} to {p['last'] + 1} is in the style {there[p['style']]['title']}" for p in passages_)
