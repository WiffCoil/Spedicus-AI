"""Pictures of single things, cut out, for the cartoons and films: props of an animated film, never photos.

One film has one art style. A loaf of bread that looks like a photo, in the hand of a cartoon person, looks clipped in. So
the ready ones in stage/real are his own 3D things and animals, seen from the front (a few are painted). What is not there is
painted from scratch on this computer when the picture model is installed, in the same style, cut out, and kept in the
folder "drawn" of Spedicus's home. The main things of a story are painted anew for every film; see Cartoon.real_thing.

To paint ready ones again: python -m spedicus.agent.realistic LIST.json OUT_FOLDER [name ...]
The list is JSON: {name: {"says": what the picture shows, "back": "blue" or "green"}}.
"""
import base64
import json
import re
import shutil
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

from . import addons, paint

READY = Path(__file__).with_name("stage") / "real"
STAGE = READY.parent
BACKS = {"blue": "pure royal blue", "green": "bright green"}  # Blue that shines onto fur or skin only looks gray, so green is for blue things.
PROMPT = ("A cartoon prop from a cheerful 3D animated family film: {says}. Simple, rounded, slightly exaggerated shapes, large smooth surfaces in clear bright colors, soft even light, "
          "almost no fine texture. Stylized and hand-made, not a photograph and not photorealistic. The complete {name} is centered and fully visible with space around it, "
          "on a perfectly plain solid {back} background, no shadow, no text, nothing else.")
REAL = re.compile(r",? ?(?:like |as )?(?:in )?(?:an? )?(?:very |highly )?\b(?:photo-?realistic(?:ally)?|realistic(?:ally)?|lifelike|real-life|photographic|photo of)\b(?: \w+ sculpture)?", re.I)  # Words that would bring a photo back.
PAINTED = ("cat", "dog", "fox", "rabbit", "horse", "rat", "duck", "bird", "wolf", "mouse", "bear", "pig", "owl")  # Painted in code, by stage/animals.js, which can also give them another face.
COATS = {"black": "black", "grey": "grey", "gray": "grey", "silver": "grey", "white": "white", "polar": "white", "snowy": "white", "brown": "brown", "chestnut": "brown", "golden": "golden", "gold": "golden", "blond": "golden", "yellow": "golden",
         "blue": "blue", "green": "green", "red": "red", "orange": "orange", "ginger": "orange", "pink": "pink"}  # The usual color of each animal has no picture of its own in stage/real/coats.
WISHES = "* wishes of the user"  # In notes.json. No name of a thing has a star.
BLUE = re.compile(r"\b(blue|navy|azure|cyan|teal|turquoise|indigo|violet|purple|sky|water|ocean|sea|jeans|denim)\b")


def plain(name):
    return " ".join(re.findall(r"[a-z0-9'-]+", str(name).lower()))


def _names():
    """{every word for a thing: its picture}. Only what has a picture is in it."""
    found = {file.stem.replace("_", " "): file for file in READY.glob("*.webp")}
    also = json.loads((STAGE / "things.json").read_text(encoding="utf-8"))
    if (READY / "also.json").is_file():
        also = {**also, **json.loads((READY / "also.json").read_text(encoding="utf-8"))}
    for name, others in also.items():
        for other in filter(None, map(str.strip, others.split(";"))):
            if name in found:
                found.setdefault(other, found[name])
    return found


_known = None


def kept(name, home):
    """Where the picture that was painted here for this name is, or will be."""
    return Path(home) / "drawn" / f"{plain(name).replace(' ', '_')[:60]}.webp"


