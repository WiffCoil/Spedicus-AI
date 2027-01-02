"""Rooms and landscapes that Spedicus designs himself, a new one for every film.

stage/blueprints.json says what makes a place that place: what must be there, what one expects, what may surprise, how big
everything is and where it goes. Here he decides whose place it is and what is special about it, and plan() works out where
everything stands. The plan is only words and numbers. stage/build.js makes it in 3D, and an art style may draw it its own way.
Within one film a place stays as it is.
"""
import colorsys
import json
import random
import re
import time
from pathlib import Path

BOOK = json.loads((Path(__file__).with_name("stage") / "blueprints.json").read_text(encoding="utf-8"))
PARTS, PLACES, LOOKS = BOOK["parts"], BOOK["places"], BOOK["looks"]
COMMON = [n for n in LOOKS if not LOOKS[n].get("own")]  # Old stone belongs to churches and castles.
WALL, LEFT, RIGHT = -2.3, -2.0, 2.1  # Where the back wall is, and how much of it is seen.
TIMES = {"morning": ["#7fb2d9", "#ffe1c2"], "noon": ["#5a94cf", "#dbe8ee"], "afternoon": ["#6fa3cf", "#fbe9c9"], "sunset": ["#5b5f9f", "#ffae73"], "grey day": ["#94a3ad", "#d5dadb"]}
SEASONS = {"spring": {"leaf": ["#7da84a", "#93b95a", "#e9b7c8"], "grass": ["#86ab4e", "#5f8a3a"]}, "summer": {"leaf": ["#55793a", "#6f9247", "#4d7a45"], "grass": ["#7d9a48", "#56762f"]},
           "autumn": {"leaf": ["#b9692a", "#d08a38", "#8f4a1e", "#c9a03a"], "grass": ["#9a9a4c", "#75743a"]}, "winter": {"leaf": ["#8a7f74", "#6f8a7a"], "grass": ["#eef3f6", "#cfdbe3"]}}
SAME = {"refrigerator": "fridge", "open refrigerator": "fridge", "bathtub": "bath", "shower": "shower cabin", "couch and lamp": "sofa", "television": "tv table", "personal computer": "computer", "potted plant": "plant",
        "honey pot": "jars", "books": "books", "open book": "books", "alarm clock": "clock", "evergreen tree": "fir", "deciduous tree": "round tree", "palm tree": "palm", "automobile": "driving car",
        "sunflower": "flower bed", "mushroom": "mushrooms", "rock": "rocks", "wastebasket": "waste bin", "microwave oven": "microwave", "cooking": "hanging pans", "chicken": "hen", "tooth": "",
        "wind turbine": "windmill", "map": "world map", "couch": "sofa"}
KIND = """Whose {place} is it? A film answers: {question}
In it one hears: {said}

{blueprint}

Design one {place} that fits this story, and that is not like the one everybody would draw first. Fill in:
- "a_whose": who it belongs to and what is special about it, in 3 to 12 words.
{fields}"""


def tidy(names):
    return ", ".join(names).replace("|", " or ")


def told(place):
    """The blueprint of a place in words, as Spedicus reads it."""
    b = PLACES[place]
    out = [f"The blueprint. A {place} is {b['is']}.", f"It must have: {tidy(b['must'])}.", f"It usually has: {tidy(b['usual'])}.", f"It sometimes has: {tidy(b['sometimes'])}."]
    if b.get("on"):
        out.append(f"On top of things: {tidy(b['on'])}.")
    if not b.get("outside"):
        out.append("How it can look:\n" + "\n".join(f"- {n}: {LOOKS[n]['is']}" for n in b.get("looks", COMMON)))
    return "\n".join(out)


def options(place):
    b = PLACES[place]
    return list(dict.fromkeys(n for part in (*b["usual"], *b["sometimes"], *b.get("on", [])) for n in part.split("|")))


def shape(place, form, rows, used=()):
    """What he fills in to design a place. The looks he had there lately are left out."""
    more = {"b_special": rows({"type": "string", "enum": options(place)}, 2, 4)}
    if PLACES[place].get("outside"):
        return form(a_whose={"type": "string", "maxLength": 90}, **more, c_season=list(dict.fromkeys(PLACES[place].get("seasons", SEASONS))), d_time=PLACES[place].get("times", list(TIMES)))
    return form(a_whose={"type": "string", "maxLength": 90}, **more, c_look=[n for n in PLACES[place].get("looks", COMMON) if n not in used] or PLACES[place].get("looks", COMMON))


