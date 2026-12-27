"""The art styles that Spedicus knows, each with a title of its own, so that nobody gets them mixed up.

stage/styles.json lists them, stage/looks.js draws them, stage/fonts has the lettering of each, and stage/styles.jpg shows
them all. One film has one style, for the people, the things and the places. A new style gets a new title and a line in the
list, also when somebody else adds it.
"""
import json
import re
from pathlib import Path

STAGE = Path(__file__).with_name("stage")
SHEET, FONTS = STAGE / "styles.jpg", STAGE / "fonts"
ALL = json.loads((STAGE / "styles.json").read_text(encoding="utf-8"))
RULE = ("An art style is a scheme, not a filter: it has its own scenes, people, movement and way to go on. One video has one art style. People, animals, things and places all look as if the same hand had drawn them. "
        "Never put a photo or a photo-like thing into a drawn scene: draw it new, in the style of that video.")


def plain(text):
    return " ".join(re.findall(r"[\w'-]+", str(text).lower()))


def names(style):
    return [plain(style["title"]), *map(plain, style["words"].split(";"))]


def find(text):
    """The style that somebody names, by its title or another word for it, or None."""
    said = re.sub(r"^(in |the |an? )+|( (art|drawing))?( (style|look|version))?$", "", plain(text))
    exact = next((s for s in ALL if said and said in names(s)), None)
    return exact or max((s for s in ALL for n in names(s) if re.search(rf"\b{re.escape(n)}\b", said)), default=None,
                        key=lambda s: max(len(n) for n in names(s) if re.search(rf"\b{re.escape(n)}\b", said)))


def wanted(text):
    """The style that the user asks for in a whole message, or None. A film about paper is no film made of paper."""
    said, found = plain(text), []
    for style in ALL[1:]:
        for name in names(style):
            n = re.escape(name)
            if re.search(rf"\b{n} (art )?(style|look|version|animation)\b|\b(in|made (out )?of|made (from|with)|drawn (as|like|in|with)|looks? like|style of|styled? (like|as)) "
                         rf"((an?|the|my|your|old|real) )*{n}\b", said):
                found.append((len(name), style["id"], style))
    return max(found, key=lambda f: f[:2])[2] if found else None


def job(style):
    """What the stage has to know, or None for the usual look."""
    if not style or "font" not in style:
        return None
    return {**{k: style[k] for k in ("id", "font", "family")}, "scheme": has_scheme(style)}


def has_scheme(style):
    """Whether a style makes its own film: own scenes, people, movement and lettering. The others only paint over the usual one."""
    return bool(style) and (STAGE / f"scheme_{style['id']}.js").is_file()


def told():
    """All titles with a few words about each, as the user gets to see them."""
    return "\n".join(f"{n}. {s['title']}: {s['note']}" + (" (a whole film of its own)" if has_scheme(s) else "") for n, s in enumerate(ALL, 1))
