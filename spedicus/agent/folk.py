"""The people of the cartoons and films: who there is, and new ones that Spedicus puts together when a story needs them.

Those that come with him are in stage/people.js, which also says what each word means. His own, and changed ones, are kept
in people.json in his home, so that somebody looks the same in the next video.
"""
import json
import re
from pathlib import Path

from . import realistic
from .cartoon import FEELINGS, PEOPLE, PLACES, SIZES, form, rows

WORDS = {
    "age": ["adult", "kid", "teen", "old"],
    "build": ["average", "slim", "broad", "round"],
    "cut": ["short", "tuft", "side", "spiky", "curly", "afro", "long", "ponytail", "braids", "bob", "bun", "bald", "mohawk"],
    "wear": ["shirt", "hoodie", "tee", "sweater", "jacket", "suit", "dress", "cardigan", "overalls", "coat", "apron", "uniform", "robe", "sport", "armor", "space"],
    "hat": ["none", "cap", "straw", "helmet", "chef", "crown", "beanie", "top", "wizard", "pirate", "cowboy", "police", "fire", "party", "headband"],
}
EXTRAS = ["none", "specs", "shades", "beard", "mustache", "lash", "freckles", "earrings", "tie", "bow", "scarf", "cape", "badge", "eyepatch", "mask", "stethoscope", "wrinkles", "blush"]
SKINS = {"light": "#ffc9a0", "pale": "#ffdcc2", "tan": "#e0a878", "brown": "#a86d48", "dark": "#7a4a30", "green": "#9cc476", "blue": "#8fb8e0"}
HAIRS = {"brown": "#5a2d1e", "black": "#2b2330", "blond": "#e3b655", "red": "#b84a22", "gray": "#a9a7b2", "white": "#e9e7ef", "pink": "#f07ab0", "blue": "#4a7be0", "green": "#4f9a58"}
CLOTHS = {"red": "#d9453a", "orange": "#ff8a1f", "yellow": "#ffcf3b", "green": "#3f9a58", "teal": "#18b3a6", "blue": "#3f74d0", "navy": "#2c3a6b", "purple": "#8d5fd0", "pink": "#e8659a",
          "brown": "#7a5236", "beige": "#d9c19a", "gray": "#8d93a3", "black": "#33343f", "white": "#f4f6fb"}
FIELDS = {**WORDS, "extra": EXTRAS, "extra_too": EXTRAS, "skin": list(SKINS), "hair": list(HAIRS), "top": list(CLOTHS), "second_color": list(CLOTHS), "legs": list(CLOTHS), "shoes": list(CLOTHS)}
MOST = 2  # New people in one story. More than that nobody can tell apart in 40 seconds.
ASK = """Which people are in this story besides {known}? Only persons that the lines name or clearly need, such as a dentist, a neighbor or a witch, at most {most}. Animals, \
things, monsters and "you" are not persons. An empty list is usually right. Give each one word or two as a name, and a look that shows at once who that is."""


def plain(name):
    return " ".join(re.findall(r"[a-z'-]+", re.sub(r"^(the|a|an|your|my) ", "", str(name).lower().strip()))[:2])


GRAINS = r"molecules?|atoms?|crystals?|grains?|cells?|particles?|powder|bubbles?|fibers?|dust"
BEFORE = r"(?:the|an?|your|my|his|her|its|our|their|this|that|one|every|each|no|another|some|any)"
FAMILY = r"mom|mum|mommy|dad|daddy|grand\w+|granny|auntie|uncle|sis|bro|baby|santa.*"


def matter(name, said, topic=""):
    """Whether the lines speak of it as stuff and not as somebody: "starch holds water", but "a baker" and "Napoleon". A small model takes both for persons."""
    word = re.escape(name)
    if re.search(rf"\b{word} ({GRAINS})\b", said, re.I):
        return True
    if re.fullmatch(FAMILY, name) or re.search(rf"\w[ ,]+{word.title()}\b", f"{topic}\n{said}"):  # A name has a capital letter in the middle of a sentence too.
        return False
    bare = [m for m in re.finditer(rf"\b{word}\b(?! (?-i:[A-Z]))", said, re.I) if not re.search(rf"\b{BEFORE}(?: [\w-]+){{0,2}} $", said[:m.start()], re.I)]
    return bool(bare)