def request(place, question, said):
    fields = '- "b_special": 2 to 4 things of the blueprint that this one has.\n' + (
        '- "c_season" and "d_time": when the story happens.' if PLACES[place].get("outside") else '- "c_look": how it looks.')
    return KIND.format(place=place, question=question, said=" ".join(said)[:600], blueprint=told(place), fields=fields)


def shift(colour, r, much=1.0):
    """The same colour as mixed by somebody else."""
    h, l, s = colorsys.rgb_to_hls(*(int(colour[n:n + 2], 16) / 255 for n in (1, 3, 5)))
    h, l, s = (h + r.uniform(-.018, .018) * much) % 1, min(.97, max(.06, l + r.uniform(-.045, .045) * much)), min(1, max(0, s * r.uniform(.85, 1.15)))
    return "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb(h, l, s))


def apart(a, b):
    return sum(abs(int(a[n:n + 2], 16) - int(b[n:n + 2], 16)) for n in (1, 3, 5))


def without(names, avoid):
    """What the story itself brings does not stand there a second time."""
    gone = {SAME.get(n, n) for n in avoid} | set(avoid)
    out = []
    for name in names:
        left = [n for n in name.split("|") if n not in gone and not gone & {PARTS[n].get(k) for k in ("thing", "beast", "picture")}]
        if left:
            out.append("|".join(left))
    return out


def piece(name, r):
    part = PARTS[name]
    made = {"part": name, "at": part["at"], "seed": r.randrange(1, 9999), **{k: round(r.uniform(*part[k]), 3) for k in ("w", "h", "d", "y") if k in part}}
    return made | {k: part[k] for k in ("thing", "beast", "picture") if k in part}


def chosen(b, r, wants, avoid, most):
    """What stands there: all that must, most of what one expects, a few surprises, and what he asked for."""
    pick = lambda name: next((n for n in name.split("|") if n in wants), None) or r.choice(name.split("|"))
    must = [pick(n) for n in without(b["must"], avoid)]
    usual = [pick(n) for n in without(b["usual"], avoid)]
    rare = [pick(n) for n in without(b["sometimes"], avoid)]
    r.shuffle(usual)
    r.shuffle(rare)
    asked = [w for w in wants if w in options_of(b) and w in without([w], avoid)]
    rest = [n for n in usual if r.random() < .8] + rare[:r.randint(1, 4)]
    more = list(dict.fromkeys([*asked, *rest]))
    return must, [n for n in more if n not in must or n in ("goods shelf", "bookcase")][:most]


def options_of(b):
    return {n for part in (*b["usual"], *b["sometimes"], *b.get("on", [])) for n in part.split("|")}


