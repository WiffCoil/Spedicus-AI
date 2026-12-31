"""What Spedicus can see in his own pictures without a model that has eyes, because on many computers the model has none, or sees badly.

    look({"styled": [pictures], "plain": [the same without a style]}, before=None, stage=cartoon.stage)
        -> {"legible": 0..1, "color": 0..1, "calm": 0..1, "like": [[style id, 0..1], ...], "faults": ["face: The eyes can hardly be seen.", ...], "seen": True}

None of the three numbers has an end: what is not broken lies between .5 and 1, and a better try gets more. Below .5 something is wrong, but the faults say it more surely than the numbers do.
stage is what draws and measures: a function (job, folder) such as Cartoon.stage. Without it, or if it fails, nothing is known: "seen" is False
and there are no faults. The pictures should be stills of the drawn stage, because beside each of them lies a still-NUMBER.json that says
where the heads are and how the place and the picture looked before (see critic.js). Other pictures are measured too, only without the faces and the actors.
Two stills with numbers next to each other, such as still-30.jpg and still-33.jpg, are also compared: does the film flicker? They should be
six numbers apart at most. pictures may also have "text": [color of the letters, color of their outline], as "fill" and "line" of a style.
before: what look() said about an earlier try. Then the answer also has "better" (-1..1), "mended" and "new", the keys of the faults that went and came.

Every fault begins with one of these keys:
    face      eyes or mouths cannot be made out
    actors    the people and animals do not stand out from the place behind them
    text      the words of the film cannot be read on this picture
    dark      everything is so dark that hardly anything can be seen
    pale      everything is almost white
    muddy     light and dark are so close together that it all becomes one gray or brown mass, or only one color is left
    busy      so many small marks everywhere that the eye finds no rest
    flicker   two neighboring pictures of the film differ too much where nothing moves
    weak      the style hardly changes the plain picture, so nobody notices that it is one
    copy      it looks almost the same as a style that he already has
    clash     loud colors that fight with each other
The worst comes first. A fault is only told if more than a third of the pictures have it, or one of them very badly: one dark corner is no fault of a style.
"""
import json
import math
import re
import tempfile
from pathlib import Path

from . import addons, styles

PRINTS = Path(__file__).with_name("stage") / "prints.json"  # How the styles look that he has anyway, made by scripts/style_prints.py.
NOTHING = {"legible": .5, "color": .5, "calm": .5, "like": [], "faults": [], "seen": False}
NEAR = 6  # Stills whose numbers are this close are neighbors in the film.
KEYS = ("face", "actors", "text", "dark", "pale", "muddy", "busy", "flicker", "weak", "copy", "clash")


def look(pictures, before=None, stage=None):
    try:
        numbers = measure(pictures, stage) if stage and pictures.get("styled") else None
    except (addons.AddonError, OSError, ValueError, LookupError):  # Whatever is wrong with the browser: a style can be made without being looked at.
        numbers = None
    seen = judge(numbers, pictures.get("text")) if numbers and numbers["pictures"] else {**NOTHING, "like": [], "faults": []}
    return {**seen, **compared(seen, before)} if before else seen


def measure(pictures, stage):
    """The numbers of critic.js. What they are is told there."""
    styled, plain = ([Path(p) for p in pictures.get(kind) or ()] for kind in ("styled", "plain"))
    number = [int(n[-1]) if (n := re.findall(r"\d+", p.stem)) else None for p in styled]
    pairs = [[i, j] for i, a in enumerate(number) for j, b in enumerate(number) if a is not None and b is not None and 0 < b - a <= NEAR and styled[i].parent == styled[j].parent]
    with tempfile.TemporaryDirectory() as out:
        stage({"critic": {"styled": [str(p.resolve()) for p in styled], "plain": [str(p.resolve()) for p in plain], "notes": [note(p, *plain[n:n + 1]) for n, p in enumerate(styled)], "pairs": pairs}}, Path(out))
        return json.loads((Path(out) / "critic.json").read_text(encoding="utf-8"))