def ready():
    """The names of the people that come with Spedicus."""
    text = (Path(__file__).with_name("stage") / "people.js").read_text(encoding="utf-8")
    return re.findall(r"^  '?([a-z][a-z ]*)'?:\{", text, re.M)


class Folk:
    """Everybody there is: the ready ones and Spedicus's own."""

    spoken = {}  # Who has a voice of their own in this film, also animals and things.

    def __init__(self, home):
        self.file, self.ready = Path(home) / "people.json", ready()
        try:
            self.own = {n: look for n, look in json.loads(self.file.read_text(encoding="utf-8")).items() if isinstance(look, dict) and isinstance(look.get("extras", []), list)}
        except (OSError, ValueError, AttributeError):
            self.own = {}

    def keep(self, name, look):
        self.own[name] = look
        self._save()

    def drop(self, name):
        self.own.pop(name, None)
        self._save()

    def _save(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        draft = self.file.with_suffix(".tmp")
        draft.write_text(json.dumps(self.own, ensure_ascii=False, indent=1), encoding="utf-8")
        draft.replace(self.file)

    def voices(self):
        return {**{name: voice(look) for name, look in self.own.items()}, **self.spoken}

    def find(self, name):
        name = plain(name)
        return next((n for n in (name, name.removesuffix("s"), name.split()[-1] if name else "") if n and n in (*self.ready, *self.own)), None)


def voice(look):
    """Who reads what somebody says: (voice, speed)."""
    if look.get("age") == "kid":
        return "sarah", 1.22
    high = "lash" in look.get("extras", ()) or look.get("wear") == "dress"
    return ("emma" if high else "george", 0.95) if look.get("age") == "old" else ("bella" if high else "michael", 1.0)


def look_of(made):
    """What was chosen from the lists, as the stage wants it."""
    look = {k: made[k] for k in WORDS if made.get(k) in WORDS[k] and made[k] != "none"}
    look["extras"] = [e for e in dict.fromkeys((made.get("extra"), made.get("extra_too"))) if e in EXTRAS and e != "none"]
    for field, colors in (("skin", SKINS), ("hair", HAIRS), ("top", CLOTHS), ("legs", CLOTHS)):
        look[field] = colors.get(made.get(field), next(iter(colors.values())))
    look["top2"], look["shoe"] = CLOTHS.get(made.get("second_color"), "#d5dbe8"), CLOTHS.get(made.get("shoes"), "#33343f")
    return look


def named(look):
    """The other way round: what would have to be chosen from the lists for this look."""
    def near(code, colors):
        parts = [int(str(code)[n:n + 2], 16) for n in (1, 3, 5)] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(code)) else [128] * 3
        return min(colors, key=lambda name: sum((a - int(colors[name][n:n + 2], 16)) ** 2 for a, n in zip(parts, (1, 3, 5))))
    extras = [e for e in look.get("extras", []) if e in EXTRAS][:2] + ["none", "none"]
    return {**{k: look.get(k) if look.get(k) in choices else "none" if k == "hat" else choices[0] for k, choices in WORDS.items()}, "extra": extras[0], "extra_too": extras[1],
            "skin": near(look.get("skin") or "#ffc9a0", SKINS), "hair": near(look.get("hair"), HAIRS), "top": near(look.get("top"), CLOTHS), "second_color": near(look.get("top2"), CLOTHS),
            "legs": near(look.get("legs"), CLOTHS), "shoes": near(look.get("shoe"), CLOTHS)}