def room(place, r, look, wants, avoid):
    b, style = PLACES[place], LOOKS[look]
    colours = {k: shift(r.choice(style[k]), r) for k in ("wall", "top", "wood", "metal", "trim", "cloth")}
    others = [c for c in style["cloth"] if apart(c, colours["cloth"]) > 90] or style["cloth"]
    colours["cloth2"] = shift(r.choice(others), r)
    fronts = [c for c in style["front"] if apart(c, colours["wall"]) > 70] or style["front"]
    colours["front"] = shift(r.choice(fronts), r)
    colours["wall2"] = shift(r.choice([c for c in style["wall"] if apart(c, colours["wall"]) > 40] or style["trim"]), r)
    colours["floor"] = shift(r.choice(style["wood"] if r.random() < .6 else [*style["top"], *style["wood"]]), r)
    best = None
    for _ in range(60):  # A few tries, and the one that fits best is built.
        must, more = chosen(b, r, wants, avoid, 9)
        tried = arrange(must, more, r, bool(b.get("row")))
        if tried and (best is None or tried[0] > best[0]):
            best = tried
    _, pieces, holder = best
    if holder:
        thing = [round(holder["spot"], 3), holder["top"], round(holder["z"] + (.1 if holder["at"] == "wall" and not PARTS[holder["part"]].get("front") else 0), 3)]
        if PARTS[holder["part"]].get("front"):  # On a bed, near its foot.
            thing[2] = round(WALL + holder["d"] - .5, 3)
    else:
        thing = [.55, 0, 0]
    small = without(b.get("on", []), avoid)
    small = [n for n in wants if n in small] + r.sample(small, len(small))
    for top in [p for p in pieces if PARTS[p["part"]].get("holds") and not PARTS[p["part"]].get("lie")]:
        x = top["x"] - top["w"] / 2 + .06
        while small and x < top["x"] + top["w"] / 2 - .1:
            new = piece(small.pop(0), r)
            if holder is top and x + new["w"] > thing[0] - .27 and x < thing[0] + .27:  # Room for what the story is about.
                x = thing[0] + .27
            if x + new["w"] > top["x"] + top["w"] / 2 - .02:
                break
            pieces.append({**new, "x": round(x + new["w"] / 2, 3), "y": top["top"], "z": round(top["z"] - (.08 if top["at"] == "wall" else -.02), 3), "turn": round(r.uniform(-.35, .35), 2)})
            x += new["w"] + r.uniform(.03, .3)
    lie = next((p for p in pieces if PARTS[p["part"]].get("lie")), None)
    made = {"place": place, "own": b.get("own", 0), "look": look, "wall": r.choice(b.get("walls", style["walls"])), "floor": r.choice(b.get("floors", style["floors"])), "high": round(r.uniform(2.8, 3.35), 2), "beams": "walls" not in b and r.random() < style["beams"],
            "low": r.random() < .3, "view": r.choice(["hills", "city", "hills", "wood"]), "colours": colours, "pieces": pieces, "stand": [round(r.uniform(-.56, -.44), 2), round(r.uniform(-.12, .08), 2)], "thing": thing}
    if lie:
        made["lie"] = [lie["x"], round(lie["top"] + (.0 if PARTS[lie["part"]].get("front") else .1), 2), round(WALL + 1.28, 2) if PARTS[lie["part"]].get("front") else round(lie["z"] + .15, 2), 0 if PARTS[lie["part"]].get("front") else 1.5708]
    made["cam"] = {"at": [round(r.uniform(-.3, .5), 2), round(r.uniform(1.65, 2.25), 2), round(r.uniform(5.3, 6.0), 2)], "look": [round(r.uniform(.06, .2), 2), round(r.uniform(1.12, 1.24), 2), -.8]}
    return made


