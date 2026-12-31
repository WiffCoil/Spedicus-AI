"""The art styles that Spedicus knows, each with a title of its own, so that nobody gets them mixed up.

stage/styles.json lists them, stage/looks.js draws them, stage/fonts has the lettering of each, and stage/styles.jpg shows
them all. One film has one style, for the people, the things and the places. A new style gets a new title and a line in the
list, also when somebody else adds it.

Those that he invented himself (see artist.py) are kept in the data folder of the user, with a small picture of each. What is said
here about ALL is about the ones that come with Spedicus; every(home) has his own ones as well.
"""
import datetime
import json
import re
from pathlib import Path

STAGE = Path(__file__).with_name("stage")
SHEET, FONTS = STAGE / "styles.jpg", STAGE / "fonts"
ALL = json.loads((STAGE / "styles.json").read_text(encoding="utf-8"))
RULE = ("An art style is a scheme, not a filter: it has its own scenes, people, movement and way to go on. One video has one art style. People, animals, things and places all look as if the same hand had drawn them. "
        "Never put a photo or a photo-like thing into a drawn scene: draw it new, in the style of that video. The one exception is a made-up story: its dreams, memories, legends and plans may each have another style than the rest of the film, so that one sees at once what they are.")


def plain(text):
    return " ".join(re.findall(r"[\w'-]+", str(text).lower().replace("\u2019", "'")))


def names(style):
    return [n for n in (plain(style["title"]), *map(plain, style["words"].split(";"))) if n]


OWN, PICTURES, HABITS = "own-styles.json", "own-styles", "styling.json"
ID = re.compile(r"own-[0-9a-f]{4,32}")
TAKEN = {n for s in ALL for n in names(s)}


def fit(entry):
    """One of his own styles as everybody may use it, or None if it is damaged or bears the name of another one. The file may come from a save file of somebody else, and what is in it reaches the page, the stage and the subtitles."""
    try:
        title, color = " ".join(re.sub(r"[^\w'\u2019 ,&-]", " ", entry["title"]).split())[:60], lambda c: re.fullmatch(r"#[0-9a-fA-F]{6}", c)
        if (not ID.fullmatch(entry["id"]) or not plain(title) or plain(title) in TAKEN or not isinstance(entry["design"], dict) or not re.fullmatch(r"[\w .-]+\.ttf", entry["font"]) or not (FONTS / entry["font"]).is_file()
                or not re.fullmatch(r"[\w -]{1,60}", entry["family"]) or not color(entry["fill"]) or not color(entry["line"]) or not 20 <= entry["size"] <= 400):
            return None
        # One word such as "night" is in many a wish that is not about a style, and what means one of the others stays theirs.
        words = [w for w in map(plain, str(entry.get("words") or "").split(";")) if " " in w and w not in TAKEN]
        liked = entry.get("liked")
        return {**entry, "title": title, "note": " ".join(str(entry.get("note") or "").split())[:200], "idea": " ".join(str(entry.get("idea") or "").split())[:300], "words": ";".join(words), "tool": "make_short", "own": True, "liked": liked if isinstance(liked, bool) else None}
    except (KeyError, TypeError, AttributeError):
        return None


