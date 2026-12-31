"""How Spedicus works out an art style of his own: an idea, rough tries, a look at them, what is wrong, a change, and only what got better is kept.

The model is small. It fills in short forms and looks at pictures with narrow questions, and code turns its words into a design with the table in materials.py. Where it says nothing usable
the dice go on, and where it has no eyes the measurements of critic.py decide. The design is the one that studio.js paints. Every step is written down in a sketchbook that the owner can read.
"""
import datetime
import functools
import json
import math
import random
import re
import shutil
import tempfile
import threading
import time
from pathlib import Path

from . import addons, materials, savefile, styles
from .cartoon import form, rows

CHOICES = {
    "surface": ["plain", "paper", "canvas", "linen", "wood", "parchment", "stone", "metal", "board", "night"],
    "mark": ["flat", "wash", "strokes", "hatch", "dots", "tiles", "threads", "scales", "spray", "scraps", "rings", "bricks"],
    "line": ["none", "ink", "chalk", "cut", "seam", "double", "glow", "gold"],
    "light": ["flat", "steps", "soft", "relief", "glow", "halo"],
    "form": ["true", "round", "angular", "wavy", "tall", "wide", "paperdoll"],
    "motion": ["smooth", "twos", "threes", "stopmotion", "swing", "jitter"],
    "change": ["cut", "wipe", "fade", "page", "curtain", "iris", "tear", "drip"],
    "border": ["none", "thin", "thick", "deckle", "vine", "stitched", "film", "arch"]}
DEFAULT = {"surface": "paper", "ground": "#f3ead6", "palette": ["#1f2540", "#8a4a3c", "#d99a4e", "#f6ecd2"], "hold_to": .6, "mark": "flat", "size": .4, "turn": .3, "line": "ink", "line_color": "#1f2540", "weight": .4,
           "light": "soft", "depth": .4, "form": "true", "bend": .2, "motion": "smooth", "change": "cut", "border": "none", "wear": .2}
NUMBERS = [k for k, v in DEFAULT.items() if isinstance(v, float)]
PATIENCE = 600  # Seconds. After that he stops trying and keeps the best that he has.
ROUNDS, ROUGH = 3, 4
NEAR = .24  # Designs that are closer than this look like the same style. Between two of the 27 it is seldom less.
ROLE = "You are an artist who works out a new art style for animated films. You think of real things: what they are made of, their colors, their edges, the light on them. Answer in plain, short words."

# The 27 in the same words, as near as they come, so that he can tell whether something is new. Fields that are not named are those of DEFAULT.
KNOWN = {i: dict(zip(("surface", "ground", "palette", "hold_to", "mark", "size", "line", "light", "form", "motion", "border"), row)) for i, row in {
    "studio": ("plain", "#dfe6ee", ["#2b3550", "#c8644a", "#e8b04a", "#f6efe2"], .0, "flat", .1, "none", "relief", "round", "smooth", "none"),
    "paper": ("paper", "#fdf8ec", ["#1d3a45", "#c2553f", "#e2b04f", "#fdf8ec"], .3, "flat", .3, "cut", "soft", "true", "threes", "none"),
    "clay": ("plain", "#f2dcc0", ["#8c3b2a", "#d9824f", "#efc37a", "#fff7ea"], .1, "rings", .4, "none", "relief", "round", "stopmotion", "none"),
    "chalkboard": ("board", "#24483a", ["#24483a", "#c9d4c0", "#f4f1e4"], .7, "strokes", .4, "chalk", "flat", "true", "threes", "none"),
    "blueprint": ("board", "#123f86", ["#0a2a6a", "#123f86", "#73bfff", "#ffffff"], .95, "hatch", .3, "chalk", "flat", "true", "smooth", "thin"),
    "watercolor": ("paper", "#fbf6ea", ["#4a2418", "#6d8fb5", "#e0a37e", "#fdf9ee"], .2, "wash", .7, "none", "soft", "true", "threes", "deckle"),
    "woodblock": ("parchment", "#f4e4c4", ["#1c294f", "#4a789c", "#cc8045", "#f6ecd4"], 1., "flat", .4, "ink", "steps", "true", "threes", "none"),
    "pixel": ("plain", "#24104a", ["#24104a", "#d0386a", "#3fb6d8", "#fff27a"], .4, "tiles", .3, "cut", "steps", "angular", "threes", "none"),
    "noir": ("paper", "#0a0a0c", ["#0a0a0c", "#d6121a", "#f2eee0"], 1., "dots", .3, "ink", "steps", "true", "smooth", "none"),
    "rubber": ("plain", "#e8e0c8", ["#15120f", "#7d776a", "#fbf7ea"], 1., "spray", .1, "ink", "steps", "round", "threes", "film"),
    "glass": ("night", "#14121c", ["#14121c", "#a3242e", "#2a56a8", "#e8b23a", "#fff6cf"], .3, "tiles", .7, "cut", "glow", "true", "smooth", "arch"),
    "neon": ("night", "#160b1c", ["#160b1c", "#ff339e", "#26d9ff", "#ffcc40"], .7, "bricks", .4, "glow", "halo", "true", "smooth", "none"),
    "manuscript": ("parchment", "#edd9ab", ["#3d2b1f", "#ae3624", "#304f80", "#d19933", "#f2e2ba"], .8, "wash", .2, "ink", "flat", "paperdoll", "stopmotion", "vine"),
    "stitch": ("linen", "#e6d6ba", ["#8c2340", "#4d7a5a", "#d9a441", "#f1e8d6"], .2, "threads", .4, "seam", "relief", "true", "stopmotion", "stitched"),
    "crayon": ("paper", "#fffdf4", ["#3a3a8c", "#d62f6b", "#f0b429", "#fffdf4"], .3, "strokes", .6, "chalk", "flat", "wavy", "threes", "none"),
    "poster": ("plain", "#ffe3a6", ["#1c1446", "#c44a3a", "#ef9a4a", "#ffe3a6"], .9, "flat", .8, "none", "steps", "true", "smooth", "thick"),
    "shadow": ("canvas", "#f0a23c", ["#2a0f04", "#a14a12", "#f0a23c", "#ffe9a8"], 1., "flat", .3, "none", "halo", "paperdoll", "swing", "none"),
    "xray": ("night", "#04101c", ["#04101c", "#0a2a45", "#6fc6f0", "#dff4ff"], 1., "wash", .2, "glow", "glow", "true", "smooth", "none"),
    "line": ("paper", "#f4efe6", ["#22202a", "#c2453a", "#f4efe6"], .95, "flat", .1, "ink", "flat", "true", "smooth", "none"),
    "blocks": ("plain", "#dfe3ea", ["#33363d", "#d0332b", "#2f6fc0", "#f2c22e", "#ffffff"], .5, "tiles", .6, "cut", "relief", "angular", "stopmotion", "none"),
    "folded": ("paper", "#fff6e6", ["#1c3b57", "#d8674a", "#f0b661", "#fff6e6"], .2, "flat", .5, "none", "steps", "angular", "stopmotion", "none"),
    "dollhouse": ("wood", "#ffe9da", ["#5b3526", "#c97b5a", "#e8b48c", "#ffe9da"], .1, "flat", .2, "none", "soft", "wide", "smooth", "none"),
    "balloon": ("plain", "#ffd6e6", ["#d8297f", "#3aa8e0", "#ffd23a", "#ffffff"], .1, "flat", .1, "none", "glow", "round", "swing", "none"),
    "felt": ("linen", "#fdf3dc", ["#3f5b46", "#c25f4a", "#e4b45a", "#fdf3dc"], .1, "threads", .2, "seam", "soft", "round", "stopmotion", "none"),
    "toon": ("plain", "#bfe3f2", ["#141218", "#e23b2e", "#2f7fd8", "#ffd23a", "#ffffff"], .2, "flat", .2, "ink", "steps", "true", "twos", "none"),
    "film": ("canvas", "#cfe0d6", ["#2c3140", "#b5654a", "#e0b070", "#f6ecd8"], .0, "strokes", .2, "none", "soft", "true", "smooth", "none"),
    "super": ("plain", "#bfeaff", ["#141218", "#e8432e", "#62c455", "#ffd83b"], .0, "flat", .1, "ink", "flat", "round", "smooth", "none")}.items()}


# Colors. In numbers that go by what the eye sees: how light, and two for the color itself.