def cast(film, lines, known):
    """The names of the people that this story needs besides the known ones. Who is new is put together and kept."""
    said = "\n".join(l["say"] for l in lines)
    found = film.ask("You choose the actors for a short cartoon by filling in a form.", ASK.format(known=", ".join(n for n in known if n != "nobody"), most=MOST) + f"\n\nThe story:\n{said}",
                     form(people=rows(form(a_name=str, **FIELDS), 0, MOST)))["people"]
    acting = {n.split()[-1] for n in (*(getattr(film, "drawn", None) or ()), *getattr(film, "undrawn", ()))}  # An otter that plays along already is no person too.
    heard, names = f" {re.sub(r'[^a-z-]+', ' ', said.lower())} ", []
    for name in film.folk.ready:  # Who is named and there already costs nothing.
        if name not in known and re.search(rf"\b{re.escape(name)}s?\b", heard):
            names.append(name)
    for made in found:
        name = plain(made["a_name"])
        if not name or name in (*known, *names, *PLACES, *SIZES, *FEELINGS, "narrator", "thing", "nothing") or not any(re.search(rf"\b{re.escape(w)}s?\b", heard) for w in name.split()):
            continue  # Nobody whom the story does not mention.
        if name.split()[-1] in acting or not film.folk.find(name) and realistic.find(name.split()[-1], loose=False):
            continue  # Small models also name animals and things.
        if name not in film.folk.own and name not in film.folk.ready and matter(name, said, getattr(film, "topic", "")):
            continue  # Starch is nobody.
        if not (there := film.folk.find(name)):
            film.box.tell(f"Putting together a new person: the {name}.")
            look = look_of(made)
            look["clothes"] = dressed(film, name, look)
            film.folk.keep(there := name, look)
        if there not in names and there not in known:
            names.append(there)
    return names[:MOST + 1]


HEADS = r"hair\w*|head|face|beard|mou?stache|mustache|goatee|glasses|sunglasses|spectacles|hat|cap|beanie|crown|helmet|mask|eye\w*|ears?|earrings?|nose|lips?|mouth|bald|freckles|wrinkles|ponytail|braids?|bun|afro|mohawk|makeup|scar"
BODIES = r"cloth\w*|dress|skirt|shirt|t-shirt|hoodie|sweater|jacket|coat|suit|uniform|trousers|pants|jeans|shorts|shoes?|boots?|sneakers|tie|scarf|cape|belt|robe|apron|costume|outfit|gloves|armor|bag|badge"
WORN = ("tie", "bow", "scarf", "cape", "badge", "stethoscope")


def concerns(wish):
    """Which parts of somebody a wish is about. Both if it does not say so, as with "make him older"."""
    parts = {part for part, sign in (("head", HEADS), ("body", BODIES)) if re.search(rf"\b({sign})\b", wish, re.I)}
    return parts or {"head", "body"}


def change(film, name, wish):
    """Give somebody the look that the user asked for, and keep it. What the wish is not about stays. Returns the parts that changed."""
    from . import puppets
    was, parts = film.folk.own.get(name) or puppets.looks().get(name) or {}, concerns(wish)
    old = named(was)
    made = film.ask("You choose how a cartoon person looks by filling in a form.", f"The person: {name}" + f"\nThe look now: {json.dumps(old)}" + f"\nThe user wants this: {wish}\n\nFill in the whole new look. Change what the user wants, and keep everything else as it fits this person.", form(**FIELDS))
    look = look_of(made)
    if was and len(parts) == 1:
        mine = [e for e in look["extras"] if (e in WORN) != ("head" in parts)]
        rest = {k: v for k, v in was.items() if k not in (("cut", "hat", "hair") if "head" in parts else ("wear", "top", "top2", "legs", "shoe", "clothes"))}
        extras = [e for e in was.get("extras", []) if (e in WORN) == ("head" in parts)]
        look = {**{k: v for k, v in look.items() if k in (("cut", "hat", "hair") if "head" in parts else ("wear", "top", "top2", "legs", "shoe"))}, **rest, "extras": [*extras, *mine]}
    if "head" in parts and was.get("face_words"):
        look["face_words"] = " ".join(film.ask("You describe people for a painter.", f"The head so far: {was['face_words']}\nThe user wants this changed: {wish}\n\nDescribe the whole head again in at most 40 words, with that change in it.",
                                               form(a_head={"type": "string", "maxLength": 300}))["a_head"].split()).strip(' ."')
    elif was.get("face_words"):
        look["face_words"] = was["face_words"]
    if "body" in parts:
        look["clothes"] = dressed(film, name, look, wish, puppets.words(name, was)[2] if was and parts == {"body"} else "")
    film.folk.keep(name, look)
    return parts


