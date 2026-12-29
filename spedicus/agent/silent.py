"""Makes stories without words: animals act them out, and only music plays until the voice at the end asks to subscribe.

A small model that has to invent such a story from nothing loses the thread. So it is the casting director: it chooses who, where, what for
and what goes wrong, each from a short menu that is new every time. The program knows how such a story is built. Somebody wants something and
cannot have it, every try fails in its own way, what failed comes back as the answer, and it takes two. stage/tale.js performs it.
"""
import json
import random
import re
from pathlib import Path

from . import cartoon, explain, places, realistic, shorts, sound, styles

# What the user says who wants one.
ASKED = re.compile(r"\b(without|with no|no|not (really )?any) (any )?(words?|talking|voice ?over|voice|narrat\w+|speech|dialogue?)\b|\bword ?less|\bsilent (film|movie|story|cartoon|video|short)|\b(just|only|music[- ]only)( some| the| with)* music\b|\bmusic[- ]only\b", re.I)
SMALL = "mouse rat hamster hedgehog squirrel frog chick bird duck rabbit cat snail turtle crab dove pigeon chicken otter penguin raccoon skunk".split()
MIDDLE = "octopus dog fox pig sheep goat monkey koala sloth capybara beaver badger goose rooster owl swan flamingo seal turkey boar wolf panda robot snowman kangaroo eagle parrot".split()
LARGE = "elephant giraffe bear lion tiger cow horse camel dinosaur dragon crocodile shark whale zebra deer ox griffin gorilla ostrich leopard".split()
ACTORS = [n for n in [*SMALL, *MIDDLE, *LARGE] if (realistic.READY / f"{n}.webp").is_file()]
LEFT = "crab crocodile dolphin fish goldfish tropical_fish blowfish whale shark snail kangaroo turtle lobster honeybee lady_beetle ant".replace("_", " ").split()  # They look to the left in their pictures.
BABIES = ["chick", "duck", "turtle", "penguin", "crocodile", "dinosaur", "dragon", "owl", "snail", "ostrich"]
SCARY = ["ghost", "dragon", "monster", "robot", "dinosaur", "wolf", "slime", "bear", "shark"]
TREATS = ["cookie", "birthday cake", "honey pot", "slice of pizza", "doughnut", "ice cream", "banana", "red apple", "cheese wedge", "strawberry", "watermelon", "hamburger", "pear", "cherries", "pineapple", "peach", "hot dog", "carrot", "chocolate bar"]
GIFTS = ["teddy bear", "umbrella", "soccer ball", "basketball", "running shoe", "top hat", "drum", "guitar", "broom", "sock", "crown", "radio", "balloon", "flower", "wrapped present", "candle"]
STEPS = {"soccer ball": "rolls", "watermelon": "rolls", "package": "breaks", "pumpkin": "breaks", "snowman": "melts", "balloon": "explodes", "chair": "breaks", "mushroom": "breaks", "basketball": "rolls", "bucket": "breaks", "wastebasket": "breaks", "birthday cake": "splashes", "drum": "breaks"}
RIDES = {"rocket": "explodes", "helicopter": "breaks", "airplane": "breaks", "balloon": "explodes", "broom": "breaks", "umbrella": "breaks", "cloud": "floats away"}
WEIGHTS = {"rock": "rolls", "pumpkin": "rolls", "snowman": "melts", "oil drum": "rolls", "package": "breaks"}
NOISY = ["drum", "guitar", "radio", "bell", "alarm clock", "television", "vacuum cleaner"]
HIDING = ["pumpkin", "rock", "potted plant", "package", "evergreen tree", "castle", "snowman", "bathtub"]
BREAKS = {"teddy bear": "breaks", "guitar": "breaks", "balloon": "explodes", "drum": "breaks", "radio": "breaks", "birthday cake": "splashes", "umbrella": "breaks", "kite": "breaks", "doughnut": "breaks"}
TINY_SCARE = ["mouse", "spider", "butterfly", "snail", "chick", "frog"]
GROUNDS = {"beach": "palm tree", "park": "deciduous tree", "garden": "deciduous tree", "forest": "evergreen tree", "farm": "deciduous tree"}
TALL = {**dict.fromkeys(GROUNDS.values(), 1010), "rocket": 430, "helicopter": 330, "airplane": 300, "balloon": 340, "snowman": 400, "pumpkin": 330, "castle": 640, "bathtub": 380, "package": 300, "rock": 320, "potted plant": 520, "evergreen tree": 900,
        "egg": 300, "nest": 230, "cloud": 260, "umbrella": 300, "guitar": 330, "broom": 380, "chair": 360, "teddy bear": 280, "wrapped present": 270, "candle": 270, "vacuum cleaner": 430}