def note(*pictures):
    """What the stage wrote down beside the picture, or beside the plain one."""
    for picture in pictures:
        try:
            return json.loads(picture.with_suffix(".json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return None


def ramp(x, low, high):
    """0 at low, 1 at high, and evenly between them."""
    return min(1.0, max(0.0, (x - low) / (high - low)))


def mean(values, otherwise=1.0):
    values = list(values)
    return sum(values) / len(values) if values else otherwise


def finer(value, joy):
    """Above the limit a picture is not simply good: joy (0..1, and never quite 1) says how good. So a better try is seen as better, and what is a fault stays one."""
    return value if value <= .5 else .5 + (value - .5) * (.15 + .85 * joy)


def much(x, enough):
    """0 at nothing, .63 at enough, and always a little more."""
    return 1 - math.exp(-max(0.0, x) / enough)


# ---- one picture ----
# Every one of these gives 0 (cannot be used) to 1 (which nothing reaches), and below .5 it is a fault. The limits come from the 24 painted
# styles that people liked, and from pictures that were ruined on purpose, see tests/test_critic.py.

SIGN, SURE = (2, 6.5), (.2, .55)  # How strong the marks of an eye are, and how much of what is seen there is that eye and not something else.


def seen_part(part):
    return finer(ramp(part["sign"], *SIGN) * ramp(part["sure"], *SURE), part["sure"] * much(part["sign"], 9))


def eyes_and_mouth(one):
    """How well the faces can be read, the eyes more than the mouth. None: there is no face."""
    parts = [(weight, seen_part(face[part])) for face in one.get("faces") or () for part, weight in (("eyes", .6), ("mouth", .4)) if part in face]
    return sum(w * v for w, v in parts) / sum(w for w, _ in parts) if parts else None


def stands_out(one):
    a = one.get("actors")
    return None if not a else finer(ramp(a["middle"], 3, 13) * (1 - .5 * ramp(a["lost"], .4, .8)), much(a["middle"], 20) * (1 - .6 * a["lost"]))


def light(color):
    r, g, b = (int(color[n:n + 2], 16) / 255 for n in (1, 3, 5))
    y = sum(w * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for w, v in ((.2126, r), (.7152, g), (.0722, b)))
    return 116 * y ** (1 / 3) - 16 if y > .008856 else 903.3 * y


def readable(one, text):
    """The letters have an outline. So either the two colors differ, or the letters differ from what is behind them."""
    try:
        fill, line = map(light, text)
    except (TypeError, ValueError, AttributeError):
        fill, line = 100, 0  # White letters with a black line, as in a film without a style.
    behind = sum(share for n, share in enumerate(one["words"]) if abs(n * 10 + 5 - fill) < 25)  # Where the letters would be lost without their line.
    return finer(max(ramp(abs(fill - line), 8, 42), 1 - behind) * (1 - .4 * ramp(one["grain"][2] + one["grain"][1], 14, 24)), much(abs(fill - line), 40) * (1 - .4 * behind) * math.exp(-sum(marks(one)[:3]) / 40))


def span(one):
    return much(one["high"] - one["low"], 35)


def bright(one):
    return finer(ramp(one["high"], 18, 48), span(one))


def rich(one):
    """Not too pale: something in it is dark enough."""
    return finer(1 - ramp(one["low"], 58, 86), span(one))


def clear(one):
    """Light and dark are far enough from each other, and there is more than one color or two."""
    return finer(min(ramp(one["high"] - one["low"], 8, 28), ramp(one["colors"], 0, 6)), span(one) * much(one["colors"], 8))


def marks(one):
    """How much happens at each size. Marks that lie in order count less: a knitted cloth has as many as a snowstorm, and is calm to look at."""
    return [g * (1 - .65 * ramp(one.get("order", 0), .2, .5)) for g in one["grain"]]


def restful(one):
    grain, stand = marks(one), (one.get("actors") or {"middle": 20})["middle"]
    calm, wild = (max(g / limit for g, limit in zip(grain, limits)) for limits in ((6.5, 7, 7.5), (8, 11, 13)))
    return finer(min(1 - ramp(wild, .5, 1.5), 1 - ramp(calm, .7, 1.3) * ramp(26 - stand, 4, 10)), math.exp(-sum(grain[:4]) / 25))


def peaceful(one):
    """Colors that go together: not too many loud ones of different kinds, and none that tremble where they meet. Many steps between them, as in stained glass, bring them together. But a picture shall have colors."""
    return finer(min(1 - ramp(one["shrill"], .001, .006), 1 - ramp(one["gaudy"], .06, .28) * ramp(one["spread"], 24, 38) * ramp(28 - one["colors"], 0, 14)), much(one["spread"], 12) * math.exp(-one["gaudy"] - 200 * one["shrill"]))


def noticed(one):
    return None if "change" not in one else finer(ramp(max(one["change"], .7 * one["change_fine"]), 1, 7), much(one["change_fine"], 12))


def steady(pair):
    return finer(min(1 - ramp(pair["change"], 4, 11), 1 - ramp(pair["light"], 1.8, 5), 1 - ramp(pair["much"], .12, .42)), math.exp(-pair["change"] / 6))


# ---- all of them ----

def judge(numbers, text=None):
    """Scores and sentences from the numbers."""
    pictures, pairs = numbers["pictures"], [p for p in numbers.get("pairs") or () if p]
    seen = {"face": [eyes_and_mouth(p) for p in pictures], "actors": [stands_out(p) for p in pictures], "text": [readable(p, text) for p in pictures], "dark": [bright(p) for p in pictures], "pale": [rich(p) for p in pictures],
            "muddy": [clear(p) for p in pictures], "busy": [restful(p) for p in pictures], "clash": [peaceful(p) for p in pictures], "weak": [noticed(p) for p in pictures],
            "flicker": [steady(p) for p in pairs]}
    seen = {key: [v for v in values if v is not None] for key, values in seen.items()}
    bad = {key: [v for v in values if v < .5] for key, values in seen.items()}
    faults = {key: mean(bad[key]) for key, values in seen.items() if len(bad[key]) * 3 > len(values) or mean(values) < .5}
    if "dark" in faults or "pale" in faults:  # What is black is not muddy as well.
        faults.pop("muddy", None)
    near = like(pictures)
    if near and near[0][1] >= COPY and "weak" not in faults:
        faults["copy"] = 1 - near[0][1]
    good = {key: mean(values) for key, values in seen.items()}
    return {"legible": round(.45 * good["face"] + .35 * good["actors"] + .2 * good["text"], 3), "color": round(weakest(good[k] for k in ("dark", "pale", "muddy", "clash", "weak")), 3),
            "calm": round(weakest(good[k] for k in ("busy", "flicker") if seen[k]), 3), "like": near[:5], "faults": [f"{key}: {sentence(key, pictures, near)}" for key in sorted(faults, key=lambda k: (faults[k], KEYS.index(k)))], "seen": True}


def weakest(values):
    """The worst counts most, but whatever gets better helps."""
    values = list(values)
    return .7 * min(values) + .3 * mean(values)


def sentence(key, pictures, near):
    if key == "face":
        worst = {part: mean(seen_part(f[part]) for p in pictures for f in p.get("faces") or () if part in f) for part in ("eyes", "mouth")}
        return "The eyes and mouths can hardly be seen." if max(worst.values()) < .5 else "The eyes can hardly be seen." if worst["eyes"] < worst["mouth"] else "The mouths can hardly be seen."
    if key == "muddy" and mean(p["high"] - p["low"] for p in pictures) < 5:
        return "Almost everything has the same color."
    if key == "clash":
        return "Colors that are equally light and loud meet each other, and tremble." if mean(p["shrill"] for p in pictures) > .003 else "Too many loud colors fight with each other."
    if key == "copy":
        return f"It looks almost the same as the style {title(near[0][0])}."
    return {"actors": "The people do not stand out from the place behind them.", "text": "The words of the film can hardly be read on it.", "dark": "It is so dark that hardly anything can be seen.", "pale": "It is so pale that hardly anything can be seen.",
            "muddy": "Light and dark are too close together, and it all becomes one mass.", "busy": "There are so many small marks that the eye finds no rest.", "flicker": "It flickers from one picture to the next.",
            "weak": "The style can hardly be noticed."}[key]


def title(style):
    return next((s["title"] for s in styles.ALL if s["id"] == style), style)


# ---- which style it is like ----

COPY = .88  # So near are only two pairs of the painted styles: paper and clay, tiny house and balloons.


def fingerprint(pictures):
    """How a style looks, whatever is in the picture: its light and colors, its lines, how much happens at each size, and which way its marks run, as far as possible compared with the plain picture."""
    rows = []
    for one in pictures:
        was = one.get("plain")
        if not was:
            continue
        log = [math.log(g + .15) for g in one["grain"]]
        rows.append([one["light"] / 10, one["low"] / 10, one["high"] / 10, one["chroma"] / 10, one["a"] / 10, one["b"] / 10, one["spread"] / 10, (one["light"] - was["light"]) / 10, (one["high"] - was["high"]) / 10, (one["chroma"] - was["chroma"]) / 10,
                     (one["a"] - was["a"]) / 10, (one["b"] - was["b"]) / 10, *(v * 3 for v in one["same"]), min(one["change"], 40) / 10, one["change_fine"] / 10 - one["change"] / 10, *log, *(g - math.log(p + .15) for g, p in zip(log, was["grain"])),
                     *((g - p) * 10 for g, p in zip(one["ways"], was["ways"])), *(v * 20 for v in one["lines"]), *((v - p) * 20 for v, p in zip(one["lines"], was["lines"])), one.get("order", 0) * 5])
    return [round(mean(column), 3) for column in zip(*rows)]


def library():
    try:
        return json.loads(PRINTS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"spread": [], "styles": {}}


def like(pictures, known=None):
    """[[style id, 0..1], ...], the nearest first. 1 = one cannot tell them apart."""
    mine, known = fingerprint(pictures), known or library()
    if not mine or len(mine) != len(known["spread"]):
        return []
    near = {style: math.sqrt(mean(((a - b) / s) ** 2 for a, b, s in zip(mine, print_, known["spread"]))) for style, print_ in known["styles"].items()}
    return [[style, round(math.exp(-(far / REACH) ** 2), 3)] for style, far in sorted(near.items(), key=lambda n: n[1])]


REACH = 3.0


def compared(seen, before):
    now, then = ({f.split(":")[0] for f in s.get("faults", ())} for s in (seen, before))
    if not seen["seen"] or not before.get("seen"):
        return {"better": 0.0, "mended": [], "new": []}
    gain = mean(seen[k] - before[k] for k in ("legible", "color", "calm")) + .2 * (len(then) - len(now))
    return {"better": round(max(-1.0, min(1.0, gain)), 3), "mended": sorted(then - now, key=KEYS.index), "new": sorted(now - then, key=KEYS.index)}