# How to paint somebody well. This was found out while the ready people were painted; what Spedicus finds out himself is added to it.
LESSONS = ["Name every piece of clothing with its color and material, from top to bottom. What is not named turns into modern everyday clothes.",
           "Say what makes the job or the role clear at once, such as a stethoscope for a doctor, or a long red coat with brass buttons for a pirate.",
           "Only what somebody wears. Nothing in the hands, no background, no other persons.",
           "No hat among the clothes. It belongs to the head.",
           "Say how long the hair is and where it falls, also what of it shows under a hat."]
TURNED = "The cap is turned around: above the forehead one sees only its round smooth back with the half-moon opening and the strap, and no peak and no brim anywhere in front"
LEARNED = 12  # So many lessons of his own are kept, the newest.


def lessons(home):
    """What Spedicus found out himself."""
    try:
        found = json.loads((Path(home) / "folk" / "lessons.json").read_text(encoding="utf-8"))
        return [text for text in found if isinstance(text, str)][-LEARNED:]
    except (OSError, ValueError, TypeError):
        return []


def learn(home, lesson):
    lesson, known = " ".join(str(lesson).split())[:200], lessons(home)
    if not lesson or lesson.lower() in {text.lower() for text in (*LESSONS, *known)}:
        return
    file = Path(home) / "folk" / "lessons.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    draft = file.with_suffix(".tmp")
    draft.write_text(json.dumps([*known, lesson][-LEARNED:], ensure_ascii=False, indent=1), encoding="utf-8")
    draft.replace(file)


def advice(film):
    return "What helps:\n" + "\n".join(f"- {text}" for text in (*LESSONS, *lessons(film.box.home)))


def dressed(film, name, look, wish="", was=""):
    """The clothes in words, for the painter. The lists alone only know ordinary ones. was: what they were before the wish.
    The wish itself comes first: a small model turns a red leather jacket into a black one."""
    asked = re.sub(r"^\W*(please )?((give|make|put|dress|let) (him|her|them|it|the \w+|\w+)( wear| have| in| into| on)?|(he|she|they) (wears?|should wear|has|have)|with|in)\b\s*", "", wish.strip(), flags=re.I) if was else ""
    made = " ".join(film.ask("You are the costume designer of an animated film.", f"The person: {name}\nThe look: {json.dumps(named(look))}" + (f"\nThe clothes so far: {was}" if was else "") + (f"\nThe user wants: {wish}" if wish else "")
                             + f"\n\n{advice(film)}\n\nDescribe the clothes from the neck to the shoes in at most 40 words, so that everybody sees that this is a {name}. Nothing about the hair or the face.",
                             form(a_clothes={"type": "string", "maxLength": 300}))["a_clothes"].split()).strip(' ."')
    return f"{asked}. {made}"[:300] if asked else made