# How long each performance in stage/tale.js takes, what is heard in it and when, and how it reads. {a} does it, {b} is the thing, {c} the other one.
ACTS = {
    "walks in": (3.0, [("pop", 2.0)], "{a} walks along."), "finds": (3.2, [("ding", 1.4)], "{a} finds {b}."), "wants": (3.0, [("pop", .4)], "{a} wants {b}."), "sees up high": (3.4, [("ding", 1.0)], "{a} sees {b} high up on {p}."),
    "jumps for": (4.0, [("whoosh", .7), ("whoosh", 1.35), ("whoosh", 2.05), ("thud", 2.7)], "{a} jumps for {b} and cannot reach it."), "climbs on": (3.9, [("pop", .65), ("creak", 1.3), ("*", 2.2), ("thud", 2.75)], "{a} climbs on {b}, and it {h}."),
    "throws": (3.4, [("whoosh", .7), ("thud", 1.4), ("thud", 2.05)], "{a} throws {b}, and it comes back down on its head."), "rides": (4.1, [("zoom", .5), ("*", 2.3), ("fall", 2.42)], "{a} flies up on {b}, and it {h}."),
    "pushes": (3.4, [("creak", .7), ("*", 2.0)], "{a} pushes {b}, and it {h}."), "eats": (3.0, [("snap", .8), ("snap", 1.3), ("snap", 1.8)], "{a} eats {b}."), "builds": (3.2, [("pop", .3), ("pop", .8), ("pop", 1.3), ("ding", 2.2)], "{a} builds {b}."), "waits": (3.2, [], "{a} waits all day."), "cries": (3.2, [("stop", .2)], "{a} sits down and cries."),
    "meets": (3.0, [("pop", 1.45)], "{c} comes along."), "gives": (3.6, [("whoosh", 1.4), ("ding", 2.1)], "{a} gives {b} to {c}."), "gets it with": (4.2, [("pop", 1.25), ("ding", 2.4)], "{c} carries {a}, and {a} reaches {b} at last."),
    "shares": (3.4, [("snap", .5), ("ding", 1.5)], "{a} shares {b} with {c}."), "hugs": (3.0, [("ding", 1.1)], "{a} and {c} hug."), "leaves": (3.0, [], "{a} walks away."), "chases": (3.4, [("whoosh", .2), ("whoosh", 1.7)], "{a} chases {c}."),
    "hides": (3.4, [("whoosh", .1)], "{a} hides behind {b}."), "dances": (3.8, [("pop", .5), ("pop", 1.4), ("pop", 2.3)], "They dance around {b}."), "sleeps": (3.2, [], "{a} falls asleep."), "watches": (3.3, [("*", 1.0)], "{a} watches how {b} {h}."),
    "carries": (3.2, [], "{a} carries {b} around."), "catches": (3.4, [("ding", 1.2)], "{a} catches {b}."), "hatches": (3.7, [("snap", .2), ("snap", .6), ("snap", 1.1), ("ding", 1.4)], "The egg cracks open, and {c} looks out."),
    "fights over": (3.7, [("creak", .7), ("*", 2.1), ("thud", 2.4)], "{a} and {c} pull at {b}, and it {h}."), "steals": (3.4, [("creak", .5), ("pop", 1.5), ("whoosh", 1.75)], "{a} sneaks up and runs away with {b}."), "shades": (3.4, [("whoosh", 1.0), ("ding", 1.7)], "{a} holds {b} over {c}, so that the sun cannot get there."), "laughs": (2.6, [], "{a} laughs."), "is scared of": (3.0, [("shake", .5)], "{a} is scared of {o}."),
    "is cut off from": (3.6, [("ding", .6), ("whoosh", 1.2), ("thud", 1.75)], "{a} finds {b}, and {c} lands on top of it."),
}
MADE_BY = cartoon.MADE_BY
EYES = json.loads((Path(__file__).with_name("stage") / "eyes.json").read_text(encoding="utf-8"))  # {who: [[x, y, how large] of each eye]}, as parts of the picture.


def bare(idea):
    """What the story is about, without the wish that nobody speaks in it."""
    return " ".join(re.sub(r"\b(make|create|do|film)( me)?\b|\b(an?|the|another|new)?\s*(animated |animation )?\b(video|cartoon|film|movie|story|short|animation)\b", " ", ASKED.sub(" ", idea), flags=re.I).split()).strip(" .,:;")


def an(name):
    return f"{'some' if name == 'cherries' else 'an' if name[0] in 'aeiou' else 'a'} {name}"


class Beat(dict):
    def __init__(self, who, does, what="", to="", perch="", happens="", mood="", tune="curious", place=0):
        super().__init__(who=who, does=does, what=what, to=to, perch=perch, happens=happens, mood=mood, tune=tune, place=place)