def arrange(must, more, r, row):
    """One try: [how good it is, the pieces, the one that carries what the story is about]."""
    all_ = [piece(n, r) for n in must] + [{**piece(n, r), "extra": 1} for n in more]
    floor = [p for p in all_ if p["at"] == "wall"]
    middle = next((p for p in all_ if p["at"] == "middle"), None)
    score, out = 0.0, []
    for p in floor:
        p["top"] = PARTS[p["part"]].get("top", p["h"])
    front = next((p for p in floor if PARTS[p["part"]].get("front")), None)
    if front:  # A bed comes far into the room, so it stands on the right, and nobody walks through it.
        middle, front["x"] = None, round(max(.13 + front["w"] / 2, r.uniform(.78, .98)), 3)
        floor.remove(front)
        floor = [p for p in floor if p["d"] < 1]
    beside = [p for p in floor if front and front["part"] in PARTS[p["part"]].get("beside", ())]
    spans = [[LEFT, RIGHT]] if not front else [[LEFT, front["x"] - front["w"] / 2 - .03], [front["x"] + front["w"] / 2 + .03, RIGHT]]
    r.shuffle(floor)
    floor.sort(key=lambda p: (p not in beside, "extra" in p))
    rows = [[] for _ in spans]
    for p in floor:
        for n in sorted(range(len(spans)), key=lambda n: r.random()):
            if sum(q["w"] for q in rows[n]) + p["w"] <= spans[n][1] - spans[n][0]:
                rows[n].append(p)
                break
        else:
            if "extra" not in p:
                return None
    for n, (span, line) in enumerate(zip(spans, rows)):
        ends = [p for p in line if PARTS[p["part"]].get("end")]
        inner = [p for p in line if p not in ends]
        r.shuffle(inner)
        line = ends[:1] + inner + ends[1:] if r.random() < .5 else ends[1:] + inner + ends[:1]
        if beside:  # Right at the bed.
            line = ([p for p in line if p not in beside] + [p for p in line if p in beside]) if n == 0 else ([p for p in line if p in beside] + [p for p in line if p not in beside])
        free = span[1] - span[0] - sum(p["w"] for p in line)
        gap = 0.0 if row else min(.4, free / max(1, len(line))) * r.uniform(.25, 1)
        x = span[0] + (free - gap * (len(line) - 1)) * (r.uniform(.25, .75) if not front else 1 if n == 0 else 0)
        for p in line:
            p["x"] = round(x + p["w"] / 2, 3)
            x += p["w"] + gap
        out += line
    if front:
        out.append(front)
    for p in out:
        p["z"], p["y"] = round(WALL + p["d"] / 2 + .02, 3), 0
        if "extra" not in p:
            score -= 2 * max(0, abs(p["x"] - .1) - 1.35)
    score += min(3.6, sum(p["w"] for p in out)) * .5
    holders = [p for p in out if PARTS[p["part"]].get("holds")]
    if middle:
        middle.update(x=round(r.uniform(.62, .82), 3), z=round(r.uniform(-.75, -.4), 3), y=0, turn=round(r.uniform(-.12, .12), 2), top=middle["h"])
        out.append(middle)
        middle["spot"] = middle["x"] - .02
        holder = middle
    else:
        holder = min(holders, key=lambda p: abs(p["x"] - .6), default=None)
        if holder:
            holder["spot"] = min(max(.55, holder["x"] - holder["w"] / 2 + .28), holder["x"] + holder["w"] / 2 - .28)
            score -= 2.5 * abs(holder["spot"] - .55) + (2 if holder["w"] < .56 else 0)
        else:
            score -= .5
    # On the wall, above what is not that high, and most of all above what it belongs to.
    taken = [[p["x"] - p["w"] / 2, p["x"] + p["w"] / 2, 0, p["h"]] for p in out if p["at"] == "wall"]
    up = sorted([p for p in all_ if p["at"] == "up"], key=lambda p: (not PARTS[p["part"]].get("over"), "extra" in p, -p["w"]))
    for p in up:
        under = [q["x"] for q in out if q["part"] in PARTS[p["part"]].get("over", ())]
        spots = under + ([] if under and p["part"] in ("hood", "monitor") else [x for x in (r.uniform(-1.55, 1.7) for _ in range(40)) if not p.get("beast") or abs(x - .1) > .95])
        if p["part"] in ("hood", "monitor") and not under:
            continue
        for x in spots:
            side = p["w"] / 2 + (.2 if "window" in p["part"] else 0)  # The curtains.
            mine = [x - side, x + side, p["y"] - p["h"] / 2, p["y"] + p["h"] / 2]
            if mine[0] < LEFT or mine[1] > RIGHT or any(mine[0] < t[1] + .06 and mine[1] > t[0] - .06 and mine[2] < t[3] + .05 and mine[3] > t[2] - .05 for t in taken):
                continue
            taken.append(mine)
            out.append({**p, "x": round(x, 3), "z": WALL})
            score += .35 if x in under else .15
            break
        else:
            score -= 0 if "extra" in p else 3
    spots = [(-1.3, -1.05), (1.42, -1.0)] if not (front and front["x"] + front["w"] / 2 > 1.2) else [(-1.3, -1.05)]
    r.shuffle(spots)
    for p in [p for p in all_ if p["at"] == "corner"]:
        if middle and spots and spots[-1][0] > 0 and middle["x"] + middle["w"] / 2 + p["w"] / 2 > 1.4:
            spots.pop()
        if not spots:
            score -= 0 if "extra" in p else 1.5
            continue
        x, z = spots.pop()
        out.append({**p, "x": round(x + r.uniform(-.08, .08), 3), "y": 0, "z": round(z + r.uniform(-.1, .1), 3), "turn": round((-1 if x > 0 else 1) * r.uniform(.1, .7), 2)})
        score += .2
    for p in all_:
        if p["at"] == "rug":
            out.append({**p, "x": round(r.uniform(-.1, .4), 2), "y": 0, "z": round(r.uniform(-.15, .2), 2), "turn": round(r.uniform(-.1, .1), 2)})
        elif p["at"] == "ceiling":
            sign = next((q["x"] for q in out if q["part"] == "shop sign"), None)
            out.append({**p, "x": round(r.uniform(.2, .9) * (r.choice([-1, 1, 1]) if sign is None else -1 if sign > 0 else 1), 2), "z": round(r.uniform(-1.5, -.9), 2)})
    return score, out, holder