def portray(film, name, picture, wish=""):
    """Make somebody up after a picture: a figure of an animated film with the same hair, beard and clothes. Kept like everybody else."""
    seen = film.judge(picture, "Describe how the person in the middle of this picture looks, for a costume designer who makes a cartoon figure. Do not guess who it is. Say only what can be seen, and of the hair also how long it is and where it falls.",
                      form(a_hair={"type": "string", "maxLength": 160}, b_face={"type": "string", "maxLength": 160}, c_clothes={"type": "string", "maxLength": 200}))
    if not seen.get("a_hair"):
        raise RuntimeError("The model that is in use cannot see pictures.")
    told = f"Hair: {seen['a_hair']}\nFace: {seen['b_face']}\nClothes: {seen['c_clothes']}" + (f"\nThe user also wants: {wish}" if wish else "")
    look = look_of(film.ask("You choose how a cartoon person looks by filling in a form.", f"The person: {name}\n{told}\n\nFill in the look that comes closest.", form(**FIELDS)))
    made = film.ask("You are the costume designer of an animated film.", f"Somebody looks like this:\n{told}\n\n{advice(film)}\n\nDescribe the figure for a painter. a_head: hair, beard, brows, and what is "
                    "on the head and which way round, at most 35 words. b_clothes: from the neck to the shoes, at most 40 words; make up what the picture does not show. What the user wants comes first.",
                    form(a_head={"type": "string", "maxLength": 280}, b_clothes={"type": "string", "maxLength": 300}))
    look["face_words"], look["clothes"] = (" ".join(made[k].split()).strip(' ."') for k in ("a_head", "b_clothes"))
    if re.search(r"\bback ?wards?\b|\breversed\b", f"{wish} {look['face_words']}", re.I):
        look.pop("hat", None)  # The drawing would show the painter a cap with its peak in front.
        look["face_words"] = f"{TURNED}. {look['face_words']}"[:300]  # A painter who only hears "backwards" paints it the usual way.
    look["wish"] = wish
    film.folk.keep(name, look)
    return look


COLORS = ["black", "dark gray", "gray", "white", "brown", "blond", "yellow", "orange", "red", "pink", "purple", "blue", "green"]
KIN = [{"black", "dark gray", "brown"}, {"dark gray", "gray", "white"}, {"blond", "yellow", "brown", "orange"}, {"orange", "red", "brown"},
       {"red", "pink", "purple"}, {"purple", "blue"}, {"black", "dark gray", "blue"}, {"blue", "green"}]  # In colored light one passes for the other.
TRAITS = {"head": {"hat": None, "kind of hat": ["cap", "hard hat", "crown", "knitted hat", "helmet", "other hat"], "peak of the hat": ["no peak", "in front", "at the back"],
                   "hair color": ["bald", *COLORS], "hair length": ["bald", "short", "down to the chin", "long"],
                   "mustache": None, "beard": None, "glasses": None, "mask": None},
          "body": {"color of the top": COLORS, "lower part": ["trousers", "shorts", "skirt or dress", "long robe"], "color of the lower part": COLORS,
                   "shoes": ["barefoot", "shoes or boots"]}}


def differs(trait, told, seen):
    """Whether what a painting shows contradicts what the painter was told."""
    if told == seen or told is None or seen is None:
        return False
    if "color" in trait:
        return not any({told, seen} <= kin for kin in KIN)
    if trait == "kind of hat":
        return "crown" in (told, seen) or not {"other hat", "helmet", "cap"} & {told, seen}
    if trait == "peak of the hat":
        return {told, seen} == {"in front", "at the back"}
    if trait == "hair length":
        return {told, seen} in ({"short", "long"}, {"bald", "long"}, {"bald", "down to the chin"})
    return True