def kind_one(c):
    """What did not help the star is what somebody else has been crying for. Together they reach what one alone could not."""
    s, f, w, p, gift = c["star"], c["friend"], c["wish"], GROUNDS[c["place"]], c["thrown"]
    tries = [Beat(s, "jumps for", w, perch=p, tune="upbeat"), Beat(s, "climbs on", c["step"], happens=STEPS[c["step"]], tune="upbeat"), Beat(s, "throws", gift, tune="upbeat"), Beat(s, "rides", c["ride"], happens=RIDES[c["ride"]], tune="tense")]
    return [Beat(s, "walks in"), Beat(s, "sees up high", w, perch=p), Beat(s, "wants", w), *tries, Beat(s, "cries", tune="sad"), Beat(s, "meets", to=f, tune="sad"), Beat(f, "wants", gift, mood="sad", tune="sad"),
            Beat(s, "gives", gift, f, tune="calm"), Beat(s, "gets it with", w, f, perch=p, tune="upbeat"), Beat(s, "shares", w, f, tune="upbeat"), Beat(s, "hugs", to=f, tune="upbeat"), Beat(s, "sees up high", c["next"], perch=p, tune="curious")]


def rivals(c):
    """Both want the same thing, and because neither lets go nobody has it. What one of them had all along makes it good again."""
    s, f, w = c["star"], c["friend"], c["wish"]
    return [Beat(f, "carries", c["treat"]), Beat(s, "finds", w), Beat(s, "dances", w, tune="upbeat"), Beat(s, "meets", to=f), Beat(f, "wants", w), Beat(s, "chases", w, f, tune="tense"), Beat(s, "fights over", w, f, happens=BREAKS[w], tune="tense"),
            Beat(s, "cries", tune="sad"), Beat(f, "wants", s, mood="sad", tune="sad"), Beat(f, "gives", c["treat"], s, tune="calm"), Beat(s, "shares", c["treat"], f, tune="upbeat"), Beat(s, "hugs", to=f, tune="upbeat"), Beat(s, "finds", c["next"], tune="curious")]


def strange_egg(c):
    """The star takes an egg for a ball and a chair. When a baby comes out and calls the star its mother, the star runs from it, and then misses it."""
    s, b = c["star"], c["baby"]
    return [Beat(s, "walks in", "egg"), Beat(s, "finds", "egg"), Beat(s, "climbs on", "egg", happens="rolls", tune="upbeat"), Beat(s, "carries", "egg", tune="upbeat"), Beat(s, "sleeps", tune="calm"), Beat(s, "hatches", "egg", b, tune="tense"), Beat(b, "wants", s, tune="calm"),
            Beat(s, "is scared of", to=b, tune="tense"), Beat(s, "leaves", mood="glad", tune="tense"), Beat(b, "cries", tune="sad"), Beat(s, "waits", place=1, tune="sad"), Beat(s, "wants", b, mood="sad", place=1, tune="sad"),
            Beat(b, "cries", tune="sad"), Beat(b, "meets", to=s, tune="calm"), Beat(s, "hugs", to=b, tune="upbeat"), Beat(s, "dances", c["radio"], b, tune="upbeat"), Beat(s, "finds", "nest", tune="curious")]


def lonely_monster(c):
    """Everybody runs from the monster. The star hides as well, sees it cry, and finds out what it wants."""
    s, m, t = c["star"], c["monster"], c["gift"]
    return [Beat(s, "walks in", tune="curious"), Beat(s, "is scared of", to=m, tune="tense"), Beat(s, "hides", c["hiding"], tune="tense"), Beat(m, "cries", tune="sad"), Beat(m, "wants", t, mood="sad", tune="sad"), Beat(s, "wants", t, tune="curious"),
            Beat(s, "finds", t, tune="curious"), Beat(s, "gives", t, m, tune="calm"), Beat(m, "dances", t, s, tune="upbeat"), Beat(m, "hugs", to=s, tune="upbeat"), Beat(m, "is scared of", to=c["scare"], tune="tense"), Beat(s, "laughs", tune="upbeat")]


def melting_friend(c):
    """The star builds itself a friend, and the sun takes it away. The second time the star has learned something, and that is what makes one cry."""
    s, f, w = c["star"], "snowman", c["next"]
    return [Beat(s, "walks in", mood="sad", tune="sad"), Beat(s, "builds", f, tune="curious"), Beat(s, "gives", c["hat"], f, tune="calm"), Beat(s, "dances", c["radio"], f, tune="upbeat"), Beat(s, "sleeps", tune="calm"),
            Beat(s, "watches", f, happens="melts", tune="tense"), Beat(s, "cries", tune="sad"), Beat(s, "wants", f, mood="sad", tune="sad"), Beat(s, "builds", f, mood="glad", tune="curious"), Beat(s, "finds", c["shade"], tune="curious"),
            Beat(s, "shades", c["shade"], f, tune="calm"), Beat(s, "waits", tune="calm"), Beat(s, "hugs", to=f, tune="upbeat"), Beat(f, "gives", w, s, tune="upbeat"), Beat(s, "laughs", tune="upbeat")]