def outside(place, r, season, hour, wants, avoid):
    b, tones = PLACES[place], SEASONS[season]
    must, more = chosen(b, r, wants, avoid, 8)
    if season == "winter":  # Nothing blooms in the snow, and the trees are bare.
        must, more = ([r.choice(["bare tree", "fir"]) if "tree" in n and n != "tree stump" else n for n in names if n not in ("flower bed", "mushrooms", "vegetable rows", "high grass", "roof garden", "picnic cloth", "duck")] for names in (must, more))
    pieces, taken = [], [[-1.0, 1.15, -.45, 1.5]]  # Where people act stays free.
    seat = None
    all_ = [piece(n, r) for n in must] + [{**piece(n, r), "extra": 1} for n in more]
    rows = [p for p in all_ if p["at"] == "row"]
    if rows:
        x = -5.5 + r.uniform(-1, 0)
        first = [p["part"] for p in rows]
        while x < 5.5:
            p = rows.pop(0) if rows else piece(r.choice(first), r)
            pieces.append({**p, "x": round(x + p["w"] / 2, 2), "y": 0, "z": -5.4})
            x += p["w"] + r.choice([0, 0, 0, .7])
    for p in all_:
        at, w = p["at"], p["w"]
        if at == "row":
            continue
        if at == "line":
            pieces.append({**p, "x": 0, "y": 0, "z": round(r.uniform(-3.2, -2.7), 2)})
            continue
        if at in ("kerb", "road"):
            pieces.append({**p, "x": round(r.uniform(-1.2, 1.2), 2), "y": 0, "z": -2.9 if at == "kerb" else -3.9})
            continue
        if at == "seat":
            if seat is None and r.random() < .75 or p["part"] in wants and seat is None:
                seat = {**p, "x": round(r.uniform(.55, .68), 2), "y": 0, "z": round(r.uniform(-.4, -.2), 2), "turn": round(r.uniform(-.2, .2), 2)}
                pieces.append(seat)
            continue
        for _ in range(40):
            if at == "far":
                z = r.uniform(-13, -8.5)
                x = r.uniform(-1, 1) * 2.6
            elif at == "back":
                z = r.uniform(-2.5, -1.75) if PARTS[p["part"]].get("near") else r.uniform(-4.8, -2.4)
                x = r.uniform(-1, 1) * (1.15 + abs(z) * .24)
            else:
                z = r.uniform(-1.6, -.9)
                x = r.choice([-1, 1]) * r.uniform(1.0, 1.35)
            if b.get("road") and at == "back":
                z = r.uniform(-1.9, -1.5)
            deep = min(w, 1.2) * .5
            mine = [x - w / 2, x + w / 2, z - deep, z + deep]
            if any(mine[0] < t[1] and mine[1] > t[0] and mine[2] < t[3] and mine[3] > t[2] for t in taken):
                continue
            taken.append(mine)
            pieces.append({**p, "x": round(x, 2), "y": p.get("y", 0), "z": round(z, 2), "turn": round(r.uniform(-.5, .5), 2)})
            break
    sky = [shift(c, r, .8) for c in TIMES[hour]]
    ground = r.choice(b["ground"])
    return {"place": place, "outside": 1, "own": b.get("own", 0), "season": season, "time": hour, "sky": sky, "ground": ground, "tones": {"leaf": [shift(c, r, .6) for c in tones["leaf"]], "grass": [shift(c, r, .5) for c in b.get("grass", tones["grass"])]},
            "road": b.get("road", 0), "dry": "grass" in b, "water": b.get("water", 0), "path": r.random() < b.get("path", 0) and {"x": round(r.uniform(-.9, .9), 2), "bend": round(r.uniform(-1.6, 1.6), 2), "w": round(r.uniform(.8, 1.4), 2)},
            "far": [{"kind": r.choice(b["far"]) if n else b["far"][0] if r.random() < .5 else r.choice(b["far"]), "seed": r.randrange(1, 9), "h": round(r.uniform(.8, 1.3), 2)} for n in range(2)],
            "air": r.sample(b["air"], min(len(b["air"]), r.randint(1, 2))), "colours": {"wood": shift(r.choice(["#b07a45", "#8a6a4a", "#dda866", "#6b4226"]), r), "wall": shift(r.choice(["#e9dcc0", "#d99a7a", "#a85a42", "#cfd8d2", "#e3b86a", "#8fa9b3"]), r),
            "wall2": shift(r.choice(["#c98f7a", "#8d9a8a", "#d9c8a0", "#7f8f9f"]), r), "front": shift(r.choice(["#b5342a", "#3f6f6a", "#38536b", "#e2a93a", "#6d2f3a"]), r), "roof": shift(r.choice(["#8f3f2f", "#5a4a44", "#4f5f68", "#a8623a"]), r),
            "cloth": shift(r.choice(["#e0523a", "#2f7f9f", "#f0b83a", "#4f9a6a"]), r), "cloth2": "#f7f3ea", "metal": shift(r.choice(["#2d322f", "#6b7584", "#8d8172"]), r), "trim": "#f0e9da"},
            "pieces": pieces, "stand": [round(r.uniform(-.54, -.44), 2), round(r.uniform(-.05, .08), 2)], "thing": [seat["x"], seat["h"], seat["z"]] if seat else [.55, 0, round(r.uniform(-.15, .05), 2)],
            "cam": {"at": [round(r.uniform(-.4, .7), 2), round(r.uniform(1.6, 2.3), 2), round(r.uniform(5.7, 6.4), 2)], "look": [.08, round(r.uniform(1.25, 1.45), 2), -.8]}}