def noted(words, kind):
    """What the painter's words say of each trait, by rule. Small models answer "not said" to nearly everything."""
    words, said = " " + re.sub(r"[-_]", " ", words.lower()) + " ", {}
    hues = {**{c: c for c in COLORS}, "dark grey": "dark gray", "grey": "gray", "silver": "gray", "blonde": "blond", "ginger": "orange", "auburn": "red", "navy": "blue", "beige": "brown"}
    any_hue = "|".join(sorted(hues, key=len, reverse=True))
    hue = lambda text: hues[found[-1]] if (found := re.findall(rf"\b({any_hue})\b", text)) else None  # The one closest to the thing.
    before = lambda what: (m := re.search(rf"((?:\b[a-z]+\s+){{0,5}})\b(?:{what})\b", words)) and m[1]
    if kind == "head":
        if re.search(r"\b(no|without an?y?) (hat|cap)\b", words):
            said["hat"] = False
        else:
            for sign, hat in (("hard hat", "hard hat"), ("crown", "crown"), ("knitted hat|beanie|woolen hat", "knitted hat"), ("helmet", "helmet"), ("cap", "cap"), ("hat", "other hat")):
                if re.search(rf"\b({sign})\b", words):
                    said["hat"], said["kind of hat"] = True, hat
                    break
        if re.search(r"\bbackwards?\b|\bturned around\b", words) and said.get("kind of hat") == "cap":
            said["peak of the hat"] = "at the back"
        hair = before("hair") or ""
        if re.search(r"\bbald\b", words) and not hair:
            said["hair color"] = said["hair length"] = "bald"
        if hue(hair):
            said["hair color"] = hue(hair)
        if size := re.search(r"\b(long|short)\b", hair):
            said["hair length"] = size[1]
        for trait, sign in (("mustache", "mou?stache|mustache"), ("beard", "beard|goatee"), ("glasses", "glasses|spectacles"), ("mask", "mask")):
            if re.search(rf"\b({sign})\b", words):
                said[trait] = not re.search(rf"\b(no|without an?y?|without) ({sign})\b", words)
        return said
    for trait, what in (("color of the top", "hoodie|sweater|shirt|jacket|coat|blouse|cardigan|top|uniform"), ("color of the lower part", "trousers|pants|jeans|shorts|skirt|leggings")):
        if color := hue(before(what) or ""):
            said[trait] = color
    for sign, low in (("robe", "long robe"), ("skirt|dress", "skirt or dress"), ("shorts", "shorts"), ("trousers|pants|jeans|leggings", "trousers")):
        if re.search(rf"\b({sign})\b", words):
            said["lower part"] = low
            break
    return said


def critic(film, name):
    """Looks at each painting of a new person without being told who it is, and finds better words when something is wrong.

    The model only says what it sees, trait by trait. Comparing that with the words is done here: small models that
    are asked whether a picture is good find everything fine, or nothing."""
    def look_at(part, picture, said):
        kind, traits = ("clothes", TRAITS["body"]) if part == "body" else ("head", TRAITS["head"])
        words = said[kind]
        keys = {f"{chr(97 + n)}_{t.replace(' ', '_')}": t for n, t in enumerate(traits)}
        shape = form(**{k: {"type": "string", "enum": traits[t]} if traits[t] else {"type": "boolean"} for k, t in keys.items()})
        seen = film.judge(picture, f"This is {'the figure' if kind == 'clothes' else 'the head'} of a person from an animated film. What do you see? Look at each part closely."
                          + (" Is there anything worn on top of the head, such as a cap, a helmet or a crown (hat)? A cap worn backwards shows a strap or an opening above the forehead. Is there hair on the upper lip (mustache)? Is there hair on the chin (beard)? "
                             "Are there glasses with frames? Is there a cloth mask around the eyes?" if kind == "head" else ""), shape)
        if not any(k in seen for k in keys):  # A model without eyes.
            return None
        told = noted(words, kind)
        wrong = [(t, told[t], seen.get(k)) for k, t in keys.items() if differs(t, told.get(t), seen.get(k))]
        if any(t == "hat" for t, *_ in wrong):  # What kind of hat is no question then.
            wrong = [w for w in wrong if w[0] not in ("kind of hat", "peak of the hat")]
        if not wrong:
            return None
        # The painter follows what comes first and is said plainly. A model that writes this anew also writes about the mistake.
        plainly = lambda t, a: (f"clearly visible {t}" if a else f"no {t}") if isinstance(a, bool) else f"{t}: {a}"
        better = f"{', '.join(plainly(t, a) for t, a, _ in wrong)}. {words}"[:420]
        if not film.box.private:
            learn(film.box.home, f"Say plainly and early what the {wrong[0][0]} is like. The painter got it wrong on the {name}.")
        film.box.tell(f"Not right yet on the {name}: the {' and the '.join(t for t, *_ in wrong)}. Painting it again with better words.")
        return {kind: better}
    return look_at


# ---- The people of one told story; see screenplay.py. They have names, there are more of them, and they are only for that film. ----

