"""The people of the cartoons and films: who there is, and new ones that Spedicus puts together when a story needs them.

Those that come with him are in stage/people.js, which also says what each word means. His own, and changed ones, are kept
in people.json in his home, so that somebody looks the same in the next video.
"""
import json
import re
from pathlib import Path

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


def ready():
    """The names of the people that come with Spedicus."""
    text = (Path(__file__).with_name("stage") / "people.js").read_text(encoding="utf-8")
    return re.findall(r"^  '?([a-z][a-z ]*)'?:\{", text, re.M)


class Folk:
    """Everybody there is: the ready ones and Spedicus's own."""

    def __init__(self, home):
        self.file, self.ready = Path(home) / "people.json", ready()
        try:
            self.own = {n: look for n, look in json.loads(self.file.read_text(encoding="utf-8")).items() if isinstance(look, dict) and isinstance(look.get("extras", []), list)}
        except (OSError, ValueError, AttributeError):
            self.own = {}

    def keep(self, name, look):
        self.own[name] = look
        self.file.parent.mkdir(parents=True, exist_ok=True)
        draft = self.file.with_suffix(".tmp")
        draft.write_text(json.dumps(self.own, ensure_ascii=False, indent=1), encoding="utf-8")
        draft.replace(self.file)

    def voices(self):
        return {name: voice(look) for name, look in self.own.items()}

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
    heard, names = f" {re.sub(r'[^a-z-]+', ' ', said.lower())} ", []
    for name in film.folk.ready:  # Who is named and there already costs nothing.
        if name not in known and re.search(rf"\b{re.escape(name)}s?\b", heard):
            names.append(name)
    for made in found:
        name = plain(made["a_name"])
        if not name or name in (*known, *names, *PLACES, *SIZES, *FEELINGS, "narrator", "thing", "nothing") or not any(re.search(rf"\b{re.escape(w)}s?\b", heard) for w in name.split()):
            continue  # Nobody whom the story does not mention.
        if not (there := film.folk.find(name)):
            film.box.tell(f"Putting together a new person: the {name}.")
            look = look_of(made)
            look["clothes"] = dressed(film, name, look)
            film.folk.keep(there := name, look)
        if there not in names and there not in known:
            names.append(there)
    return names[:MOST + 1]


def change(film, name, wish):
    """Give somebody the look that the user asked for, and keep it."""
    from . import puppets
    old = named(film.folk.own.get(name) or puppets.looks().get(name) or {})
    made = film.ask("You choose how a cartoon person looks by filling in a form.", f"The person: {name}" + f"\nThe look now: {json.dumps(old)}" + f"\nThe user wants this: {wish}\n\nFill in the whole new look. Change what the user wants, and keep everything else as it fits this person.", form(**FIELDS))
    look = look_of(made)
    look["clothes"] = dressed(film, name, look, wish)
    film.folk.keep(name, look)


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


def dressed(film, name, look, wish=""):
    """The clothes in words, for the painter. The lists alone only know ordinary ones."""
    return " ".join(film.ask("You are the costume designer of an animated film.", f"The person: {name}\nThe look: {json.dumps(named(look))}" + (f"\nThe user wants: {wish}" if wish else "")
                             + f"\n\n{advice(film)}\n\nDescribe the clothes from the neck to the shoes in at most 40 words, so that everybody sees that this is a {name}.",
                             form(a_clothes={"type": "string", "maxLength": 300}))["a_clothes"].split()).strip(' ."')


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


def critic(film, name):
    """Looks at each painting of a new person as somebody who was not told who it is, and finds better words when it is not clear."""
    def look_at(part, picture, said):
        words = said["clothes" if part == "body" else "head"]
        wish = (film.folk.own.get(name) or {}).get("wish")
        seen = film.judge(picture, ("" if part == "body" else "Only the head is shown here, which is right. ") + "Who is this, by the clothes and the looks? It is a figure of an animated film, so a large head and large hands are right. The background is plain on purpose. Say in a few words which person or job it is and what they wear, and what is painted wrongly, such as a third arm or a piece of clothing that ends in the air, or nothing.",
                          form(a_shows={"type": "string", "maxLength": 160}, b_wrong={"type": "string", "maxLength": 160},
                               c_hat={"type": "string", "enum": ["no hat", "a hat without a peak", "the peak is in front, over the eyes", "the peak is at the back"]}))
        if not seen.get("a_shows"):  # A model without eyes.
            return None
        made = film.ask("You help a painter who has to paint a person for an animated film.", f"It was meant to be: {name}\nThe painter was told: {words}\nSomebody who looked at the "
                        f"picture saw: {seen['a_shows']}\nWrong or strange: {seen.get('b_wrong') or 'nothing'}"
                        + (f"\nOn the head: {seen.get('c_hat')}" if part != "body" else "") + (f"\nThe user wanted: {wish}" if wish else "") + f"\n\n{advice(film)}\n\nDoes the picture show what the painter was told, and could it be a {name}? It is good unless something important is missing or wrong. That it is a cartoon figure is right. "
                        f"If not, describe {'the clothes' if part == 'body' else 'the head with hair and hat'} again in at most 40 words, and say in one sentence what to remember for other persons.",
                        form(a_good=bool, b_better={"type": "string", "maxLength": 300}, c_lesson={"type": "string", "maxLength": 180}))
        better = " ".join(made["b_better"].split()).strip(' ."')
        if made["a_good"] or not better:
            return None
        if not film.box.private:
            learn(film.box.home, made["c_lesson"])
        film.box.tell(f"That does not look like a {name} yet. Painting it again with better words.")
        return {"clothes" if part == "body" else "head": better}
    return look_at


__all__ = ["Folk", "PEOPLE", "cast", "change", "look_of", "plain", "ready"]