def _notes(home):
    try:
        found = json.loads((Path(home) / "drawn" / "notes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def noted(name, home):
    """The words that worked the last time this was painted here, or that the ready one was painted from."""
    if found := _notes(home).get(plain(name)):
        return found
    ready = find(name, loose=False)
    try:
        return json.loads((READY / "real.json").read_text(encoding="utf-8"))[ready.stem.replace("_", " ")]["says"] if ready else ""
    except (OSError, ValueError, KeyError):
        return ""


def chosen(name, home):
    """The picture of a thing that the user wanted to look like this, or None. It is never painted over."""
    file = find(name, home, loose=False)
    return file if file and file.parent != READY and file.stem.replace("_", " ") in _notes(home).get(WISHES, []) else None


def keep(name, home, picture, words, wished=False):
    """Remember a picture that turned out well, and the words it was painted from. wished: the user asked for this look."""
    file, notes = kept(name, home), _notes(home)
    if wished:
        notes[WISHES] = sorted({*notes.get(WISHES, []), file.stem.replace("_", " ")})
    file.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(picture), file)
    notes[plain(name)] = words
    draft = file.with_name("notes.tmp")
    draft.write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
    draft.replace(file.with_name("notes.json"))
    return file


def says(name, looks, alive):
    """What the picture shows, from the words of a story."""
    more = ", ".join(look.strip() for look in looks.split(",") if look.strip() and plain(look) != plain(name))
    return f"one {name}" + (f" ({more})" if more else "") + (", its whole body, looking at the camera" if alive else "")


def find(name, home=None, loose=True):
    """The picture of a thing by this name, or of the plain thing: a cat for "hungry cat", unless loose is off. None if there is none."""
    global _known
    if _known is None:
        _known = _names()
    name = plain(name)
    if not name:
        return None
    last = name.split()[-1]
    for tried in (name, name.removesuffix("s"), *((last, last.removesuffix("s")) if loose else ())):
        ready = _known.get(tried)
        for same in filter(None, (tried, ready and ready.stem)):  # What was painted here comes first, also under another word for it.
            if home and (own := kept(same.replace("_", " "), home)).is_file():
                return own
        if ready:
            return coat(ready, name)
    return None


def heard(text, home=None):
    """The things in a line that there is a picture of: "the giant mushroom" is, "you match" and "it rings" are not."""
    said, there = re.findall(r"[a-z'-]+", text.lower()), []
    before = {"a", "an", "the", "your", "its", "his", "her", "my", "some", "this", "that", "another", "two", "three", "nine", "ten", "with", "of"}
    n = 0
    while n < len(said):
        for size in (3, 2, 1):
            name = " ".join(said[n:n + size])
            if len(said) < n + size or not find(name, home, loose=False) or said[n + size:n + size + 1] in (["ticket"], ["station"], ["stop"], ["shop"], ["store"], ["song"], ["noise"]):  # A train ticket is no train.
                continue
            if n and (said[n - 1] in before or n > 1 and said[n - 2] in before and not find(said[n - 1], home, loose=False)):
                there.append(plain(name))
                n += size - 1
                break
        n += 1
    return list(dict.fromkeys(there))


def coat(file, words):
    """The same animal in the color of these words, "a small grey cat with a red scarf": the grey one. The picture itself if there is none in that color."""
    file, words = Path(file), " ".join(re.findall(r"[a-z]+|[,;.]", str(words).lower()))
    if file.parent != READY or file.stem not in PAINTED:
        return file
    alike = "|".join([file.stem, *(w.strip() for n in ("things.json", "real/also.json") for w in json.loads((STAGE / n).read_text(encoding="utf-8")).get(file.stem, "").split(";") if w.strip())])
    color = "|".join(COATS)  # What follows it has to be the animal, its fur or nothing: a black hat does not make a black cat.
    said = re.search(rf"(?<!dressed in )(?<!wearing )\b({color})\b(?=(?: (?:and|{color}|old|young|little|small|big|fat|thin|\w+y|\w+ed))*(?: (?:{alike}|fur|coat|feathers)\b| [,;.]|$))", words)
    other = READY / "coats" / f"{file.stem}_{COATS[said[1]] if said else ''}.webp"
    return other if other.is_file() else file


def art(file, lines=False):
    """How the stage wants it. lines: with the thick outline that drawn people have."""
    file = Path(file)
    animal = {"animal": [*file.stem.split("_"), ""][:2]} if file.parent in (READY, READY / "coats") and file.stem.split("_")[0] in PAINTED else {}
    return {"art": f"data:image/webp;base64,{base64.b64encode(file.read_bytes()).decode()}", "real": not lines, **animal}


def cut(box, picture, to, back, look=None):
    """Take the plain background away. Returns how much of the picture is left, 0 to 1."""
    tools = addons.get(box.home, "scenes", box.stopping, box.online, box.tell)
    job = Path(to).with_suffix(".cut.json")
    job.write_text(json.dumps({"do": "cut", "file": str(picture), "to": str(to), "back": back, "look": str(look or "")}), encoding="utf-8")
    try:
        return json.loads(addons.work(tools, "picture", job, stopping=box.stopping))["left"]
    finally:
        job.unlink(missing_ok=True)


def can_paint(box):
    """Whether the picture model is here and has a graphics card. The model is not downloaded for this, and without a card it would take hours."""
    try:
        program = addons.get(box.home, "paint", box.stopping, False)
        addons.get(box.home, "paint-model", box.stopping, False)
        addons.get(box.home, "scenes", box.stopping, box.online, box.tell)  # It cuts the thing out. Without it all the painting would be for nothing.
        return box.card_room() != 0 and bool(paint.devices(program, box.stopping))
    except (addons.AddonError, OSError, IndexError):  # A virus scanner may have taken the program away.
        return False


def make(box, name, says, to, back=None, look=None):
    """Paint one thing and cut it out. Returns whether that worked; look gets a small picture of it on white."""
    back = back or ("green" if BLUE.search(f"{name} {says}".lower()) else "blue")
    picture, work, _ = paint.paint(box, PROMPT.format(name=name, says=" ".join(REAL.sub("", says).split()), back=BACKS[back]), "square")
    try:
        Path(to).parent.mkdir(parents=True, exist_ok=True)
        left = cut(box, picture, to, back, look)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if 0.02 < left < 0.9:  # Otherwise the background was not plain, or nothing is left.
        return True
    Path(to).unlink(missing_ok=True)
    return False


def main(listed, out, *names):
    """For whoever paints the ready ones. Several of these may run at once: they take turns on the graphics card."""
    listed, out = json.loads(Path(listed).read_text(encoding="utf-8")), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    box = SimpleNamespace(home=Path.home() / ".spedicus", stopping=threading.Event(), online=False, tell=lambda text: None, rest=lambda: None, card_room=lambda: None)
    turns = [box.home / "addons" / f"painting{n}.turn" for n in ("", 2, 3)]  # So many fit on a card with 24 GB.
    for name in names or listed:
        thing, tries = listed[name], 0
        while True:
            turn, tries = turns[tries % len(turns)], tries + 1
            try:
                turn.touch(exist_ok=False)
                break
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - turn.stat().st_mtime > 120:  # Whoever had the turn is gone.
                        turn.unlink()
                except OSError:
                    pass
                time.sleep(0.2)
        try:
            file = plain(name).replace(" ", "_")
            fine = make(box, name, thing["says"], out / f"{file}.webp", thing.get("back"), out / f"{file}.look.jpg")
            print(f"{name}: {'done' if fine else 'FAILED, the background could not be taken away'}", flush=True)
        except (addons.AddonError, paint.PaintError) as exc:
            print(f"{name}: FAILED, {exc}", flush=True)
        finally:
            turn.unlink(missing_ok=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