IS = ["man", "woman", "old man", "old woman", "boy", "girl", "animal", "thing"]
SHE = ("woman", "old woman", "girl")
# Who somebody in a story is, when it only says what they are to somebody else. These people are there already.
CALLED = {"grandmother": "grandma", "granny": "grandma", "nana": "grandma", "grandfather": "grandpa", "mother": "mom", "mum": "mom", "mama": "mom", "father": "dad", "papa": "dad", "policeman": "police officer",
          "policewoman": "police officer", "fireman": "firefighter", "chef": "cook", "thief": "burglar"}
# What of a look is asked for when there are several at once. The rest follows from these, so that the answer stays short.
SHORT = {k: FIELDS[k] for k in ("build", "cut", "wear", "hat", "extra", "skin", "hair", "top", "legs")}
# Animals and things by size, for their voices: a bear does not squeak.
LARGE = r"\b(bear|giant|dragon|whale|elephant|lion|tiger|troll|ogre|monster|bull|ox|gorilla|shark|dinosaur|horse|cow|tree|oak|big|huge|enormous)\b"
LITTLE = r"\b(mouse|mice|bird|sparrow|ant|bee|fly|beetle|snail|worm|frog|hedgehog|squirrel|rabbit|chick|hamster|cricket|spider|butterfly|firefly|egg|acorn|tiny|little|small)\b"
HATS = {"chef": r"chef|cook|baker", "crown": r"crown|king|queen|prince\w*", "straw": r"straw hat|farmer", "wizard": r"wizard|witch|sorcer\w+|magician", "pirate": r"pirate", "cowboy": r"cowboy|cowgirl|sheriff",
        "police": r"police\w*", "fire": r"fire ?(fighter|man|woman)", "helmet": r"helmet|hard hat|builder", "cap": r"\bcap\b|captain|conductor", "beanie": r"beanie|woolen hat|woolly hat|knitted hat", "top": r"top hat", "party": r"party hat", "headband": r"headband"}
HUES = {**{c: c for c in CLOTHS}, "grey": "gray", "golden": "yellow", "scarlet": "red", "crimson": "red", "violet": "purple", "cream": "beige", "silver": "gray"}


def told_look(said):
    """What a story itself says about how somebody looks, from the sentences about them. That counts more than what a model chooses."""
    said, look = " ".join(re.sub(r"-", " ", said.lower()).split()), {}
    if found := re.search(rf"\b({'|'.join([*HAIRS, 'grey', 'blonde', 'golden', 'silver', 'ginger'])}) (?:\w+ )?(?:hair|curls|braids?|ponytail)\b", said):
        look["hair"] = {"grey": "gray", "silver": "gray", "blonde": "blond", "golden": "blond", "ginger": "red"}.get(found[1], found[1])
    for sign, cut in ((r"\bbald\b", "bald"), (r"\bbraids?\b", "braids"), (r"\bponytail\b", "ponytail"), (r"\bcurl(s|y)\b", "curly"), (r"\blong (\w+ )?hair\b", "long"), (r"\bbun\b (?:of|on)|hair in a bun", "bun")):
        if re.search(sign, said):
            look["cut"] = cut
            break
    if found := re.search(rf"\b({'|'.join(HUES)}) (?:\w+ )?({'|'.join(w for w in WORDS['wear'] if w not in ('space', 'sport', 'tee'))}|raincoat|cloak)\b", said):
        look["top"], look["wear"] = HUES[found[1]], {"raincoat": "coat", "cloak": "robe"}.get(found[2], found[2])
    if found := next((e for e, sign in (("specs", r"\b(glasses|spectacles)\b"), ("beard", r"\bbeard\b"), ("mustache", r"\bmou?stache\b"), ("scarf", r"\bscar(f|ves)\b"), ("eyepatch", r"\beye ?patch\b"), ("cape", r"\bcape\b"),
                                        ("freckles", r"\bfreckles\b")) if re.search(sign, said)), None):
        look["extra"] = found
    return look