def little_thief(c):
    """Somebody steals the star's food. It hides to catch the thief, runs after it, and finds out whom the food is for."""
    s, f, b, one, two = c["star"], c["friend"], c["baby"], c["wish"], c["treat"]
    return [Beat(s, "carries", one, tune="upbeat"), Beat(s, "sleeps", tune="calm"), Beat(f, "steals", one, tune="tense"), Beat(s, "wants", one, tune="curious"), Beat(s, "finds", two, tune="curious"), Beat(s, "hides", c["hiding"], tune="tense"),
            Beat(f, "steals", two, tune="tense"), Beat(s, "chases", to=f, tune="tense"), Beat(b, "cries", place=1, tune="sad"), Beat(f, "gives", two, b, place=1, tune="calm"), Beat(s, "finds", b, place=1, tune="calm"),
            Beat(s, "gives", c["next"], b, place=1, tune="calm"), Beat(f, "hugs", to=s, place=1, tune="upbeat"), Beat(c["scare"], "steals", c["next"], place=1, tune="tense"), Beat(s, "laughs", place=1, tune="upbeat")]


def big_race(c):
    """The slow one and the fast one run for the same prize. The fast one laughs, eats and sleeps, and the slow one just goes on."""
    s, f, w, t = c["star"], c["friend"], c["wish"], c["treat"]
    return [Beat(f, "wants", w), Beat(s, "meets", to=f, tune="curious"), Beat(s, "wants", w), Beat(f, "laughs", tune="upbeat"), Beat(s, "chases", to=f, tune="tense"), Beat(f, "finds", t, tune="curious"), Beat(f, "eats", t, tune="upbeat"),
            Beat(f, "sleeps", tune="calm"), Beat(s, "walks in", w, place=1, tune="curious"), Beat(s, "finds", w, place=1, tune="upbeat"), Beat(s, "dances", w, place=1, tune="upbeat"), Beat(s, "meets", to=f, place=1, tune="tense"), Beat(f, "cries", place=1, tune="sad"),
            Beat(s, "shares", w, f, place=1, tune="calm"), Beat(s, "hugs", to=f, place=1, tune="upbeat"), Beat(c["scare"], "steals", w, place=1, tune="tense")]


def long_swap(c):
    """Everybody has what somebody else wants. The star's old thing is laughed at once, and is worth the world to the next one, and so it goes back all the way to the treat."""
    s, f, b, old, w, gift = c["star"], c["friend"], c["baby"], c["thrown"], c["wish"], c["gift"]
    return [Beat(f, "carries", w, tune="upbeat"), Beat(s, "finds", old), Beat(s, "wants", w), Beat(s, "gives", old, f, tune="upbeat"), Beat(f, "throws", old, tune="upbeat"), Beat(f, "wants", gift, mood="sad", tune="sad"),
            Beat(b, "carries", gift, place=1), Beat(b, "wants", old, mood="sad", place=1, tune="sad"), Beat(s, "gives", old, b, place=1, tune="calm"), Beat(b, "gives", gift, s, place=1, tune="upbeat"),
            Beat(s, "gives", gift, f, tune="calm"), Beat(f, "shares", w, s, tune="upbeat"), Beat(s, "hugs", to=f, tune="upbeat"), Beat(s, "dances", old, b, place=1, tune="upbeat")]


def noisy_neighbour(c):
    """The star wants to sleep, and somebody makes noise wherever it goes. It takes the noise away, and now it is so quiet that the star is lonely."""
    s, f, n = c["star"], c["friend"], c["noise"]
    return [Beat(s, "sleeps", tune="calm"), Beat(f, "dances", n, tune="upbeat"), Beat(s, "wants", "bed", tune="curious"), Beat(s, "hides", c["hiding"], place=1, tune="tense"), Beat(f, "carries", n, place=1, tune="upbeat"), Beat(s, "steals", n, place=1, tune="tense"),
            Beat(s, "waits", tune="calm"), Beat(s, "wants", f, mood="sad", tune="sad"), Beat(f, "cries", place=1, tune="sad"), Beat(s, "gives", n, f, place=1, tune="calm"), Beat(s, "dances", n, f, place=1, tune="upbeat"), Beat(s, "hugs", to=f, place=1, tune="upbeat"),
            Beat(f, "sleeps", place=1, tune="calm"), Beat(c["scare"], "dances", n, place=1, tune="upbeat")]