WEATHER = {"rain": ("dark cloud", "falling rain"), "snow": ("dark cloud", "falling snow")}  # What hangs in the sky and falls from it. Every style draws it its own way.


def pictures(sets):
    """The painted pictures that stand in these places: the camels of a desert, the ferris wheel of an amusement park."""
    return sorted({p.get("picture") or p["beast"] for made in sets.values() for p in made["pieces"] if p.get("picture") or p.get("beast")})


def plan(place, seed, wish=None, avoid=(), used=()):
    """The plan of one place. seed: the same one gives the same place. wish: what he filled in. avoid: what the story brings along itself. used: the looks it had lately."""
    r, wish = random.Random(f"{seed}|{place}"), wish or {}
    wants = [w for w in wish.get("b_special", []) if w in PARTS]
    wish = {k: v for k, v in wish.items() if k not in ("c_season", "d_time") or v in (*SEASONS, *TIMES)}  # A season that does not exist is left to chance.
    if PLACES[place].get("outside"):
        return outside(place, r, wish.get("c_season") or r.choice(PLACES[place].get("seasons") or list(SEASONS)[:3] * 3 + ["winter"]), wish.get("d_time") or r.choice(PLACES[place].get("times") or list(TIMES)), wants, avoid)
    looks = [n for n in PLACES[place].get("looks", COMMON) if n not in used] or PLACES[place].get("looks", COMMON)
    return room(place, r, wish.get("c_look") or r.choice(looks), wants, avoid)


class Rooms:
    """Remembers how his places looked lately, so that the next film gets another one."""

    def __init__(self, folder):
        self.file = Path(folder) / "rooms.json"
        try:
            self.had = {k: v for k, v in json.loads(self.file.read_text(encoding="utf-8")).items() if isinstance(v, list)}
        except (OSError, ValueError, AttributeError):
            self.had = {}

    def used(self, place):
        return self.had.get(place, [])[-max(1, len(PLACES[place].get("looks", COMMON)) // 2):] if not PLACES[place].get("outside") else []

    def design(self, places, question, lines, avoid, ask=None):
        """One plan for every place of a film that has a blueprint. ask(request, shape) lets him choose. Without it, chance does."""
        sets, seed = {}, f"{question}|{time.time_ns()}"
        for place in dict.fromkeys(p for p in places if p in PLACES):
            wish, used = None, self.used(place)
            if ask:
                wish = ask(place, request(place, question, lines.get(place, [])), used)
            sets[place] = made = plan(place, seed, wish, avoid.get(place, ()), used)
            made["whose"] = " ".join(re.sub(r"[^\w ,.'-]", " ", str((wish or {}).get("a_whose", ""))).split())
            if not made.get("outside"):
                self.had[place] = [*self.had.get(place, []), made["look"]][-6:]
        try:
            self.file.write_text(json.dumps(self.had), encoding="utf-8")
        except OSError:
            pass  # Then he may repeat himself once.
        return sets