def own(home):
    """The styles that he invented himself, the oldest first."""
    try:
        found = json.loads((Path(home) / OWN).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    out = {}
    for style in filter(None, map(fit, found if isinstance(found, list) else [])):
        if plain(style["title"]) not in {plain(s["title"]) for s in out.values()}:
            out.setdefault(style["id"], style)
    return [*out.values()]


def every(home=None):
    """All styles that there are, his own ones last."""
    return [*ALL, *(own(home) if home else [])]


def picture(home, style):
    """The small picture that shows one of his own styles, or None."""
    file = Path(home) / PICTURES / f"{style['id']}.jpg"
    return file if ID.fullmatch(style["id"]) and file.is_file() else None


# When the user wants a style that is not there yet. "Picasso invented a new art style" is no such wish, and neither is "the new style of shoes".
_KIND = r"(?:(?:art|drawing|visual|animation|picture|painting|film|cartoon|graphic) )*"
_VERY = r"(?:(?:completely|totally|entirely|brand|whole|really|very) )*"
_MIND = r"(?:invent|make up|create|design|develop|dream up|think up|think of|come up with|work out)"
NEW = re.compile(rf"\b(?:in|with|using|use|try|want|have|as|make|give (?:me|it|us)|show me) (?:(?:an?|the|another|some|your|its?|this|that|it|one|all|each|every|in) )*{_VERY}(?:new|unseen|never seen) {_VERY}{_KIND}style\b(?! of (?!your\b|its\b|his\b))"
                 rf"|\b{_KIND}style (?:all )?of (?:your|his|its) (?:very )?own\b|\b(?:your|an|its|his) (?:very )?own (?:new |unique |special )?{_KIND}style\b"
                 rf"|\b{_MIND} (?:me |us |yourself )?(?:(?:an?|another|some|your|own|the|one|two|three|new) )*(?:[\w'-]+ ){{0,4}}?{_KIND}styles?\b"
                 rf"|\bnew {_KIND}style (?:each|every) (?:time|video|film|day|week)\b|\bstyle (?:that )?(?:nobody|no one|no-one) (?:has |have )?(?:ever )?(?:seen|made|used|drawn)\b|\bstyle (?:that )?(?:does not|doesn't) exist\b"
                 rf"|(?<!'s )(?<!s' )(?<!about )\bnew (?:art|drawing|animation) style$|^(?:an?|another|some) {_VERY}new {_KIND}style(?: please)?$")
NOT_NEW = re.compile(rf"\b(?:no|not(?: in| with)?|without|don't (?:want|use|need|invent|make up|create)|do not (?:want|use|need|invent|make up|create)|never|stop (?:inventing|making up)|instead of) (?:(?:an?|any|the|your|in|with|another) )*(?:new |own )*{_KIND}styles?\b"
                     r"|\b(?:invented|created|developed|founded|started|discovered) (?:(?:an?|the|his|her|their|this) )?(?:[\w'-]+ ){0,3}?styles?\b|\b(?:css|writing|hair\w*|dance|dancing|clothing|fashion|music\w*|cooking|font|button|text|web|page|life|leadership) styles?\b|\bstyles? ?(?:guides?|sheets?)\b|\bstyle for (?:the|my|this|our) (?:header|page|site|website|web page|buttons?|table|text|essay|letter)\b"
                     rf"|\b(?:how|why|when|where|who) (?:(?:did|do|does|can|could|to|would) )(?:[\w'-]+ ){{0,4}}?{_MIND}\b")
HIS = re.compile(rf"\b(?:one|any|some) of (?:your|his) own {_KIND}styles\b|\b(?:in|with|use) (?:your|his) own {_KIND}styles\b|\bstyles? (?:that )?(?:you|he)(?:'ve| have)? (?:(?:just|once|yourself) )*(?:invented|made|created|designed|came up with|come up with|thought up)\b")
LATEST = re.compile(r"\b(?:last|latest|newest|just|the style)\b")


def new_one(text):
    """Whether the user asks for a style that does not exist yet: "in a new art style", "a style of your own", "invent a style"."""
    said = plain(text)
    return bool(NEW.search(said)) and not NOT_NEW.search(said) and not HIS.search(said)


_CLAUSE = r"\b(?:that|with|made|like|which|where|called|named|inspired|based|from|full|as if|in which|out of|using)\b"
_FILLER = set("a an the of your his its own new art drawing visual animation me us one another completely totally entirely brand whole really very some two three up with".split())


def wish_in(text):
    """What the user says about the new style itself, or "": "in a new art style made of sea glass" is about sea glass."""
    if not new_one(text) or not (m := re.search(r"\b(?:(?:new|own|another|invent|create|design|develop|make up|think up|dream up|come up)\b([^.!?\n]*?)\b)?styles?\b([^.!?\n]*)", str(text), re.I)):
        return ""
    before = " ".join(w for w in (m[1] or "").split() if plain(w) not in _FILLER)
    after = re.match(rf"\s*(?:of (?:your|his|its) (?:very )?own)?(?:\s*:\s*(.*)|[\s,]*({_CLAUSE}.*))", m[2], re.I)
    said = (after[1] or after[2] or "") if after else ""
    return " ".join(f"{before} {re.split(r',? (?:and|then) (?:then )?(?:make|film|animate|use|show|create|tell)|,? about ', said, flags=re.I)[0]}".split()).strip(" ,;:-")[:200]


def without(text):
    """What a wish is about, without the words about a new style: "bees in a new art style of your own" is about bees. A text that is nothing else is left as it is."""
    phrase = (r"[,;]?\s*(?:\b(?:and|but|always|each|every(?: time)?|all)\s+)?(?:\b(?:in|with|using|use)\s+)?(?:\b(?:an?|the|your|his|its|another|some)\s+)?(?:\b(?:completely|totally|entirely|brand|whole|really|very|own|new|unique|special)[\s-]+)*"
              r"(?:\b(?:art|drawing|visual|animation|picture|painting|film|cartoon|graphic)\s+)*\bstyles?\b(?:\s+of (?:your|his|its) (?:very )?own)?(?:\s+(?:each|every) (?:time|video|film|day|week))?")
    return " ".join(re.sub(rf"{phrase}(?:,?\s+{_CLAUSE}[^.!?\n]*)?", " ", str(text), flags=re.I).split()).strip(" ,;:") if new_one(text) or new_one(f"make it in {text}") else str(text)


def find(text, home=None):
    """The style that somebody names, by its title or another word for it, or None."""
    there = every(home)
    said = re.sub(r"^(in |the |an? )+|( (art|drawing))?( (style|look|version))?$", "", plain(text))
    exact = next((s for s in there if said and said in names(s)), None) or next((s for s in there[len(ALL):] if plain(text) in names(s)), None)
    return exact or max((s for s in there for n in names(s) if re.search(rf"\b{re.escape(n)}\b", said)), default=None,
                        key=lambda s: max(len(n) for n in names(s) if re.search(rf"\b{re.escape(n)}\b", said)))


SLIPS = [(re.compile(r"\b(midevil|mid-?evil|medival|mideval|midieval|medeival|mediaeval|medevil|medievil)\b"), "medieval"), (re.compile(r"\bwater ?colou?r(s|ed)?\b"), "watercolor")]


def wanted(text, home=None):
    """The style that the user asks for in a whole message, or None. A film about paper is no film made of paper."""
    said, found = plain(text), []
    for slip, right in SLIPS:  # As people write it, and as his ears write it down.
        said = slip.sub(right, said)
    lead = r"(?:(?:an?|the|my|your|old|real) )*"
    for style in every(home)[1:]:
        for name in names(style):
            n = re.escape(name)
            if style.get("own") and " " not in name and not re.search(rf"\b{n} (?:art )?(?:style|look|version)\b|\bstyle (?:called |named )?{n}\b", said):
                continue  # He may call a style Night, and then a film that plays in the night is still not in it.
            if (style.get("own") and re.search(rf"\bstyle (?:called |named )?{n}\b", said) or re.search(rf"\b{n} (?:art )?(?:style|look|version|animation|format|theme)\b|\b(?:in|made (?:out )?of|made (?:from|with)|drawn (?:as|like|in|with)|looks? like|style of|styled? (?:like|as)) {lead}{n}\b", said)
                    or re.search(rf"\b(?:make|do|try|draw|film|have) (?:it|this|that|one) (?:again |look |all |more )*{lead}{n}$|\b(?:use|try|pick|choose) {lead}{n}(?: one| book| please)?$|\b(?:make|do|try|use|want|pick|choose) {lead}{n} (?:one|book)\b|^{n}(?: one| please)?$", said)
                    or style["id"] == "manuscript" and re.search(rf"\b{n} (?:short|video|film|clip)\b", said)):  # "A paper video" may be about paper.
                found.append((len(name), style["id"], style))
    if not found and home and HIS.search(said) and (mine := own(home)):  # "In the style that you invented", "in one of your own styles".
        return mine[-1] if LATEST.search(said) and not re.search(r"\bown\b", said) else his_turn(home, mine)
    return max(found, key=lambda f: f[:2])[2] if found else None


def job(style):
    """What the stage has to know, or None for the usual look."""
    if not style or "font" not in style:
        return None
    return {**{k: style[k] for k in ("id", "font", "family")}, "scheme": has_scheme(style), **({"design": style["design"]} if style.get("own") else {})}


def tells(style):
    """Whether animals can act out a story without words in it: its scheme says where they stand and how it paints them."""
    return has_scheme(style) and "tale: {" in (STAGE / f"scheme_{style['id']}.js").read_text(encoding="utf-8")


def has_scheme(style):
    """Whether a style makes its own film: own scenes, people, movement and lettering. The others only paint over the usual one."""
    return bool(style) and (STAGE / f"scheme_{style['id']}.js").is_file()


def seen(home):
    """The styles of the last films, by their id, the newest last."""
    try:
        return [i for i in json.loads((Path(home) / "styles-seen.json").read_text(encoding="utf-8")) if isinstance(i, str)]
    except (OSError, ValueError, TypeError):
        return []


def saw(home, style):
    try:
        (Path(home) / "styles-seen.json").write_text(json.dumps([*seen(home), style["id"]][-120:]), encoding="utf-8")
    except OSError:
        pass  # Then the same one may come twice.


def his_turn(home, mine):
    """Of these, the one that was seen longest ago. One of his own that people liked comes twice as often, and one that they did not like only if there is no other."""
    had = seen(home)
    ago = lambda s: next((n for n, i in enumerate(reversed(had), 1) if i == s["id"]), 1000) * (2 if s.get("own") and s.get("liked") else 1)
    return max([s for s in mine if s.get("liked") is not False] or mine, key=ago)


def habits(home):
    """Whether he may invent a style before a film without being asked, the day of the last new one, and how many seconds that took."""
    try:
        found = json.loads((Path(home) / HABITS).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        found = {}
    usual = {"invent": True, "last": "", "took": 0}
    return {k: found[k] if isinstance(found, dict) and type(found.get(k)) is type(v) else v for k, v in usual.items()}


def set_habits(home, **new):
    draft = (Path(home) / HABITS).with_suffix(".tmp")
    draft.write_text(json.dumps({**habits(home), **new}), encoding="utf-8")
    draft.replace(Path(home) / HABITS)


LATELY, SLOW = 4, 600  # Films without a style of his own after which he feels like a new one, and seconds after which nobody wants to wait for it.


def may_invent(home, waiting=True, today=None):
    """Whether it is time for a new style, although nobody asked for one: at most one a day, and not while the last films had one of his own. waiting: somebody is waiting for this film."""
    how, had = habits(home), seen(home)[-LATELY:]
    return how["invent"] and how["last"] != (today or datetime.date.today()).isoformat() and len(had) == LATELY and not any(i.startswith("own-") for i in had) and not (waiting and how["took"] > SLOW)


def next_one(home, text="", keep=True, tales=False):
    """The style for a film for which nobody asked for one: of those that make a film of their own, and the 3D one, the one that was seen longest ago. tales: only one that can act out a story without words."""
    if re.search(r"\b(3 ?d|studio)\b", str(text), re.I):
        return ALL[0]
    mine = [*filter(has_scheme, ALL), ALL[0]] if not tales else [*filter(tells, ALL)]
    mine.sort(key=lambda s: s["id"] != "manuscript")  # The one that people liked best comes first.
    if not tales and not (seen(home) or [""])[-1].startswith("own-"):  # At most every second film is in one of his own.
        mine += [s for s in own(home) if s["liked"] is not False]
    style = his_turn(home, mine)
    if keep:
        saw(home, style)
    return style


def told_own(home):
    """The same for those that he invented."""
    return "\n".join(f"{s['title']}: {s['note'] or s['idea']}" + {True: " (the user likes it)", False: " (the user does not like it)", None: ""}[s["liked"]] for s in own(home))


def told():
    """All titles with a few words about each, as the user gets to see them."""
    return "\n".join(f"{n}. {s['title']}: {s['note']}" + (" (a whole film of its own)" if has_scheme(s) else "") for n, s in enumerate(ALL, 1))