def clumsy_helper(c):
    """A strong friend breaks everything it helps with, and is chased away. Then something is so heavy that only this friend can move it. The last accident is the first one again, and now the star laughs."""
    s, f, w, h = c["star"], c["friend"], c["wish"], c["weight"]
    return [Beat(f, "carries", c["step"], tune="upbeat"), Beat(s, "builds", "castle"), Beat(f, "pushes", "castle", happens="breaks", tune="tense"), Beat(f, "climbs on", c["step"], happens=STEPS[c["step"]], tune="upbeat"), Beat(s, "chases", to=f, tune="tense"),
            Beat(s, "is cut off from", w, h, place=1), Beat(s, "pushes", h, place=1, tune="tense"), Beat(s, "cries", place=1, tune="sad"), Beat(s, "wants", f, mood="sad", place=1, tune="sad"), Beat(s, "meets", to=f, place=1, tune="calm"),
            Beat(f, "pushes", h, happens=WEIGHTS[h], place=1, tune="tense"), Beat(s, "shares", w, f, place=1, tune="upbeat"), Beat(f, "builds", "castle", place=1), Beat(f, "climbs on", "castle", happens="breaks", place=1, tune="tense"), Beat(s, "laughs", place=1, tune="upbeat")]


SHAPES = {
    "the kind one": (kind_one, "Somebody small wants a treat that hangs too high. Every try goes wrong. Then it helps a sad stranger, and together they can reach it."),
    "the rivals": (rivals, "Two animals want the same thing, pull at it until it breaks, and make up."),
    "the strange egg": (strange_egg, "Somebody finds an egg, uses it for everything but what it is, and becomes a parent by accident."),
    "the lonely monster": (lonely_monster, "Everybody is afraid of a monster that is only sad, because it misses something."),
    "the melting friend": (melting_friend, "Somebody lonely builds a snowman, loses it to the sun, and finds a way to keep the next one."),
    "the big race": (big_race, "Somebody slow races somebody fast, who is much too sure of winning."),
    "the little thief": (little_thief, "Somebody's food disappears again and again, and the thief has a touching reason."),
    "the long swap": (long_swap, "Somebody wants a treat and has only an old thing to give for it. It has to find out who wants what, and swaps its way there."),
    "the noisy neighbour": (noisy_neighbour, "Somebody wants to sleep, but somebody else makes noise. When it is quiet at last, that is worse."),
    "the clumsy helper": (clumsy_helper, "A big strong friend breaks everything it wants to help with, until something has to be moved that nobody else can move."),
}
# What a short film can do without, the last one first. For the other kinds it is every rest and every try of a sort that was there already.
SPARE = {"the rivals": [2], "the long swap": [1, 12], "the noisy neighbour": [3, 11], "the clumsy helper": [8, 3]}


def size(name, star=False):
    if name in LARGE or name in SCARY:
        return 600
    return 460 if name in MIDDLE or star else 350