def made_up(made, kind, said=""):
    """The look of somebody in a story. made: what a model chose, perhaps nonsense or nothing. kind: one of IS. said: what the story says about them.
    A small model puts a police hat on a baker and a beard on a girl, so what does not belong to them is left out."""
    told = told_look(said)
    made = {**{k: v for k, v in made.items() if isinstance(v, str)}, **told}
    kid, old = kind in ("boy", "girl"), kind.startswith("old")
    if made.get("hat") and not re.search(HATS.get(made["hat"], "$^"), said, re.I):
        made["hat"] = "none"
    if "hat" not in made or made["hat"] == "none":
        made["hat"] = next((hat for hat, sign in HATS.items() if re.search(rf"\b({sign})\b", said, re.I)), "none")
    if made.get("skin") in ("green", "blue") and not re.search(r"\b(green|blue|alien|troll|goblin|ogre|monster|zombie|witch)\b", said, re.I):
        made["skin"] = "tan"
    if made.get("hair") in ("pink", "blue", "green") and "hair" not in told:
        made["hair"] = "brown"
    if "hair" not in told and old:
        made["hair"] = "white" if kind in SHE else "gray"
    elif "hair" not in told and made.get("hair") in ("gray", "white"):
        made["hair"] = "brown"
    if kind in SHE and "cut" not in told and made.get("cut", "short") in ("short", "tuft", "side", "bald", "mohawk", "spiky"):
        made["cut"] = "bun" if old else "braids" if kid else "bob"
    if kind not in SHE and "wear" not in told and made.get("wear") == "dress":
        made["wear"] = "shirt"
    if made.get("wear") in ("space", "armor") and not re.search(r"\b(astronaut|space\w*|rocket|moon|knight|armou?r)\b", said, re.I):
        made["wear"] = "jacket"
    look = look_of(made)
    look["age"] = "kid" if kid else "old" if old else "adult"
    look["extras"] = [e for e in look["extras"] if not (e in ("beard", "mustache") and (kid or kind in SHE)) and not (e in ("eyepatch", "mask", "stethoscope", "badge") and e != told.get("extra")
                      and not re.search(r"\b(pirate|thief|burglar|robber|hero|doctor|nurse|vet|police\w*|sheriff)\b", said, re.I)) and e not in ("lash", "wrinkles")]
    look["extras"] += (["lash"] if kind in SHE else []) + (["wrinkles"] if old else [])
    look["top2"] = "#" + "".join(f"{round(int(look['top'][n:n + 2], 16) * .75):02x}" for n in (1, 3, 5))
    return look


def told_apart(looks, fixed):
    """Changes looks until nobody can be taken for somebody else: on a small screen that is the color of the clothes, and then the hair. looks: {name: look}. fixed: {name: the fields that the story itself names}."""
    tops, heads = {}, {}
    for name in sorted(looks, key=lambda n: "top" not in fixed.get(n, ())):  # Who has to keep a color chooses first.
        look = looks[name]
        if look["top"] in tops and "top" not in fixed.get(name, ()):
            look["top"] = next((c for c in (CLOTHS[n] for n in ("red", "blue", "yellow", "green", "purple", "orange", "white", "pink")) if c not in tops), look["top"])
            look["top2"] = "#" + "".join(f"{round(int(look['top'][n:n + 2], 16) * .75):02x}" for n in (1, 3, 5))
        tops[look["top"]] = name
        if look.get("legs") == look["top"] and look.get("wear") != "dress":
            look["legs"] = CLOTHS["navy"] if look["top"] != CLOTHS["navy"] else CLOTHS["brown"]
        head = lambda: (look.get("age"), look.get("cut"), look.get("hair"))
        if head() in heads:
            long = "lash" in look.get("extras", ())
            if "cut" not in fixed.get(name, ()):
                look["cut"] = next((c for c in (("long", "ponytail", "bun", "curly") if long else ("side", "curly", "tuft", "spiky")) if (look.get("age"), c, look.get("hair")) not in heads), look.get("cut"))
            if "hair" not in fixed.get(name, ()) and look.get("age") != "old":
                look["hair"] = next((c for c in (HAIRS[n] for n in ("black", "blond", "red", "brown")) if c not in {h for _, _, h in heads}), look["hair"])
        heads[head()] = name
    return looks


__all__ = ["Folk", "PEOPLE", "cast", "change", "look_of", "plain", "ready"]