@functools.lru_cache(4096)
def lab(tone):
    r, g, b = (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (int(tone[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    l, m, s = (.4122 * r + .5363 * g + .0515 * b) ** (1 / 3), (.2119 * r + .6807 * g + .1074 * b) ** (1 / 3), (.0883 * r + .2817 * g + .63 * b) ** (1 / 3)
    return .2105 * l + .7936 * m - .0041 * s, 1.978 * l - 2.4286 * m + .4506 * s, .0259 * l + .7828 * m - .8087 * s


def color(light, chroma, hue):
    """"#rrggbb" for how light (0..1), how strong (0 to about .25) and which color (0..1, red is .08). What no screen can show gets paler."""
    light = min(.99, max(.02, light))
    while True:
        a, b = chroma * math.cos(hue * math.tau), chroma * math.sin(hue * math.tau)
        l, m, s = (light + .3963 * a + .2158 * b) ** 3, (light - .1056 * a - .0639 * b) ** 3, (light - .0895 * a - 1.2914 * b) ** 3
        rgb = 4.0767 * l - 3.3077 * m + .231 * s, -1.2684 * l + 2.6098 * m - .3413 * s, -.0042 * l - .7034 * m + 1.7076 * s
        if chroma < .002 or all(-.002 <= v <= 1.002 for v in rgb):
            return "#" + "".join(f"{round(255 * (12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)):02x}" for v in (min(1., max(0., v)) for v in rgb))
        chroma *= .92


def polar(tone):
    light, a, b = lab(tone)
    return light, math.hypot(a, b), math.atan2(b, a) / math.tau % 1


def shift(tone, light=0., chroma=1., hue=0.):
    l, c, h = polar(tone)
    return color(l + light, c * chroma, (h + hue) % 1)


def gap(a, b):
    return math.dist(lab(a), lab(b))


def named(tone):
    return min(materials.COLORS, key=lambda n: gap(materials.COLORS[n], tone))


def tones(text):
    """The colors that somebody names, such as "pale mustard yellow" or "#c08030", the darkest or lightest as they say it."""
    out, light, chroma = [], 0., 1.
    for word in re.findall(r"#[0-9a-f]{6}\b|[a-z]+", str(text).lower()):
        name = word if word in materials.COLORS else next((w for w in (word.removesuffix("ish"), word.removesuffix("y"), re.sub(r"(.)\1ish$", r"\1", word)) if w in materials.COLORS), "")
        if word[0] == "#" or name:
            tone = word if word[0] == "#" else materials.COLORS[name]
            out.append(shift(tone, light, chroma) if light or chroma != 1 else tone)
            light, chroma = 0., 1.
        else:
            light, chroma = light + materials.TINTS.get(word, 0.), chroma * materials.DULL.get(word, 1.)
    return out


# Designs

def defaults(design):
    """A design with exactly the fields that it has to have, whatever it was before."""
    given, out = design if isinstance(design, dict) else {}, {}
    for key, usual in DEFAULT.items():
        value = given.get(key)
        if key in CHOICES:
            value = value if isinstance(value, str) and value in CHOICES[key] else usual
        elif key == "palette":
            value = sorted(dict.fromkeys(c for v in (value if isinstance(value, (list, tuple)) else ()) if (c := _hex(v))), key=lambda c: (lab(c)[0], c))
            if len(value) > 7:
                value = [value[round(n * (len(value) - 1) / 6)] for n in range(7)]
            for spare in (*usual[:1], *usual[:0:-1]):  # A dark one and a light one are missed first.
                if value and len(value) < 3 and spare not in value:
                    value = sorted([*value, spare], key=lambda c: (lab(c)[0], c))
            value = value or [*usual]
        elif isinstance(usual, str):
            value = _hex(value) or usual
        else:
            value = round(min(1., max(0., float(value))), 3) if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else usual
        out[key] = value
    return out


def _hex(value):
    value = value.strip().lower() if isinstance(value, str) else ""
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        value = "#" + "".join(2 * c for c in value[1:])
    return value if re.fullmatch(r"#[0-9a-f]{6}", value) else ""


KIN = [{"dots", "spray"}, {"tiles", "bricks", "scales"}, {"strokes", "hatch"}, {"wash", "flat"}, {"ink", "cut", "double"}, {"glow", "halo"}, {"flat", "steps"}, {"seam", "chalk"}, {"paper", "parchment"}, {"canvas", "linen"}, {"board", "night"}, {"twos", "threes", "stopmotion"}, {"round", "wavy"}]
WEIGHTS = {"mark": .2, "surface": .06, "line": .1, "light": .08, "form": .06, "motion": .04, "change": .02, "border": .05}


def apart(a, b):
    """0..1, how different two designs look. What one sees first counts most: the colors, then the marks."""
    far = sum(w * (0 if a[k] == b[k] else .55 if any({a[k], b[k]} <= kin for kin in KIN) else 1) for k, w in WEIGHTS.items())
    one, two = ([min(gap(c, d) for d in y["palette"]) for c in x["palette"]] for x, y in ((a, b), (b, a)))
    colors = min(1., (sum(one) / len(one) + sum(two) / len(two)) / .3) * (.35 + .65 * max(a["hold_to"], b["hold_to"]))  # Colors that nothing is painted with do not count for much.
    return far + .2 * colors + .11 * min(1., gap(a["ground"], b["ground"]) / .45) + .04 * abs(a["size"] - b["size"]) + .04 * abs(a["hold_to"] - b["hold_to"])


def readable(design):
    """The same design without what never works: a palette without dark or light, a line that nobody sees, marks so large and wild that a face is lost in them."""
    d = defaults(design)
    palette = d["palette"]
    (low, c0, h0), (high, c1, h1) = polar(palette[0]), polar(palette[-1])
    if low > .36:
        palette = [color(.27, min(c0, .07), h0), *palette]
    if high < .82:
        warm = any(c > .05 and h < .3 for _, c, h in map(polar, palette))  # Skin takes the lightest color. If there is anything warm in the palette, nobody has to look like a ghost.
        palette = [*palette, color(.92, min(max(c1, .035), .05), .22 if warm else h1)]
    if len(palette) > 7:
        palette = [palette[0], *palette[2:]][:6] + palette[-1:]
    ground = polar(d["ground"])[0]
    if .42 < ground < .6:  # Neither light nor dark: nothing stands out from it.
        d["ground"] = shift(d["ground"], .7 - ground)
    if d["surface"] in ("night", "board") and lab(d["ground"])[0] > .42:
        d["ground"] = color(.25, min(.08, polar(d["ground"])[1]), polar(d["ground"])[2])
    d = defaults({**d, "palette": palette})
    if abs(lab(d["line_color"])[0] - lab(d["ground"])[0]) < .4:
        d["line_color"] = d["palette"][-1] if lab(d["ground"])[0] < .5 else d["palette"][0]
    if d["line"] != "none":
        d["weight"] = max(.18, d["weight"])
    elif d["light"] == "flat" and d["mark"] in ("spray", "dots", "wash", "scraps"):
        d["light"] = "soft"  # Something has to tell a hand from the wall behind it.
    if d["mark"] not in ("flat", "wash"):
        d["size"] = min(d["size"], .75 if d["turn"] < .6 else .6)
    d["wear"], d["bend"] = min(d["wear"], .85), min(d["bend"], .7)
    return d


def _harmony(dice, night):
    """Colors that go together, by the wheel: near ones with one from the other side, two opposite ones, or earth and one bright one."""
    hue, strong, kind = dice.random(), dice.uniform(.06, .17), dice.choice(["near", "near", "two", "three", "earth", "one"])
    hues = {"near": [hue, hue + .07, hue - .07, hue + .5], "two": [hue, hue, hue + .45, hue + .5], "three": [hue, hue + .33, hue + .66, hue], "earth": [.13, .17, .2, hue], "one": [hue, hue + .02, hue, hue + .03]}[kind]
    dice.shuffle(hues)
    if kind == "earth":
        strong = .07
    between = [color(l + dice.uniform(-.04, .04), strong * dice.uniform(.7, 1.2), h % 1) for l, h in zip((.42, .56, .68, .79), hues)][:dice.randint(2, 4)]
    return [color(dice.uniform(.16, .27), .04, (hue if night else hues[0]) % 1), *between, color(dice.uniform(.9, .96), .03, hues[-1] % 1)]


def _throw(dice, key, taste=None):
    """One of the choices. What the owner liked comes more often, what they disliked more seldom, and one throw in four does not care."""
    liked = (taste or {}).get(key, {}) if dice.random() > .25 else {}
    return dice.choices(CHOICES[key], [liked.get(c, 1.) for c in CHOICES[key]])[0]


def mix(dice, near=None, taste=None):
    """A design by dice: something altogether new, or with `near` a relative of that one, which keeps its colors by and large."""
    if near is None:
        night = dice.random() < .35 * (taste or {}).get("night", 1.)
        d = {key: _throw(dice, key, taste) for key in CHOICES}
        palette = _harmony(dice, night)
        if d["surface"] in ("night", "board"):
            night = True
        lightest, shade = polar(palette[-1]), dice.uniform(.82, .95)
        d.update(palette=palette, ground=palette[0] if night else color(shade, lightest[1] * dice.uniform(.6, 1.6), lightest[2]), hold_to=dice.choice([.35, .6, .8, .95, 1.]), line_color=dice.choice(palette[:2]) if not night else palette[-1],
                 size=dice.uniform(.15, .75), turn=dice.random() ** 1.4, weight=dice.uniform(.2, .85), depth=dice.uniform(.3, .95), bend=dice.uniform(.1, .6), wear=dice.random() ** 2)
        return readable(d)
    d = defaults(near)
    for key in dice.sample(["mark", "mark", "line", "light", "form", "surface", "border", "motion"], 4):
        d[key] = _throw(dice, key, taste)
    for key in NUMBERS:
        d[key] += dice.gauss(0, .16)
    turn, light = dice.gauss(0, .04), dice.gauss(0, .03)
    d["palette"], d["ground"] = [shift(c, light, 1., turn) for c in d["palette"]], shift(d["ground"], light, 1., turn)
    if dice.random() < .4:  # One color from the other side of the wheel wakes the others up.
        at = dice.randrange(1, len(d["palette"]) - 1)
        l, c, h = polar(d["palette"][at])
        d["palette"][at] = color(l, max(.11, c), (h + .5) % 1)
    return readable(d)


def drawn_from(texts, dice, colors=()):
    """A design out of words. texts: [(text, how much it counts)]. What the table does not know at all is left to the dice, always the same for the same words."""
    votes, numbers, found, ground, night, last = {}, {}, [], "", 0., None
    for text, counts in texts:
        first = re.split(r"\b(?:with|and|of|from|in|at|on|under|after|by)\b", str(text).lower())[0]
        stuff = re.findall(r"\b(?:made (?:up )?(?:of|from)|out of|(?:sewn|knitted|built|carved|cut|woven|laid) (?:from|of|out of)) ((?:[\w'-]+ ?){1,3})", str(text).lower())
        heads = {h[-1][0] for t in (first, *stuff) if (h := materials.hits(t))}  # What it is, and what it is made of.
        for n, hit in enumerate(materials.hits(text)):
            word, tone, does = hit
            power = counts * (1 + .1 * n) * (1.6 if word in heads else 1) * (1.8 if len(does) < 5 else 1)  # Old bus tickets are tickets first of all. A word that says only one thing, such as torn, means just that.
            found += [(power, tone)] if tone else []
            night += power * (1 if does.get("night") else -1 if does.get("day") else 0)
            if does.get("ground") and (not last or power > last):
                ground, last = materials.COLORS[does["ground"]], power
            for key, value in does.items():
                if key in CHOICES or key in ("font", "line_color"):
                    votes.setdefault(key, {})[value] = votes.get(key, {}).get(value, 0) + power * (.25 if value == "none" else 1)  # Gold on velvet is a gold line, though velvet has none.
                elif key in NUMBERS:
                    numbers.setdefault(key, []).append((power, value))
    known = bool(votes)
    if not known:  # Words that nobody taught him still give him one certain design, and not another one each time.
        dice = random.Random(" ".join(str(t) for t, _ in texts))
    d = mix(dice)
    d.update({k: max(v, key=v.get) for k, v in votes.items() if k in CHOICES})
    d.update({k: sum(p * v for p, v in seen) / sum(p for p, _ in seen) for k, seen in numbers.items()})
    if known:
        for key, usual in (("turn", .25), ("bend", .15), ("wear", .15), ("hold_to", .75), ("depth", .5), ("weight", .4), ("size", .4)):
            if key not in numbers:
                d[key] = usual + dice.uniform(-.1, .1)
        for key, usual in (("form", "true"), ("motion", "smooth"), ("border", "none"), ("surface", "paper"), ("light", "soft")):  # Dice where nothing is known, but nothing loud.
            if key not in votes:
                d[key] = usual
    found.sort(key=lambda f: -f[0])
    wished, palette = [*(tones(texts[0][0])[:3] if texts else ()), *colors], []  # A color that the wish names comes first.
    offered = [t for pair in zip([*wished, *[None] * 12], _in_turn([found[0][1][::2], found[0][1][1::2], *(f[1] for f in found[1:])] if found else []) + [None] * 12) for t in pair if t]
    for tone in offered:
        if len(palette) < 6 and all(gap(tone, p) > .075 for p in palette):
            palette.append(tone)
    if len(palette) >= 2:
        d["palette"] = palette
        d = readable(d)
        dark, light = d["palette"][0], d["palette"][-1]
        d["line_color"] = materials.COLORS[max(votes["line_color"], key=votes["line_color"].get)] if votes.get("line_color") else dark
        d["ground"] = (dark if lab(dark)[0] < .32 else shift(dark, .25 - lab(dark)[0])) if night > .3 else ground or color(max(.84, lab(light)[0] - .03), min(.06, polar(light)[1]), polar(light)[2])
    if night <= .3 and d["surface"] == "night":
        d["surface"] = "plain"
    return readable(d), max(votes["font"], key=votes["font"].get) if votes.get("font") else ""


def _in_turn(lists):
    """The first of each, then the second of each."""
    return [l[n] for n in range(max(map(len, lists), default=0)) for l in lists if n < len(l)]


WORDS_FOR = {"mark": {"flat": "calm areas of color", "wash": "washed color that runs", "strokes": "brush strokes", "hatch": "fine hatching", "dots": "printed dots", "tiles": "small tiles", "threads": "threads", "scales": "scales", "spray": "speckles", "scraps": "torn scraps", "rings": "rings", "bricks": "bricks"},
             "line": {"none": "no outlines", "ink": "ink lines", "chalk": "chalky lines", "cut": "cut edges", "seam": "seams", "double": "double lines", "glow": "glowing lines", "gold": "gold lines"},
             "light": {"flat": "no shadows", "steps": "hard shadows", "soft": "soft light", "relief": "raised like a relief", "glow": "a glow from inside", "halo": "a halo of light"},
             "surface": {"plain": "a plain ground", "paper": "paper", "canvas": "canvas", "linen": "linen", "wood": "wood", "parchment": "parchment", "stone": "stone", "metal": "metal", "board": "a dark board", "night": "the dark"},
             "form": {"true": "", "round": "round shapes", "angular": "shapes with corners", "wavy": "wavy shapes", "tall": "tall, thin shapes", "wide": "wide, heavy shapes", "paperdoll": "figures with joints like paper dolls"}}


def told(d):
    """A design in one plain sentence, which is always true."""
    say, colors = WORDS_FOR, [*dict.fromkeys(named(c) for c in d["palette"])]
    return f"{say['mark'][d['mark']]} on {say['surface'][d['surface']]}, {say['line'][d['line']]}, {say['light'][d['light']]}{', ' + say['form'][d['form']] if say['form'][d['form']] else ''}, in {', '.join(colors[:-1])} and {colors[-1]}"


# What is wrong, and what helps against it. Each: words for the sketchbook, and the fields that change. What changes nothing any more is left out.

def _by(d, **much):
    return {k: d[k] + v for k, v in much.items()}


def _contrast(d):
    return {"palette": [shift(c, .06 * (2 * n / (len(d["palette"]) - 1) - 1)) for n, c in enumerate(d["palette"])]}


_LINE = "drew a clear line around everything", lambda d: {"line": "ink" if d["line"] == "none" else d["line"], "weight": max(.55, d["weight"] + .2)}
_FINE = "made the marks finer, so that faces stay whole", lambda d: _by(d, size=-.25, turn=-.2)
_OWN = "let the things keep more of their own colors", lambda d: _by(d, hold_to=-.3)
_APART = "set light and dark further apart", _contrast
_CALM = "put calm areas in the place of the marks", lambda d: {"mark": "flat"}
_NEW = "took wear and bending back", lambda d: _by(d, wear=-.35, bend=-.25)
_DEEP = "made the light and the shadows stronger", lambda d: _by(d, depth=.3)
_STRONG = "made the colors stronger", lambda d: {"palette": [shift(c, 0., 1.4) for c in d["palette"]]}
CURES = {
    "face": [_FINE, _NEW, _OWN, _APART, _CALM], "actors": [_LINE, _APART, _OWN, _FINE, _CALM], "text": [_FINE, _APART, _NEW], "muddy": [_APART, _DEEP, _OWN, ("took a lighter ground", lambda d: {"ground": shift(d["ground"], .12)})],
    "dark": [("made all colors lighter", lambda d: {"palette": [shift(c, .08) for c in d["palette"]]}), ("took a lighter ground", lambda d: {"ground": shift(d["ground"], .5 if lab(d["ground"])[0] < .4 else .08), "surface": "canvas" if d["surface"] in ("night", "board") else d["surface"]}), ("took some of the shadows away", lambda d: _by(d, depth=-.3))],
    "pale": [("made the colors stronger and darker", lambda d: {"palette": [shift(c, -.04, 1.35) for c in d["palette"]]}), _APART, _DEEP],
    "busy": [("made the relief of the marks flatter", lambda d: {"light": "soft" if d["light"] == "relief" else d["light"], "depth": d["depth"] - .3}), ("made the marks larger and laid them in order", lambda d: _by(d, size=.25, turn=-.35)), ("made the marks finer", lambda d: _by(d, size=-.25)), ("took the wear away", lambda d: _by(d, wear=-.4)), ("made the line thinner", lambda d: _by(d, weight=-.25)), _CALM],
    "flicker": [("laid the marks in order", lambda d: _by(d, turn=-.4)), ("let everything move calmly", lambda d: {"motion": "twos", "bend": d["bend"] - .2}), ("took the wear away", lambda d: _by(d, wear=-.4))],
    "clash": [("made the colors quieter", lambda d: {"palette": [shift(c, 0., .7) for c in d["palette"]]}), ("held everything to the few colors", lambda d: _by(d, hold_to=.25))],
    "dull": [_STRONG, ("put in one color from the other side of the wheel", lambda d: {"palette": [color(.62, .15, polar(max(d["palette"], key=lambda c: polar(c)[1]))[2] + .5) if n == len(d["palette"]) // 2 else c for n, c in enumerate(d["palette"])]}), _OWN],
    "weak": [("held everything to the few colors", lambda d: _by(d, hold_to=.35)), ("made the marks larger", lambda d: _by(d, size=.25)), _DEEP, ("bent the shapes more", lambda d: {"form": "wavy" if d["form"] == "true" else d["form"], "bend": d["bend"] + .25})]}
# When nothing is wrong, he goes further, one step after another, until a step costs too much.
BOLD = [("held everything more strictly to its few colors", lambda d: _by(d, hold_to=.35)), ("made the light and the shadows much stronger", lambda d: _by(d, depth=.45)), ("made the marks larger", lambda d: _by(d, size=.3)), ("bent the shapes more", lambda d: {"form": "wavy" if d["form"] == "true" else d["form"], "bend": d["bend"] + .35}),
        ("made the lines heavier", lambda d: {"weight": d["weight"] + (.3 if d["line"] != "none" else 0)}), _STRONG, ("let the marks lie more wildly", lambda d: _by(d, turn=.3))]
# What can go over from one try into another: what belongs together goes together.
LOANS = {"light": ("light", "depth"), "lines": ("line", "weight", "line_color"), "marks": ("mark", "size", "turn"), "way to build people": ("form", "bend"), "ground": ("surface", "ground", "wear"), "frame": ("border", "change")}
SAY = {"face": "eyes and mouths are not clear enough", "actors": "the people do not stand out", "text": "the words would be hard to read on it", "muddy": "light and dark are too close together", "dark": "it is too dark", "pale": "it is too pale", "busy": "it is too restless", "flicker": "it flickers", "clash": "the colors fight each other",
       "dull": "the colors are dull", "weak": "one hardly sees that it is a style", "copy": "it looks too much like something that I know"}
WISHES = {"clearer outlines": "actors", "lighter": "dark", "darker": ("made everything darker", lambda d: {"palette": [shift(c, -.07) for c in d["palette"]], "ground": shift(d["ground"], -.08)}), "stronger colors": "dull", "quieter colors": "clash", "calmer": "busy", "bolder": "weak",
          "finer marks": ("made the marks finer", lambda d: _by(d, size=-.2)), "larger marks": ("made the marks larger", lambda d: _by(d, size=.2)), "nothing": ""}
# critic.py begins each sentence with the name of the fault. A sentence without one is read.
SIGNS = (("copy", r"\b(?:looks?|too (?:much|close)|almost|nearly|very)\b.*\b(?:like|close to|same as)\b"), ("weak", r"hardly (?:any |be )?(?:differ|chang|notic)|barely (?:differ|chang)|too little"), ("text", r"\bwords|letter"), ("face", r"\b(?:faces?|eyes|mouths?)\b"),
         ("actors", r"hard to (?:see|tell|make out)|not visible|not clear|unclear|lost|blends?|stands? out|outline|figure|people"), ("dark", r"\bdark"), ("pale", r"\bpale|washed|too (?:light|bright|white)"), ("flicker", r"flicker"), ("busy", r"bus(?:y|ier)|restless|nois[ey]|wild|messy|crowded"),
         ("dull", r"\bdull|gr[ae]y|colou?rless|muddy"), ("clash", r"\bloud|garish|shrill|too many colou?rs"))


def faults(report):
    """The names of what is wrong, the worst first, out of the sentences and numbers of critic.look."""
    found = [start if (start := str(said).split(":")[0]) in SAY else next((kind for kind, sign in SIGNS if re.search(sign, str(said), re.I)), "") for said in report.get("faults") or ()]
    found += [kind for kind, key, least in (("actors", "legible", .45), ("dull", "color", .3), ("busy", "calm", .35)) if _number(report, key) < least and not found]
    if any(isinstance(l, (list, tuple)) and len(l) == 2 and isinstance(l[1], (int, float)) and l[1] > .85 for l in report.get("like") or ()):
        found.append("copy")
    return [*dict.fromkeys(filter(None, found))]


def _number(report, key):
    value = report.get(key)
    return min(1., max(0., float(value))) if isinstance(value, (int, float)) and value == value else .5


def score(report):
    """One number for how good a try is. To be seen at all comes first."""
    seen, like = _number(report, "legible"), max((l[1] for l in report.get("like") or () if isinstance(l, (list, tuple)) and len(l) == 2 and isinstance(l[1], (int, float))), default=.5)
    return .5 * seen + .2 * _number(report, "color") + .2 * _number(report, "calm") + .1 * (1 - min(1., like)) - (.5 * (.35 - seen) if seen < .35 else 0)


def character(d):
    """0..1, how much a design makes of itself. A timid one is easy to see and quickly forgotten."""
    return (.25 * d["hold_to"] + .2 * d["depth"] * (d["light"] != "flat") + .15 * d["size"] * (d["mark"] != "flat") + .15 * d["bend"] / .7 * (d["form"] != "true") + .1 * d["weight"] * (d["line"] != "none") + .05 * d["turn"]
            + .1 * min(1., max(polar(c)[1] for c in d["palette"]) / .18))


def guess(d):
    """What can be said about a design that nobody has drawn, in the form of critic.look. Better than nothing, and no more than that."""
    line, span = 0 if d["line"] == "none" else abs(lab(d["line_color"])[0] - lab(d["ground"])[0]) * (.5 + .5 * d["weight"]), lab(d["palette"][-1])[0] - lab(d["palette"][0])[0]
    rough = 0 if d["mark"] in ("flat", "wash") else d["size"] * (.5 + .5 * d["turn"])
    return {"legible": max(0., min(1., .35 + .35 * span + .4 * line - .45 * rough - .2 * d["wear"] - .15 * d["bend"])), "color": min(1., max(polar(c)[1] for c in d["palette"]) * 4 + .1 * len(d["palette"])),
            "calm": max(0., 1 - .6 * rough - .3 * d["wear"] - .2 * (d["motion"] == "jitter") - .15 * d["turn"]), "like": [], "faults": []}


# Titles

# Whoever is meant by a word that also means a thing, such as frozen, apple or potter, is only found by the whole name.
WHOLE = re.compile(r"\b(?:harry potter|beatrix potter|bob ross|norman rockwell|william blake|william turner|john constable|super mario|frozen (?:movie|film)|tim burton|studio ghibli|eiichiro oda|christopher nolan|wes anderson|cartoon network|south park)\b", re.I)
BRANDS = set("""disney pixar ghibli dreamworks marvel lego minecraft pokemon nintendo zelda simpsons simpson barbie batman superman spiderman minions minion roblox fortnite sega sony netflix nickelodeon spongebob cartoonnetwork warner looney hanna barbera aardman laika
 hasbro mattel playmobil duplo coca cola pepsi nike adidas ikea google starbucks playstation xbox tiktok youtube instagram spedicus snoopy garfield tintin asterix moomin totoro miyazaki studio-ghibli anime-studio southpark futurama
 picasso dali matisse monet gogh rembrandt vermeer klimt schiele munch kahlo warhol banksy haring basquiat hockney hopper mondrian kandinsky chagall magritte escher hokusai hiroshige kusama murakami hirst koons lichtenstein pollock rothko seuss burton hergé herge quentin beatrix
 sendak mucha beksinski giger kinkade rutkowski caravaggio vinci michelangelo botticelli bruegel cezanne degas renoir gauguin toulouse lautrec miro klee duchamp moebius tezuka toriyama groening anderson tarantino kubrick""".split())
PEOPLE = set("mary john james robert michael david william richard joseph thomas peter paul anna emma otto lena max oliver jack harry george henry charles daniel sarah laura lucy alice maria sofia leo ben tom tim bob bill vincent pablo claude salvador andy frida walt hayao tim keith".split())
LIKE = re.compile(r"\b(?:in the (?:art )?style of|(?:in the )?(?:manner|spirit) of|styled? after|like|by|as|from|à la|a la)\s+((?:[A-Z][\w'’.-]*)(?:\s+(?:[A-Z][\w'’.-]*|van|von|de|da|der|del))*)")
FILM = re.compile(r"(?:\b(?:for|and|then|with|in|make|of|me|do)\s+)*\b(?:an?|the|my|this|that|your)?\s*(?:(?!style|look)\w+ )?(?:video|story|film|cartoon|short|movie|clip)s?\b(?P<style>[^.,;]*?\bstyle)? (?:about|of|on|where|in which)\b(?! (?:your|his|my|their) own\b)\s*(?P<about>.+?)\s*(?=$|[.!?;]|,? (?:in|with|using|and (?:use|make|try|invent|draw))\b[^.]*\b(?:style|look|it)\b)", re.I)
ASKS = re.compile(r"\b(?:styles?|looks?|make|invent|create|draw|design|develop|surprise|come up|think (?:up|of)|try|another one|new one)\b", re.I)
LIKEN = re.compile(r"\b(?:like|based on|inspired by|reminds? \w+ of|made (?:up )?(?:of|from|with)|out of|as if|something|with|from|of(?! (?:your|his|its|my|their) own\b))\s+(.+)", re.I)
NAMED = re.compile(r"\b(?:an?|the|your|new|in|own|some)\s+([^,.;:!?]+?)[ -](?:art |drawing |animation )?(?:styles?|look)\b", re.I)
IDLE = set("me my us you your it its a an the and or of for to in on at with that this is be some something somehow anything art style look new own like as make one use please here now just really very good any all surprise idea ideas yourself his him he my own your another create invent looks nobody no has have seen yet ever before stuff thing things".split())


def without_names(text):
    """A wish without the artists, studios and brands in it. (the wish, whether there were some). He makes something of his own, and no copies."""
    kept = WHOLE.sub("\0", text)
    kept = LIKE.sub(lambda m: m[0] if not (len(m[1].split()) > 1 and not materials.hits(m[1]) or _brand(m[1])) else "\0", kept)
    kept = re.sub(r"(?:\binspired )?\0\s*(?:and|with|but)\b", " like", kept).replace("\0", " ")
    bare = " ".join(w for w in kept.split() if not _brand(w))
    return re.sub(r"\s+", " ", re.sub(r"\b(?:inspired by|in the style of|like|by|from|as)\s*(?=$|[,.;!?]|(?:and|with|but)\b)", " ", bare)).strip(), bare != " ".join(text.split())


def _brand(text):
    return bool(WHOLE.search(str(text))) or any(w in BRANDS or w.removesuffix("s") in BRANDS for w in re.findall(r"[a-zé]+(?:-[a-z]+)*", re.sub(r"['’]s\b", "", str(text).lower())))


def wish_of(text):
    """(what the style shall be like, what the film is about) out of the user's own words. Both may be empty."""
    text, about = " ".join(str(text).split())[:400], ""
    some = lambda t: bool(set(re.findall(r"[a-z]+", t.lower())) - IDLE)
    if film := FILM.search(text):
        text, about = f"{text[:film.start()]} {film['style'] or ''} {text[film.end():]}", film["about"].strip(" ,.!?")
    if not ASKS.search(text):
        return (text.strip(" ,.;:!?") if some(text) else ""), about
    found = LIKEN.search(text) or NAMED.search(text)
    said = re.sub(r"^(?:\W|(?:like|of|with|from|out|made|the|new|own|your|my|his|a|an|and|in|some|something|that|looks?|very|really|is|as|style|art)\b)+", "", found[1], flags=re.I) if found else ""
    said = re.sub(r"\s+(?:please|for me|now|then|style|look|or so|and|in|with|it)$", "", re.split(r"[.!?;](?:\s|$)", said)[0].strip(" ,"), flags=re.I)
    return (said if some(said) else ""), about


def good_title(text, taken=()):
    """A title in its final form, or "" if it is none: taken, a brand, a person, a sentence, or no words at all."""
    said = re.sub(r"\s+", " ", str(text).strip(" .\"'“”‘’*:;!?-\n"))
    said = re.sub(r"\s+(?:art )?style$", "", said, flags=re.I)
    words = said.split()
    if not 1 <= len(words) <= 4 or not re.fullmatch(r"[A-Za-z][A-Za-z'’ -]{2,29}", said) or max(map(len, words)) > 14 or len(words) == 1 and len(said) < 4:
        return ""
    small, plain = {w.lower().removesuffix("'s") for w in words}, styles.plain(said)
    if _brand(said) or small & PEOPLE or small <= IDLE | {"untitled", "title", "name", "none", "unknown", "example", "string", "artwork", "design"} or plain in {styles.plain(t) for t in taken}:
        return ""
    if len(words) == 1 and materials.hits(said) and re.search(r"(?:paper|ink|paint)", plain):
        return ""  # Half of all wishes have such a word in them, and every one would get this style.
    return " ".join(w if n and w.lower() in ("of", "and", "the", "in", "at", "on", "a", "by") else w[0].upper() + w[1:].lower() if w.isupper() or w.islower() else w for n, w in enumerate(words))


THINGS = set("bakery candy pottery embroidery tapestry galaxy berry strawberry city ivy laboratory factory library gallery jewelry night-market feed seed reed".split())  # They end like words for how something is, and are none.


def _how(word):
    """Whether a word says how something is, such as spooky or carved, and has to stand before a thing."""
    return word not in THINGS and (word in materials.MOODS or bool(re.search(r"(?:y|ed|ful|ing|ous)$", word)) or word in ("torn", "sewn", "woven", "broken", "golden", "wooden", "frozen", "dark", "bright", "old", "antique", "vintage"))


def titles_from(idea, d, dice):
    """Titles without a model: the things in the idea, with a word for how they are, a color, or each other."""
    known = [*dict.fromkeys(w for w, tone, _ in materials.hits(idea) if tone and len(w) > 2)] or [w for w in re.findall(r"[a-z]{4,12}", idea.lower()) if w not in IDLE][:3]
    things = [w for w in known if not _how(w)] or [WORDS_FOR["mark"][d["mark"]].split()[-1]]
    single = lambda w: re.sub(r"(?<=[^su])s$", "", w)  # A feather coat, not a feathers coat.
    tone = [named(c) for c in sorted(d["palette"], key=lambda c: -polar(c)[1])]
    out = [f"{a if _how(a) else single(a)} {b}" for a in known for b in things if single(a) != single(b)] + [f"{t} {k}" for t in tone[:3] for k in things if t != k]
    dice.shuffle(out)
    return [t.title() for t in out] + [f"{t} {k} {n}".title() for n in ("Two", "Three", "Four", "Five", "Six") for t in tone for k in things]


# Where they are kept

class Shelf:
    """The styles of his own, in own-styles.json, and a picture of each beside it."""
    lock = threading.RLock()

    def __init__(self, home):
        self.home = Path(home)
        self.file = self.home / "own-styles.json"

    def all(self):
        try:
            there = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            return []
        out = []
        for entry in there if isinstance(there, list) else ():
            if (entry := self.clean(entry)) and all(entry["id"] != e["id"] and entry["title"].lower() != e["title"].lower() for e in out):
                out.append(entry)
        return out

    @staticmethod
    def clean(entry):
        """An entry that everything else can rely on, or None. The file may have been changed by hand, or come with a save file."""
        if not isinstance(entry, dict) or not re.fullmatch(r"own-[0-9a-f]{6}", str(entry.get("id"))) or not isinstance(entry.get("title"), str) or not re.fullmatch(r"[A-Za-z0-9][\w'’ -]{0,39}", entry["title"]):
            return None
        design, usual = defaults(entry.get("design")), next(s for s in styles.ALL if s["id"] == "paper")
        font = next((s for s in styles.ALL if "font" in s and s["font"] == entry.get("font")), usual)
        line = lambda key, most: " ".join(str(entry.get(key) or "").split())[:most]
        fill, dark = lettering(design)
        return {"id": entry["id"], "title": entry["title"], "note": line("note", 160) or told(design)[:160], "words": line("words", 200) or styles.plain(entry["title"]), "tool": "make_short", "font": font["font"], "family": font["family"], "size": font["size"],
                "fill": _hex(entry.get("fill")) or fill, "line": _hex(entry.get("line")) or dark, "own": True, "idea": line("idea", 300), "made": line("made", 10), "liked": entry.get("liked") if isinstance(entry.get("liked"), bool) else None,
                "tries": entry["tries"] if isinstance(entry.get("tries"), int) else 0, "design": design}

    def find(self, title):
        said = styles.plain(title)
        return next((e for e in self.all() if said and said in (styles.plain(e["title"]), e["id"])), None)

    def picture(self, entry):
        return self.home / "own-styles" / f"{entry['id']}.jpg"

    def save(self, entry):
        if not (entry := self.clean(entry)):
            raise ValueError("This is no art style.")
        with self.lock:
            there = [e for e in self.all() if e["id"] != entry["id"]]
            if any(styles.plain(e["title"]) == styles.plain(entry["title"]) for e in there):
                raise ValueError(f"There is an art style called {entry['title']} already.")
            self._write([*there, entry])
        return entry

    def remove(self, title):
        """Returns the entry that is gone, or None. The page in the sketchbook stays: it is in the owner's folder."""
        with self.lock:
            if entry := self.find(title):
                self._write([e for e in self.all() if e["id"] != entry["id"]])
                try:
                    self.picture(entry).unlink(missing_ok=True)
                except OSError:
                    pass  # Something has it open. Nothing points to it any more.
            return entry

    def rate(self, title, liked):
        """What the owner thinks of one. liked is True, False, or None for neither."""
        with self.lock:
            if entry := self.find(title):
                entry["liked"] = liked if isinstance(liked, bool) else None
                self._write([entry if e["id"] == entry["id"] else e for e in self.all()])
            return entry

    def _write(self, entries):
        if self.file.is_file() and not self.all():  # Damaged, or empty. A damaged one is put aside and not lost.
            try:
                if json.loads(self.file.read_text(encoding="utf-8")) != []:
                    raise ValueError
            except (OSError, ValueError, RecursionError):
                shutil.copyfile(self.file, self.file.with_name("own-styles.broken.json"))
        savefile.put(json.dumps(entries, indent=1, ensure_ascii=False).encode("utf-8"), self.file)

    def taste(self):
        """How much more often the dice may throw something: {field: {choice: weight}}. Never nothing and never always, so that he keeps surprising."""
        out, night = {}, 1.
        for entry in self.all():
            if entry["liked"] is not None:
                by = 1.6 if entry["liked"] else .6
                for key in CHOICES:
                    seen = out.setdefault(key, {})
                    seen[entry["design"][key]] = min(3., max(.3, seen.get(entry["design"][key], 1.) * by))
                night = min(1.8, max(.4, night * (by if lab(entry["design"]["ground"])[0] < .45 else 1 / by)))
        return {**out, "night": night} if out else {}


def lettering(d):
    """(the letters, the line around them) for the captions, in his colors and easy to read."""
    by = sorted(d["palette"], key=lambda c: lab(c)[0])
    dark = by[0] if lab(by[0])[0] < .4 else shift(by[0], .28 - lab(by[0])[0])
    light = max((c for c in by if lab(c)[0] > .84), key=lambda c: polar(c)[1], default="") or shift(by[-1], .92 - lab(by[-1])[0], .6)
    return light, dark


FONTS = {"none": ("poster", "paper", "balloon", "folded"), "ink": ("noir", "line", "woodblock", "toon"), "chalk": ("chalkboard", "crayon", "blueprint"), "cut": ("paper", "folded", "poster", "dollhouse"), "seam": ("stitch", "clay", "felt"), "double": ("rubber", "line", "folded"),
         "glow": ("neon", "xray", "folded"), "gold": ("glass", "manuscript", "rubber")}


# The stage

BASE = {"does": "stands", "feels": "happy", "thing": "", "thing_does": "sits", "size": "big", "camera": "still", "when": "", "shout": "", "speaker": "narrator", "also": "", "with": "", "with_feels": "calm", "with_does": "stands", "enters": "", "leaves": "",
        "cut": "", "caption": "", "alive": False, "mood": "calm"}
TESTS = [("a face that talks", {"who": "mom", "speaker": "mom", "feels": "calm", "camera": "close on face", "place": "kitchen", "night": False}),
         ("two people doing something", {"who": "kid", "does": "waves", "with": "grandma", "with_feels": "happy", "with_does": "stands", "place": "park", "night": False}),
         ("a place at night", {"who": "dad", "does": "walks", "feels": "scared", "place": "street", "night": True, "mood": "tense"})]


class Stage:
    """Draws designs on the three test pictures. stage([design, None]) gives [[three files], [three files]]; None is a picture without a style. Nothing is drawn twice."""

    def __init__(self, box, temp, addon=None, ffmpeg=None):
        self.box, self.temp, self.drawn, self.times = box, Path(temp), {}, []
        self.addon, self.ffmpeg, self.count = addon, ffmpeg, 0

    def run(self, job, out):
        """One job for stage_worker.py, whose files go into the folder out."""
        self.count += 1
        file = self.temp / f"stage{self.count}.json"
        file.write_text(json.dumps(job), encoding="utf-8")
        self.addon = self.addon or addons.get(self.box.home, "stage", self.box.stopping, self.box.online, self.box.tell)
        return addons.work(self.addon, "stage", file, self._program(), out, stopping=self.box.stopping, timeout=300)

    def _program(self):
        if not self.ffmpeg:
            self.ffmpeg = next((addons.get(self.box.home, "video", self.box.stopping, self.box.online, self.box.tell) / "imageio_ffmpeg" / "binaries").glob("ffmpeg*"))
        return self.ffmpeg

    @staticmethod
    def job(design):
        """Two seconds for each picture. Every design has a job of its own: people move with the time of the film, and only so all of them stand alike and can be compared."""
        look = {} if design is None else {"look": "own-000000"}
        return {"book": {}, "shots": [{**BASE, **shot, **look} for _, shot in TESTS], "own": {} if design is None else {"own-000000": design}, "rate": 30, "stills": [n * 60 + 34 for n in range(len(TESTS))],
                "timeline": [{"start": n * 2, "end": n * 2 + 2, "words": [["hello", n * 2 + .1, n * 2 + 1.9]]} for n in range(len(TESTS))]}

    def __call__(self, designs):
        out = []
        for d in designs:
            key = json.dumps(d, sort_keys=True)
            if key not in self.drawn:
                started, job, folder = time.monotonic(), self.job(d), self.temp / f"try{len(self.drawn)}"
                folder.mkdir(exist_ok=True)
                self.run(job, folder)
                self.drawn[key] = [folder / f"still-{n}.jpg" for n in job["stills"]]
                self.times.append(time.monotonic() - started)
            out.append(self.drawn[key])
        return out

    def sheet(self, files, target, across=len(TESTS), wide=300):
        """Many pictures as one, in rows. Returns its path."""
        target, names = Path(target), self.temp / "sheet.txt"
        names.write_text("".join(f"file '{Path(f).as_posix()}'\n" for f in files), encoding="utf-8")
        addons.run([self._program(), "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", names, "-vf", f"scale={wide}:-2,tile={across}x{math.ceil(len(files) / across)}:padding=6:color=white", "-frames:v", "1", "-q:v", "3", "-update", "1", target], self.box.stopping, 60)
        return target


# How he works

class Stopped(RuntimeError):
    pass


class Artist:
    """One style, from the idea to the shelf."""

    def __init__(self, box, ask, judge, stage, dice, look):
        self.box, self._ask, self._judge, self.stage, self.dice, self._look = box, ask, judge, stage, dice, look
        self.shelf, self.page, self.sheets, self.started = Shelf(box.home), [], [], time.monotonic()
        self.taste, self.silent, self.eyes, self.tries, self.reports, self.plain = self.shelf.taste(), 0, bool(judge), 0, {}, None
        self.old, self.taken = [*map(defaults, KNOWN.values())], [e["design"] for e in self.shelf.all()]
        self.done, self.goal, self.fixed = set(), None, set()  # The design straight from the words, and what the words say so clearly that dice may not change it.

    # The small helpers

    def go_on(self):
        if self.box.stopping.is_set():
            raise Stopped("Stopped by the user.")

    def late(self, more=0.):
        return time.monotonic() - self.started + more > PATIENCE

    def write(self, text):
        self.page.append(text)

    def ask(self, request, **fields):
        """A form filled in by the model, or {} if it cannot. After two failures in a row he goes on alone, rather than wait for nothing each time."""
        self.go_on()
        if not self._ask or self.silent >= 2 or self.late():
            return {}
        try:
            made = self._ask(ROLE, request, form(**fields), steady=False)
        except Exception:  # Whatever is wrong with the model, the dice can go on. Stop is no failure.
            self.go_on()
            made = None
        self.silent = 0 if isinstance(made, dict) else self.silent + 1
        self.go_on()
        return made if isinstance(made, dict) else {}

    def see(self, files, across, question, **fields):
        """What the model sees in some pictures that are put into one, or {}. Without eyes he is asked once and never again."""
        self.go_on()
        if not self.eyes or not hasattr(self.stage, "sheet") or self.late():
            return {}
        try:
            picture = Path(self.stage.sheet(files, Path(self.temp) / "eyes.jpg", across, 360 if across < 3 else 300)).read_bytes()
            made = self._judge(picture, question, form(**fields))
        except Exception:
            self.go_on()
            made = None
        self.go_on()
        if not isinstance(made, dict) or not set(fields) & set(made):
            self.eyes = False
            self.write("I could not look at the pictures myself, so I went by what can be measured.")
            return {}
        return made

    def fresh(self, design, others=()):
        """How far a design is from everything that there is: the 27, his own ones, and others."""
        return min(apart(design, o) for o in (*self.old, *self.taken, *others))

    def renew(self, design, others=()):
        """The same design if it is new, or else a relative of it that is."""
        best = design
        for n in range(40):
            if self.fresh(best, others) >= NEAR:
                return best
            other = mix(self.dice, design, self.taste) if n < 30 else mix(self.dice, None, self.taste)
            if n < 20:  # What the words say so clearly stays as long as that goes.
                other = readable({**other, **{k: design[k] for k in self.fixed}})
            best = max(best, other, key=lambda d: self.fresh(d, others))
        return best

    # 1. The idea

    def think(self, wish, about):
        m, dice = materials, self.dice
        wish, dropped = without_names(wish)
        wish, film = wish_of(wish)
        about = without_names(about or film)[0]
        if dropped:
            self.write("The wish names somebody else's work. I do not copy that, and make something of my own.")
        if wish:
            self.write(f"The wish: {wish}")
            return wish, wish
        seen = [w for w, tone, _ in m.hits(about) if tone]
        thing = lambda: dice.choice(seen) if seen and dice.random() < .7 else dice.choice(m.STUFF)
        offers = [*dict.fromkeys(dice.choice([lambda: f"{thing()} {dice.choice(m.CRAFTS)}", lambda: f"{dice.choice(m.WHERE)} {dice.choice(m.CRAFTS)}", lambda: f"{dice.choice(m.MOODS)} {thing()} and {dice.choice(m.STUFF)} {dice.choice(m.WHEN)}",
                                                 lambda: f"{dice.choice(m.WHERE)} {dice.choice(m.WHEN)}, made of {thing()}"])() for _ in range(3))]
        self.write((f"The film is about: {about}\n" if about else "") + "What came to my mind:\n" + "\n".join(f"- {o}" for o in offers))
        made = self.ask((f"A film is about this: {about[:300]}\n\nIt needs an art style that suits it. " if about else "You want to make an art style that nobody has seen yet. ") + "Things that do not belong together often give the best ideas:\n" + "\n".join(f"- {o}" for o in offers)
                        + "\n\nFill in:\n- \"a_choice\": the one that you can see in front of you best.\n- \"b_idea\": how a world would look that is made like that, in 5 to 15 words. Name materials and things that one can touch, no artists and no feelings. Example: a harbor sewn from old sails, with rope for the outlines",
                        a_choice=offers, b_idea={"type": "string", "maxLength": 140})
        chosen, own = made.get("a_choice"), " ".join(str(made.get("b_idea") or "").split()).strip(' ."')
        chosen = chosen if chosen in offers else offers[0]
        if not (4 <= len(own.split()) <= 25 and materials.hits(own) and not without_names(own)[1] and "harbor sewn" not in own):
            own = chosen
        self.write(f"My idea: {own}")
        return own, chosen

    def study(self, idea, base):
        """What the idea is made of: words and colors by the model, on top of what the table knows. Returns the first two designs and a lettering."""
        said = self.ask(f"An art style shall look like this: {idea}\n\nThink of the real thing and fill in:\n- \"a_made_of\": the two or three materials that one sees, in a few words.\n- \"b_colors\": the four to six colors that it really has, from dark to light, each as a common name of a color, such as dark brown or mustard.\n"
                        "- \"c_edges\": how its edges and lines look, in a few words.\n- \"d_light\": how light falls on it, in a few words.", a_made_of={"type": "string", "maxLength": 100}, b_colors=rows({"type": "string", "maxLength": 30}, 4, 6), c_edges={"type": "string", "maxLength": 80}, d_light={"type": "string", "maxLength": 80})
        text = lambda key: str(said.get(key) or "") if isinstance(said.get(key), str) else ""
        colors = [t for c in (said.get("b_colors") if isinstance(said.get("b_colors"), list) else ())[:8] for t in tones(c)[-1:]]
        if len({named(c) for c in colors}) < 2:
            colors = []
        if text("a_made_of"):
            self.write(f"What it is made of: {text('a_made_of')}\nIts edges: {text('c_edges')}\nIts light: {text('d_light')}" + (f"\nIts colors: {', '.join(named(c) for c in colors)}" if colors else ""))
        first, font = drawn_from([(base, 3.), *([(idea, 2.)] if idea != base else []), (text("a_made_of"), 1.), (text("c_edges"), .5), (text("d_light"), .4)], self.dice, colors)
        # The same idea, but with the choices of the model itself.
        picks = {"a_mark": "mark", "b_line": "line", "c_light": "light", "d_surface": "surface", "e_form": "form"}
        back = {k: {(say or "shapes as they are"): v for v, say in WORDS_FOR[f].items()} for k, f in picks.items()}
        chosen = self.ask(f"An art style shall look like this: {idea}\n\nChoose how a computer paints it. What fits this idea best, and is not the first thing that everybody would take?\n- \"a_mark\": how the color is laid down.\n- \"b_line\": the outlines.\n- \"c_light\": the light.\n- \"d_surface\": what it is painted on.\n- \"e_form\": the shapes.",
                          **{k: [*v] for k, v in back.items()})
        second = readable({**first, **{f: back[k][chosen[k]] for k, f in picks.items() if isinstance(chosen.get(k), str) and chosen[k] in back[k]}, "bend": max(first["bend"], .35)})
        return first, second, font, bool(chosen)

    def rough(self, idea, base):
        """Four designs that differ strongly: one after the words, one as the model chose, a relative by dice, and one that only shares the colors."""
        first, second, self.font, chose = self.study(idea, base)
        self.fixed = {k for _, _, does in materials.hits(base) for k in ("mark", "surface", "form") if k in does}
        self.goal = first = self.renew(first)
        out, ways = [first], ["straight from the words"]
        for way, make in (("as I would choose it" if chose else "a relative of it", lambda n: second if not n and chose else mix(self.dice, second, self.taste)), ("a relative of it in another light", lambda n: self.turned(mix(self.dice, first, self.taste))), ("something wild that only shares its colors", self.wild(first))):
            tries = [make(n) for n in range(30)]
            far = [d for d in tries if self.fresh(d, out) >= NEAR] or [max(tries, key=lambda d: self.fresh(d, out))]
            pick = next((d for d in far if d["mark"] not in {o["mark"] for o in out}), far[0])  # Marks are what one sees first, so four tries have four kinds of them.
            out.append(pick)
            ways.append(way)
        return out, ways

    def turned(self, d):
        """The same thing at another hour: by night what was by day, or all colors a good step around the wheel."""
        if self.dice.random() < .5:
            day = lab(d["ground"])[0] > .5
            return readable({**d, "ground": d["palette"][0] if day else shift(d["palette"][-1], -.03, .8), "light": self.dice.choice(["halo", "glow", "steps"] if day else ["soft", "relief", "steps"]), "surface": "plain" if d["surface"] in ("night", "board") else d["surface"]})
        turn = self.dice.choice([-1, 1]) * self.dice.uniform(.09, .2)
        return readable({**d, "palette": [shift(c, 0., 1.1, turn) for c in d["palette"]], "ground": shift(d["ground"], 0., 1.1, turn), "line_color": shift(d["line_color"], 0., 1., turn)})

    def wild(self, first):
        def make(_):
            d = mix(self.dice, None, self.taste)
            night = lab(first["ground"])[0] > .5 and self.dice.random() < .5  # The other way round: by night what was by day.
            return readable({**d, "palette": first["palette"], "ground": first["palette"][0] if night else first["ground"], "line_color": first["line_color"], "surface": "plain" if d["surface"] in ("night", "board") else d["surface"]})
        return make

    # 2. Trying and looking

    def show(self, designs):
        """Draws them and measures them. Returns [(design, files or None, report)]. What cannot be drawn is judged by what one can say without a picture."""
        self.go_on()
        files = [None] * len(designs)
        if self.stage:
            try:
                got = self.stage([*([] if self.plain else [None]), *designs])
                if not self.plain:
                    self.plain, got = [*got[0]], got[1:]
                files = [f if f and all(Path(p).is_file() for p in f) else None for f in got]
                self.tries += len(designs)
            except Exception as exc:
                self.go_on()
                self.write(f"The drawing did not work: {str(exc)[:200]}\nSo I went on without pictures.")
                self.stage = None
        out = []
        for d, f in zip(designs, files):
            report = None
            if f and all(Path(a).read_bytes() == Path(b).read_bytes() for a, b in zip(f, self.plain)):
                f = None  # Nothing was painted over it. Then there is nothing to judge.
            if f and self._look:
                try:
                    self.go_on()
                    report = self._look({"styled": [str(p) for p in f], "plain": [str(p) for p in self.plain], "text": lettering(d)})
                except Exception:
                    self.go_on()
            out.append((d, f, report if isinstance(report, dict) and report.get("seen", True) else {**guess(d), "seen": False}))
        self.go_on()
        return out

    def rather(self, idea, one, two):
        """Which of two tries is more like the idea: 0, 1, or None. Asked both ways round, since small models like to say "left"."""
        if not one[1] or not two[1]:
            return None
        votes = []
        for pair in ((one, two), (two, one)):
            said = self.see([pair[side][1][n] for n in (0, 1) for side in (0, 1)], 2, f"The left half and the right half show the same two scenes in two art styles. The idea for the style was: {idea}\n- \"a_seen\": what is different, in a few words.\n- \"b_choice\": which half looks more like the idea, with people who are easy to see?",
                            a_seen={"type": "string", "maxLength": 120}, b_choice=["left", "right"]).get("b_choice")
            if said not in ("left", "right"):
                return None
            votes.append(said)
        return None if votes[0] == votes[1] else 0 if votes[0] == "left" else 1

    def wrong(self, idea, trial):
        """(what is wrong by name, the one change that the model wants, what it said)."""
        bad = faults(trial[2])
        if self.eyes and trial[1]:
            said = self.see(trial[1], len(trial[1]), f"Three scenes of a cartoon in a new art style. The idea for it: {idea}\nLook closely and fill in:\n- \"a_hard\": what is hard to see.\n- \"b_change\": the one change that would help the style most.",
                            a_hard=["the faces", "the people", "the place behind them", "the picture at night", "nothing"], b_change=[*WISHES])
            hard, change = said.get("a_hard"), said.get("b_change")
            kind = {"the faces": "face", "the people": "actors"}.get(hard) if isinstance(hard, str) else None
            if kind and not {"face", "actors"} & {*bad} and _number(trial[2], "legible") < .75:  # Small models say this of every picture. What is measured has the last word.
                bad.insert(0, kind)
            if hard == "the picture at night" and lab(trial[0]["ground"])[0] < .5 and "dark" not in bad:
                bad.append("dark")
            return bad, change if isinstance(change, str) and change in WISHES else "", hard if isinstance(hard, str) and hard in ("the faces", "the people", "the place behind them", "the picture at night") else ""
        return bad, "", ""

    # 3. Improving

    def cure(self, kind, design, used):
        """(what he did in words, the changed design) for a fault or a wish, with the first remedy that he has not tried and that changes something."""
        if kind == "copy":
            return "went further away from what I know, by dice", self.renew(mix(self.dice, design, self.taste))
        wish = WISHES.get(kind, kind)
        for words, change in [wish] if isinstance(wish, tuple) else CURES.get(wish, ()):
            new = readable({**design, **change(design)})
            if words not in used and new != design and self.fresh(new) >= NEAR * .8:
                return words, new
        return None

    def improve(self, idea, best, used):
        """One round. Returns the better one of what he had and what he tried."""
        bad, wish, hard = self.wrong(idea, best)
        self.write("What I see: " + ("; ".join(SAY[b] for b in bad) if bad else "nothing that is really wrong") + "." + (f" Hard to see: {hard}." if hard else "") + (f" What I wish: {wish}." if wish and wish != "nothing" else ""))
        plans = []
        if best[1] and not bad and not WISHES.get(wish):  # Nothing is wrong. Then what is weakest can still get better.
            weak = sorted((_number(best[2], key), kind, words) for key, kind, words in (("legible", "face", "how clear the people are"), ("color", "dull", "the colors"), ("calm", "busy", "the calm in it")) if kind not in self.done)
            if weak and weak[0][0] < .85:
                bad = [weak[0][1]]
                self.done.add(bad[0])
                self.write(f"What could still be better: {weak[0][2]}.")
            elif not (wish == "nothing" and used):
                self.write("So I go further with it, as far as it can bear.")
                bold = [(words, new) for words, change in BOLD if words not in used and (new := readable({**best[0], **change(best[0])})) != best[0] and self.fresh(new) >= NEAR * .8]
                self.dice.shuffle(bold)
                plans = self.loans(best[0], used)[:2]  # One small step is hardly seen. What worked in another try changes the whole picture.
                if len(bold) > 1:
                    (one, first), (two, _) = bold[:2]
                    both = readable({**first, **dict(BOLD)[two](first)})
                    plans.append((f"{one} and {two}", both if self.fresh(both) >= NEAR * .8 else first))
                if len(plans) < 2:
                    plans.append(("changed a few smaller things by dice", self.renew(self.corner(best[0]))))
        for kind in 2 * [*bad, *([wish] if WISHES.get(wish) else [])]:  # For a single fault he tries two remedies side by side.
            if len(plans) < 2 and (plan := self.cure(kind, best[0], [*used, *(w for w, _ in plans)])):
                plans.append(plan)
        if not plans:
            if not best[1] or wish == "nothing" and used:
                return None  # It is good as it is.
            plans = [("changed a few smaller things by dice", self.renew(self.corner(best[0])))]
        used += [words for words, _ in plans]
        tried = self.show([d for _, d in plans])
        self.keep_sheet([best, *tried])
        for (words, _), new in zip(plans, tried):
            better = self.better(idea, best, new)
            gain = score(new[2]) - score(best[2])
            self.write(f"I {words}. " + ("That is better, so I kept it" if better and gain > .01 else "It has more of what I want, so I kept it" if better else "That made it worse, so I took it back" if gain < -.01 else "It brought nothing, so I took it back")
                       + (f" ({_points(new)}; before it was {_points(best)})." if abs(gain) > .01 else "."))
            if better:
                best = new
                if words.startswith("borrowed"):
                    self.goal = new[0]  # The idea has grown, and what comes next is held against this one.
        return best

    def loans(self, design, used):
        """What he can borrow from his other rough tries, the most telling first: [(what he did in words, the changed design)]. What the idea is about stays."""
        found = []
        for number, (other, _, report) in self.others:
            for name, fields in LOANS.items():
                words = f"borrowed the {name} of try {number}"
                if words in used or {*fields} & self.fixed or other[fields[0]] == design[fields[0]] or other[fields[0]] in ("none", "flat", "true") or faults(report):
                    continue
                new = readable({**design, **{k: other[k] for k in fields}})
                if self.fresh(new) >= NEAR * .8:
                    found.append((character(new) + .5 * apart(new, design) + self.dice.uniform(0, .1), words, new))
        found.sort(key=lambda f: -f[0])
        first = found[:1]
        return [f[1:] for f in first + [f for f in found[1:] if f[1].split(" of ")[0] != first[0][1].split(" of ")[0]]]

    def value(self, trial):
        """How good a try is, how near to the idea, how much character it has and how new it is. Without eyes he knows that only from the words: bricks may be easier to see than bus tickets, but bus tickets were the idea."""
        return score(trial[2]) - .25 * apart(trial[0], self.goal) + .3 * character(trial[0]) + .06 * min(1., self.fresh(trial[0]) / .5)

    def corner(self, design):
        """Another corner of the same design: some fields by dice, but not those that the idea is about."""
        other, some = mix(self.dice, design, self.taste), self.dice.sample([k for k in [*CHOICES, *NUMBERS] if k not in self.fixed], 5)
        return readable({**design, **{k: other[k] for k in some}, "palette": other["palette"]})

    def better(self, idea, old, new):
        gain = self.value(new) - self.value(old)
        if old[2].get("seen", True) != new[2].get("seen", True):  # One was measured and the other only guessed: the numbers do not belong together.
            return new[2].get("seen", True)
        if gain < -.06 or _number(new[2], "legible") < .3 and gain <= 0:
            return False
        choice = self.rather(idea, old, new) if gain < .12 else None  # What is that much better needs no second look.
        return gain > .01 if choice is None else choice == 1 or gain > .08

    def keep_sheet(self, trials):
        if self.temp and hasattr(self.stage, "sheet") and any(t[1] for t in trials):
            try:
                file = Path(self.temp) / f"page{len(self.sheets)}.jpg"
                self.stage.sheet([p for t in trials if t[1] for p in t[1]], file)
                self.sheets.append(file)
                self.write(f"(picture {len(self.sheets)}: {'one row for each' if len(self.sheets) == 1 else 'above how it was, below what I tried'})")
            except Exception:
                self.go_on()

    # 4. The title, and home with it

    def name(self, idea, design):
        taken = [t for s in [*styles.ALL, *self.shelf.all()] for t in (s["title"], *s["words"].split(";"))]
        fine = lambda t: (t := good_title(t, taken)) if (t := good_title(t, taken)) and not self.folder(t).exists() else ""
        made = self.ask(f"A new art style is finished. The idea: {idea}\nIt is painted like this: {told(design)}.\n\nFill in:\n- \"a_titles\": four different titles for it, each of two or three words, such as one gives to a painting. No names of people or companies.\n- \"b_note\": what one sees, in at most 12 words, without a title.",
                        a_titles=rows({"type": "string", "maxLength": 40}, 4, 4), b_note={"type": "string", "maxLength": 110})
        offered = made.get("a_titles") if isinstance(made.get("a_titles"), list) else []
        title = next((t for o in sorted(offered, key=lambda o: len(str(o).split()) not in (2, 3)) if (t := fine(o))), "") or next((t for o in titles_from(idea, design, self.dice) if (t := fine(o))), "")
        title = title or next(t for n in range(1, 1000) if (t := f"Own Style {n}") and t.lower() not in {x.lower() for x in taken})
        note = " ".join(str(made.get("b_note") or "").split()).strip(' ."') if isinstance(made.get("b_note"), str) else ""
        if not 3 <= len(note.split()) <= 18 or without_names(note)[1] or not re.fullmatch(r"[\w ,;:'’()-]+", note) or title.lower() in note.lower():
            note = told(design)
        return title, note[0].lower() + note[1:]

    def folder(self, title):
        return sketchbook(self.box, {"title": title})

    def entry(self, idea, design):
        title, note = self.name(idea, design)
        ids = {e["id"] for e in self.shelf.all()}
        name = next(i for _ in range(10000) if (i := f"own-{self.dice.randrange(16 ** 6):06x}") not in ids)
        fill, line = lettering(design)
        wanted = self.font or self.dice.choice(FONTS[design["line"]])
        font = next(s for s in styles.ALL if s["id"] == wanted)
        last, taken = title.lower().split()[-1], {n for s in styles.ALL for n in styles.names(s)}
        words = [styles.plain(title), *([f"{last} style"] if last not in taken and len(last) > 3 else [])]
        return Shelf.clean({"id": name, "title": title, "note": note, "words": ";".join(words), "font": font["font"], "fill": fill, "line": line, "idea": idea, "made": datetime.date.today().isoformat(), "liked": None, "tries": self.tries, "design": design})

    def work(self, wish, about, temp):
        self.temp = temp
        self.box.tell("1. Looking for an idea for an art style of my own.")
        idea, base = self.think(wish, about)
        self.box.tell(f"1. My idea: {idea}")
        designs, ways = self.rough(idea, base)
        self.box.tell("2. Making four rough tries that differ a lot.")
        trials = self.show(designs)
        self.keep_sheet(trials)
        self.write("Four rough tries:\n" + "\n".join(f"{n}. {way}: {told(t[0])}. {_points(t).capitalize()}." for n, (way, t) in enumerate(zip(ways, trials), 1)))
        order = sorted(range(len(trials)), key=lambda n: -self.value(trials[n]) + .4 * apart(designs[n], self.goal))  # What is wrong with a rough try can be mended. An idea that is lost comes back no more.
        first, second = order[:2]
        if self.rather(idea, trials[first], trials[second]) == 1:
            first = second
        best = trials[first]
        self.write(f"Number {first + 1} is the one to go on with" + (", because it is nearest to the idea. What is wrong with it can be mended." if best[0] == self.goal and best is not max(trials, key=lambda t: score(t[2])) else "."))
        self.others = [(n + 1, t) for n, t in enumerate(trials) if n != first]
        used, spent = [], time.monotonic() - self.started
        for n in range(1, ROUNDS + 1):
            if self.late(spent * .5):
                self.write("That took long enough. I keep the best that I have.")
                break
            self.box.tell(f"3. Improving it, round {n} of {ROUNDS}." + (f" {_last(self.page)}" if n > 1 else f" I go on with try {first + 1}."))
            began = time.monotonic()
            self.write(f"\nRound {n}")
            new = self.improve(idea, best, used)
            if new is None:
                self.write("It is good as it is." if best[1] else "Without pictures there is nothing more that I can tell, so I leave it at that.")
                break
            best, spent = new, time.monotonic() - began
        self.box.tell("4. Giving it a title.")
        self.silent = min(self.silent, 1)  # The title is worth one more try.
        entry = self.entry(idea, best[0])
        self.go_on()
        self.finish(entry, best)
        self.box.tell(f"4. {entry['title']}: {entry['note']}.")
        return entry

    def finish(self, entry, best):
        """Onto the shelf, and the page into the sketchbook. A private chat leaves nothing behind but the page in its own folder."""
        final = None
        if best[1] and hasattr(self.stage, "sheet"):
            try:
                final = self.stage.sheet(best[1], Path(self.temp) / "final.jpg", wide=360)
            except Exception:
                self.go_on()  # Then it has no picture, and still works.
        if not getattr(self.box, "private", False):
            try:
                if final:
                    self.shelf.picture(entry).parent.mkdir(exist_ok=True)
                    shutil.copyfile(final, self.shelf.picture(entry))
                self.shelf.save(entry)
            except Exception:
                self.shelf.picture(entry).unlink(missing_ok=True)
                raise
        try:
            folder = self.folder(entry["title"])
            folder.mkdir(parents=True)
            for n, sheet in enumerate(self.sheets, 1):
                shutil.copyfile(sheet, folder / f"{n}-{'rough-tries' if n == 1 else f'round-{n - 1}'}.jpg")
            if final:
                shutil.copyfile(final, folder / "final.jpg")
            head = f"{entry['title']}\n{'=' * len(entry['title'])}\n{entry['note']}\nMade on {entry['made']}, after {self.tries} tries in {round((time.monotonic() - self.started) / 60, 1)} minutes.\n"
            (folder / "how-i-made-it.txt").write_text("\n\n".join([head, *self.page, f"How it is painted now: {told(entry['design'])}."]) + "\n", encoding="utf-8")
        except OSError:
            pass  # The page is for reading. The style is on the shelf without it.


def _points(trial):
    r = trial[2]
    return f"{round(100 * _number(r, 'legible'))} of 100 for clear to see, {round(100 * _number(r, 'color'))} for color, {round(100 * _number(r, 'calm'))} for calm" + ("" if r.get("seen", True) else ", only guessed")


def _last(page):
    return next((line.split(" (")[0].rstrip(".") + "." for line in reversed(page) if line.startswith("I ")), "")


def sketchbook(box, entry):
    """The folder with the page about how he made a style, whether it is there or not."""
    return Path(box.folder) / "own styles" / re.sub(r"[^\w' -]", "", entry["title"]).strip()


def _critic(stage):
    try:
        from . import critic
    except ImportError:
        return None
    return functools.partial(critic.look, stage=getattr(stage, "run", None))


def invent(box, ask, judge, wish="", about="", stage=None, dice=None, look=None):
    """Work out a new art style and put it on the shelf. Returns its entry. ask and judge are those of the Toolbox, stage draws designs (see Stage), look measures them (see critic.look)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        stage = stage or Stage(box, temp)
        return Artist(box, ask, judge, stage, dice or random.Random(), look or _critic(stage)).work(str(wish or ""), str(about or ""), temp)