class Film(explain.Film):
    """A film in which nobody says a word."""

    def menu(self, told, names):
        """{what has to be chosen: what there is to choose from}. New every time, without what the last films had. What the user named is the only choice."""
        r, out, asked = random.Random(), {}, [n for n in names]
        wide = {"star": ACTORS, "friend": [*SMALL, *MIDDLE, *LARGE], "wish": TREATS, "treat": TREATS, "next": TREATS, "thrown": GIFTS, "gift": [g for g in GIFTS if g not in ("sock", "running shoe")], "step": [*STEPS], "ride": [*RIDES], "place": [*GROUNDS],
                "baby": BABIES, "monster": SCARY, "hiding": HIDING, "scare": TINY_SCARE, "toy": [*BREAKS], "hat": ["crown", "guitar", "broom", "sock", "flower", "drum"], "noise": NOISY, "weight": [*WEIGHTS]}
        for slot, there in wide.items():
            there = [n for n in there if slot == "place" or (realistic.READY / f"{n.replace(' ', '_')}.webp").is_file()]
            if mine := [n for n in asked if n in there and not (slot == "friend" and n == next((a for a in asked if a in ACTORS), ""))]:
                out[slot] = mine[:1]
                continue
            fresh = [n for n in there if n not in told] or there
            out[slot] = r.sample(fresh, min(7, len(fresh)))
        return out

    def outline(self, idea):
        """He casts the story. {slot: choice} with the shape it has."""
        file = Path(self.box.home) / "silent-stories.json"
        try:
            told = [t for t in json.loads(file.read_text(encoding="utf-8")) if isinstance(t, str)]
        except (OSError, ValueError, TypeError):
            told = []
        names = [n for n in sorted({*ACTORS, *SCARY, *TREATS, *GIFTS, *STEPS, *RIDES, *GROUNDS, *NOISY, *WEIGHTS}, key=len, reverse=True) if explain.says(idea, n)]
        names.sort(key=lambda n: shorts.bare(idea).find(n.split()[-1]))
        menu, seen = self.menu(told[-24:], names), [t for t in told if t in SHAPES]
        shapes = sorted(SHAPES, key=lambda s: max((n for n, t in enumerate(seen, 1) if t == s), default=0))[:3]
        if re.search(r"\b(egg|hatch\w*|baby)\b", idea, re.I):
            shapes = ["the strange egg"]
        elif re.search(r"\b(monster|scary|ghost|afraid|scared|lonely)\b", idea, re.I):
            shapes = ["the lonely monster"]
        elif re.search(r"\b(fight\w*|rivals?|argu\w+|quarrel\w*|share)\b", idea, re.I):
            shapes = ["the rivals"]
        elif re.search(r"\b(snowm[ae]n|snow|winter|melt\w*)\b", idea, re.I):
            shapes = ["the melting friend"]
        elif re.search(r"\b(rac(?:e|es|ing)|compet\w+)\b", idea, re.I):
            shapes = ["the big race"]
        elif re.search(r"\b(thief|thieves|steal\w*|stole\w*|robber\w*)\b", idea, re.I):
            shapes = ["the little thief"]
        elif re.search(r"\b(swap\w*|trad(?:e|es|ed|ing)|exchang\w+|barter\w*)\b", idea, re.I):
            shapes = ["the long swap"]
        elif re.search(r"\b(nois[ey]\w*|loud|neighbou?rs?|(?:can't|cannot|wants to|tries to) sleep)\b", idea, re.I):
            shapes = ["the noisy neighbour"]
        elif re.search(r"\b(clums\w+|accidents?|breaks everything)\b", idea, re.I):
            shapes = ["the clumsy helper"]
        role = "You are the casting director of short cartoons without words. Children and grown-ups on every continent have to understand them at once. You do each task by filling in a form."
        about = f"The user wants: {idea}\n\n" if idea.strip() else ""
        made = self.ask(role, f"{about}These are the kinds of story:\n" + "\n".join(f"- {s}: {SHAPES[s][1]}" for s in shapes) + "\n\nFill in: \"a_idea\", in one sentence, a funny and touching story of this kind; \"b_shape\", its kind; \"c_star\", who it is about, "
                        "someone for whom it is funny to want this; \"d_place\", where.", cartoon.form(a_idea=str, b_shape=shapes, c_star=menu["star"], d_place=menu["place"]))
        c = {"shape": made["b_shape"], "star": made["c_star"], "place": made["d_place"]}
        slots = {"the kind one": ("friend", "wish", "next", "thrown", "step", "ride"), "the rivals": ("friend", "toy", "treat", "next"), "the strange egg": ("baby",), "the lonely monster": ("monster", "gift", "hiding", "scare"), "the melting friend": ("hat", "next"), "the big race": ("friend", "wish", "treat", "scare"), "the little thief": ("friend", "wish", "treat", "next", "hiding", "baby", "scare"),
                 "the long swap": ("friend", "wish", "thrown", "gift", "baby"), "the noisy neighbour": ("friend", "noise", "hiding", "scare"), "the clumsy helper": ("friend", "wish", "step", "weight")}[c["shape"]]
        why = {"friend": "who comes along, as different from the star as possible", "wish": "the treat that hangs too high", "thrown": "what the star throws at it. Later the friend is crying for exactly this", "step": "what the star climbs on",
               "ride": "what the star flies on", "next": "what they find at the very end", "toy": "what both of them want", "treat": "the food that the other one carries", "baby": "what comes out of the egg, the funniest child for this star",
               "monster": "who scares everybody", "gift": "what it misses", "hiding": "what the star hides behind", "scare": "the tiny animal that nobody expects", "hat": "what the snowman gets as a present", "noise": "what the noise is made with", "weight": "the heavy thing that lands on the treat"}
        if c["star"] == "snowman" and c["shape"] == "the melting friend":  # Who builds one cannot be one.
            c["star"] = next(n for n in ("penguin", "fox", "rabbit") if n in ACTORS)
        if c["shape"] == "the big race":
            why.update(friend="the fast one, who is much too sure of winning", wish="the prize that both of them want", treat="the food that makes the fast one stop")
        if c["shape"] == "the little thief":
            why.update(friend="the thief, somebody nobody would suspect", wish="the food that is stolen first", treat="the food that is stolen next", next="what the star gives away at the end", baby="the hungry child at home", hiding="what the star hides behind to catch the thief")
        if c["shape"] == "the long swap":
            why.update(friend="who has the treat and does not give it away for nothing", wish="the treat that the star wants", thrown="the old thing that the star has. Nobody would swap anything for it, except one", gift="what the one with the treat would rather have", baby="the little one that has always wanted the old thing")
        if c["shape"] == "the noisy neighbour":
            why.update(friend="who makes the noise and means no harm", hiding="what the star hides behind to have it quiet", scare="the tiny animal that makes the noise at the end")
        if c["shape"] == "the clumsy helper":  # Only somebody big can be too strong, and what the user wants comes first.
            why.update(friend="the big strong one that breaks things by accident", wish="the treat that they share", step="what the big one breaks next")
            if menu["friend"][0] not in names:
                menu["friend"] = random.sample(big := [n for n in LARGE if n not in told[-24:] and (realistic.READY / f"{n}.webp").is_file()] or LARGE, min(7, len(big)))
        taken = set(c.values())
        fields = {f"{'abcdefgh'[n]}_{slot}": [o for o in menu[slot] if o not in taken] or [o for o in {"friend": MIDDLE, "baby": BABIES, "monster": SCARY}.get(slot, menu[slot]) if o not in taken] for n, slot in enumerate(slots)}
        made = self.ask(role, f"{about}The story: {made['a_idea']}\nThe star is {an(c['star'])}. It plays here: {c['place']}.\n\nCast the rest. Choose what is funny together, and nothing twice. Fill in:\n"
                        + "\n".join(f"\"{key}\": {why[key[2:]]};" for key in fields), cartoon.form(**fields))
        for key, options in fields.items():  # Nothing twice, whatever he says.
            pick = made[key] if made[key] not in taken else next((o for o in options if o not in taken), made[key])
            taken.add(pick)
            c[key[2:]] = pick
        c["wish"], c["radio"] = c.get("wish") or c.get("toy", ""), "radio"
        if c["shape"] == "the melting friend":
            c["friend"], c["shade"] = "snowman", "umbrella"
        if not self.box.private:
            try:
                file.write_text(json.dumps([*told, *(v for k, v in c.items() if k not in ("radio", "place", "shade") and v)][-120:]), encoding="utf-8")
            except OSError:
                pass
        return c

    def beats(self, c, seconds):
        """The performances in order, without the last third of the tries if it has to be short."""
        made = SHAPES[c["shape"]][0](c)
        spare = [*SPARE.get(c["shape"], [n for n, b in enumerate(made) if b["does"] in ("rides", "sleeps", "carries", "jumps for", "hides")][1:])]
        while sum(ACTS[b["does"]][0] for b in made if b) > seconds + 6 and spare:
            made[spare.pop()] = None
        return [b for b in made if b]

    def telling(self, beats):
        """The story in words, for whoever reads about it: one sentence for each performance."""
        verbs = {**dict(zip(cartoon.MOVES, cartoon.MOVES)), "explodes": "blows up", "": "stays there"}
        the, seen, out = (lambda n: f"the {n}" if n in seen else an(n) if n else ""), set(), []
        for b in beats:
            said = ("{a} dances around {b}." if b["does"] == "dances" and not b["to"] else ACTS[b["does"]][2]).format(a=the(b["who"]), b=the(b["what"]), c=the(b["to"]), p=the(b["perch"]), o=the(b["what"] or b["to"]), h=verbs.get(b["happens"], b["happens"]))
            seen |= {b["who"], b["what"], b["to"], b["perch"]}
            out.append(re.sub(r"\b(a|an|the) the\b", "the", said[0].upper() + said[1:]))
        return out

    def make(self, topic, seconds, words="", place="", voice="heart", look="animated", music="auto", channel=""):
        self.drawn, self.trouble, self.music, self.topic, self.question = {}, "", music, topic or "a story without words", ""
        self.known(voice, music)
        for part in ("stage", "video", "voice"):
            self._addon(part)
        if self.style and not styles.tells(self.style):
            self.notes.append(f"{self.style['title']} cannot act out a story without words yet.")
            self.style = None
        self.style = self.style or styles.next_one(self.box.home, "", keep=not self.box.private, tales=True)
        self.box.tell("1. Casting the story.")
        c = self.outline(topic)
        beats = self.beats(c, seconds)
        told = self.telling(beats)
        self.box.tell(f"2. The story: {' '.join(told)}")
        there = [c["place"], next(p for p in GROUNDS if p != c["place"])]
        shots = [{"place": there[b["place"]], "night": False, "who": "nobody", "does": "stands", "feels": "happy", "thing": "", "also": "", "thing_does": "sits", "camera": "still", "when": "", "shout": "", "scene": "", "marks": [],
                  "beat": {k: v for k, v in b.items() if k not in ("tune", "place")}} for b in beats]
        shown = list(dict.fromkeys(n for b in beats for n in (b["who"], b["what"], b["to"], b["perch"]) if n))
        for name in shown:
            self.drawn[name] = {**realistic.art(realistic.find(name, self.box.home, loose=False)), **({"own": True} if name in EYES else {})}  # Their picture, and not the solid animal of that name.
        lines = [{"say": "", "who": "narrator"} for _ in beats]
        self.sets = places.Rooms(self.box.home).design({s["place"]: [t for t, x in zip(told, shots) if x["place"] == s["place"]] for s in shots}, self.topic, {s["place"]: [] for s in shots}, {s["place"]: {*shown, *EYES} for s in shots})  # No animal stands about that has no part.
        friend = c.get("friend") or c.get("baby") or c.get("monster") or ""
        self.tale = {"star": c["star"], "friend": friend, "stay": [n for n in (c["star"], friend, c.get("wish"), c.get("thrown"), c.get("hiding"), c.get("shade"), c.get("noise"), c.get("weight"), c.get("gift") if c["shape"] == "the long swap" else "", GROUNDS[c["place"]] if c["shape"] == "the kind one" else "") if n], "perch": GROUNDS[c["place"]],
                     "tall": {**{n: TALL.get(n, 240) for n in shown}, **{n: size(n, n == c["star"]) for n in shown if n in ACTORS or n in SCARY}, **({c["baby"]: 270} if c.get("baby") else {}), **({c["scare"]: 200} if c.get("scare") else {}), **({"umbrella": 420} if c.get("shade") else {}), **({c["weight"]: 430} if c.get("weight") else {})},
                     "alive": [n for n in shown if n in EYES], "left": [n for n in shown if n in LEFT], "aim": [770, 860], "eyes": {n: EYES[n] for n in shown if n in EYES}}
        shots.append(self.goodbye(channel))
        lines.append({"say": self.ending, "who": "narrator"})
        self.acted = beats
        script = self.titled(told, topic)
        spoken = self.speak(lines, voice)
        self.box.rest()
        video, length = self.film(lines, shots, spoken, music)
        self.inspect(video, length)
        script["lines"] = [{"say": s} for s in [*told, self.ending]]
        self.how = json.dumps(c, ensure_ascii=False)
        return self.pack(script, video, []), script, length

    def titled(self, told, topic):
        made = self.ask("You write the titles of short cartoons without words. You do each task by filling in a form.", "This happens in the cartoon:\n" + "\n".join(told) + "\n\nFill in: \"a_title\", under 50 characters, that makes people curious and does not give the "
                        "ending away, about what the star wants or what goes wrong; \"b_caption\", one short question to the viewers about their own life that fits; \"c_hashtags\", 3 to 5 single words that say what it is about.",
                        cartoon.form(a_title=str, b_caption=str, c_hashtags=cartoon.rows({"type": "string"}, 3, 5)))
        return {"title": " ".join(made["a_title"].split()).strip('"')[:80] or "A story without words", "caption": f"{made['b_caption'].strip()}\n\n{MADE_BY}", "hashtags": made["c_hashtags"], "lines": []}

    def speak(self, lines, voice):
        """Only the last line is said. Every performance before it takes the time that it needs."""
        said = super().speak(lines[-1:], voice)[0]
        return [*({"lasts": ACTS[b["does"]][0] - shorts.GAP, "pauses": []} for b in self.acted), said]

    def moments(self, shots, timeline):
        cues = []
        for beat, part in zip(self.acted, timeline):
            for kind, at in ACTS[beat["does"]][1]:
                kind = kind if kind != "*" else self.sounds.get(beat["happens"], "")
                if kind:
                    cues.append((kind, part["start"] + at))
        return [*cues, ("cut", timeline[-1]["start"])]

    def tunes(self, starts, length):
        """[[mood, from, to]]: which way the melody is played, as the story goes."""
        out = []
        for beat, start, end in zip([*self.acted, {"tune": "upbeat"}], starts, [*starts[1:], length]):
            if out and out[-1][0] == beat["tune"]:
                out[-1][2] = end
            else:
                out.append([beat["tune"], start, end])
        return out

    def mix(self, spoken, cues, starts, length, mood):
        self.box.tell("7. Making the music, which tells the story.")
        own = ""
        if mood not in ("auto", "effects", "none", *sound.MUSIC):  # The user's own music.
            self._ffmpeg("-i", self.box._path(mood), "-vn", "-t", shorts.MOST, "-ar", 48000, "-ac", 2, "own.wav")
            own = str(self.temp / "own.wav")
        self.sounds_job({"length": length, "seed": " ".join([self.topic, *self.tale["stay"], str(random.random())]), "mood": "" if mood in ("none", "effects") else mood if mood in sound.MUSIC else "", "own": own, "places": [], "lead": True,
                         "score": [] if own or mood != "auto" else self.tunes(starts, length), "voice": [[str(self.temp / "0.wav"), starts[-1]]], "cues": [[kind, at, 1, n % 5] for n, (kind, at) in enumerate(cues)]})

    def report(self):
        return "This is a made-up story without words. Nothing in it was looked up.\n"

    def notebook(self):
        return ""
