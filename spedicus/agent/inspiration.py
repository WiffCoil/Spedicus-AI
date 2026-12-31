"""Where a story can come from when nobody has an idea: old books, any text that the user names, and quarrels as people tell them on the internet.

He takes only what happens in it, in a few words, and never sees the text while he writes. So the people, the places and every sentence are his own. A plot that is more than a hundred
years old belongs to everybody. A post on Reddit belongs to whoever wrote it, and Reddit lets no program read along, so stories of that kind are made up from the beginning.
"""
import json
import random
import re
from pathlib import Path

from . import shorts, stories, web
from .cartoon import form

SHELF = json.loads(Path(__file__).with_name("bookshelf.json").read_text(encoding="utf-8"))
FILE, WINDOW = "inspired-by.json", 1500  # What was taken already, and how many words of a long book he reads: a few pages.
POSTS = re.compile(r"\breddit\w*|\br/\w+|\bsubreddits?\b|\baita\b|\bam i (?:the |in the )?(?:wrong|jerk|bad guy|asshole)\b", re.I)
BOOKS = re.compile(r"\b(?:ideas?|inspir\w+|based|story|stories|tale|film|video|plot|series)\b[^.?!\n]{0,40}\b(?:from|by|on|out of|like)\b[^.?!\n]{0,30}\b(?:books?|novels?|fairy ?tales?|fables?|classics?|other stories|old (?:story|stories|tales?)|literature)\b", re.I)
PLAIN = stories.telling("""reddit subreddit post posts style aita book books novel novels fairy tale tales fairytale fable fables classic classics old other library literature shelf inspired inspiration based plot famous series part parts from like video film
    story stories idea ideas read look""")
# What people quarrel about. Whoever tells it is sure to be right, and that is what the end is about.
QUARRELS = ["I would not give up my window seat on the plane, and then the whole row turned against me", "I put a lock on my lunch box at work, and now nobody talks to me", "I did not invite my sister to my wedding, and she came as somebody else's guest",
            "I sold the ugly vase from my mother-in-law, and she asks about it every Sunday", "My roommate charges me rent for his cat", "I told my neighbor that his singing sounds like a sick goat, and he entered a contest because of it",
            "I ate the last piece of cake at a party where I did not know anybody", "My best friend named her dog after me and says that it is an honor", "I pretended for a year that I can speak French, and now my boss sends me to Paris",
            "I took back my wedding present because they never said thank you", "My brother lives in my garage and tells everybody that the house is his", "I won the raffle with a ticket that I had found on the floor, and the owner stood next to me",
            "I called a tow truck for the car in front of my door", "My aunt wears white to every wedding, and I spilled something on purpose", "I let my nephew win at chess for years, and now he wants to play for money", "I fixed the noisy pipe of my neighbors, and now they have no water",
            "I followed the man who feeds my cat, because the cat is getting too fat", "I read a letter that was not for me, and I answered it"]
TELLING = " It is told by the one it happened to, who says \"I\", as people tell a quarrel on the internet: sure to be right. Everybody around takes a side. At the end one small thing comes out that shows who was really wrong."
ASK = """Here is a part of a text:

{text}

A writer looks for the bare bones of a new story in it. In your own words, without any name and without any sentence from the text, fill in:
- "a_who": who it is about, in at most 8 words, such as "a proud old ghost".
- "b_goes": what they want and what goes wrong, in at most 30 words.
- "c_turn": how it turns at the end, in at most 20 words. If the text does not tell it, think of a surprising end."""


def wanted(asked):
    """Whether the user wants an idea from somewhere: "reddit", "books" or ""."""
    return "reddit" if POSTS.search(asked or "") else "books" if BOOKS.search(asked or "") else ""


def about(idea):
    """What an idea says besides where it should come from, or ""."""
    idea = idea.strip() if isinstance(idea, str) else ""
    return "" if stories.open_wish(idea) or not stories.telling(idea) - PLAIN - stories.telling(" ".join(stories.OPEN | stories.FLAVOR)) else idea


def _pick(home, name, options, wish="", keep=True, dice=random):
    """(One that was not taken lately, whether it fits the wish). Those that fit the wish come first."""
    try:
        past = json.loads((home / FILE).read_text(encoding="utf-8"))
        past = past if isinstance(past, dict) else {}
    except (OSError, ValueError):
        past = {}
    had = [n for n in past.get(name, []) if isinstance(n, str)] if isinstance(past.get(name), list) else []
    text = lambda one: one if isinstance(one, str) else " ".join(one.values())
    key = lambda one: one if isinstance(one, str) else one["title"]
    near = stories.telling(wish) - PLAIN
    fits = [o for o in options if near and len(near & stories.telling(text(o))) >= min(2, len(near))]
    good = fits or options
    fresh = [o for o in good if key(o) not in had] or good
    one = dice.choice(fresh)
    if keep:
        try:
            (home / FILE).write_text(json.dumps({**past, name: [*(h for h in had if h != key(one)), key(one)][-(len(options) - 4):]}, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass  # The film matters more.
    return one, bool(fits)


def bones(who, goes, turn, wish="", dice=random):
    """The idea for a new story. With a wish, that is what it is about, and the bones only say how it goes."""
    core = f"{goes}, {turn}"
    if wish:
        return f"{wish}. It goes like this: {core}"
    return f"{core}. It happens today, to {who or dice.choice(stories.WHO)}"


def from_shelf(home, wish="", keep=True, dice=random):
    """(idea, where it comes from) of one of the old books."""
    book, fits = _pick(home, "books", SHELF, wish, keep, dice)
    return bones("", book["goes"], book["turn"], "" if fits else wish, dice), f"\"{book['title']}\", {book['by']}, {book['year']}"


def from_quarrel(home, wish="", keep=True, dice=random):
    """(idea, where it comes from): a quarrel as on Reddit, which nobody posted."""
    said = wish or _pick(home, "reddit", QUARRELS, "", keep, dice)[0]
    return said.rstrip(".!? ") + "." + TELLING, "I made it up in the style of Reddit. It is nobody's post"


def named(title):
    """The book on the shelf that is meant, or None."""
    bare = lambda s: set(shorts.bare(s).split()) - {"the", "a", "an", "of", "and", "by", "book", "story"}
    want = bare(title)
    return next((b for b in SHELF if want and bare(b["title"]) and (bare(b["title"]) <= want or want == bare(b["title"].split(" ")[-1]) or want <= bare(b["title"]) and len(want) > 1)), None)


def from_text(box, ask, text, wish="", dice=random):
    """The bare bones of a text. Of a whole book, he opens it somewhere and reads a few pages."""
    words = text.split()
    if len(words) > WINDOW:
        at = dice.randrange(0, len(words) - WINDOW)
        text = " ".join(words[at:at + WINDOW])
    line, known, best = {"type": "string", "maxLength": 260}, stories.runs(text, 5), None
    for _ in range(3):
        made = ask("You read stories for a writer and tell them what happens in them.", ASK.format(text=text), form(a_who=line, b_goes=line, c_turn=line), steady=False)
        made = [" ".join(str(made.get(k) or "").split()).strip(' ."') for k in ("a_who", "b_goes", "c_turn")] if isinstance(made, dict) else ["", "", ""]
        if not made[1] or not made[2]:
            continue
        taken = any(stories.runs(m, 5) & known for m in made)
        if not taken:
            best = made
            break
    if not best:
        raise ValueError("I could not make out what happens in that text. Tell me in one or two sentences what the story should be about.")
    return bones(*best, wish, dice)


def from_source(box, ask, source, wish="", keep=True, dice=random):
    """(idea, where it comes from) of what the user named: a text in the chat, a file, a page, or the title of a book."""
    source = source.strip()
    if len(source.split()) > 25:
        return from_text(box, ask, source, wish, dice), "the text that you gave me. Only what happens in it is taken over, the words and the people are new"
    if re.search(r"\breddit\.com\b|\bredd\.it\b", source, re.I):
        raise ValueError("Reddit does not let programs read its pages. Tell the user to copy the text of the post into the chat, and then it works.")
    if re.match(r"https?://|www\.", source, re.I):
        if not box.online:
            raise ValueError("The internet is switched off, so that page cannot be read.")
        try:
            address, title, text = web.read(source)
        except (web.WebError, OSError) as exc:
            raise ValueError(f"That page could not be read: {exc}. The user can copy its text into the chat instead.") from exc
        return from_text(box, ask, text, wish, dice), f"{title} ({address})"
    if re.fullmatch(r"\S.{0,200}\.(?:txt|md|text|markdown)", source, re.I):
        return from_text(box, ask, box.read_whole(source), wish, dice), source
    if book := named(source):
        return bones("", book["goes"], book["turn"], wish, dice), f"\"{book['title']}\", {book['by']}, {book['year']}"
    if box.online:  # What happens in a book is told on many pages. The first one that can be read is enough.
        try:
            for _, address, _ in web.search(f"{source} plot summary")[1][:4]:
                try:
                    text = web.read(address)[2]
                except (web.WebError, OSError):
                    continue
                if stories.telling(source) & stories.telling(text[:4000]):
                    return from_text(box, ask, text[:9000], wish, dice), f"what is told on the internet about {source}. Only the idea is taken over"
        except (web.WebError, OSError):
            pass
    raise ValueError(f"I do not know what happens in {source}. Put its text into a file or into the chat, or tell the user to name another book.")


def find(box, ask, idea="", source="", asked="", keep=True, dice=random):
    """(idea, where it comes from) for a new story, or (idea, "") if it needs none. source: "books", "reddit", or what the user named."""
    source, wish = source.strip() if isinstance(source, str) else "", about(idea)
    if source.lower().strip(" .!\"'") in ("", "null", "none", "n/a", "auto"):
        source = wanted(asked)
        if not source and not wish and stories.open_wish(idea or "a story") and not (stories.telling(idea) & stories.telling(" ".join(stories.FLAVOR))):  # Nobody said anything. He looks around by himself.
            source = dice.choice(("", "books", "reddit"))
    if not source:
        return idea, ""
    if (kind := "reddit" if POSTS.fullmatch(source) or re.fullmatch(r"(?:the )?(?:reddit|posts?|internet)(?:[- ]\w+)*", source, re.I) else "books" if re.fullmatch(r"(?:(?:an?|the|some|any|old|other|classic|famous) )*(?:books?|novels?|stories|story|classics?|fairy ?tales?|fables?|library|shelf)", source, re.I) else ""):
        return (from_quarrel if kind == "reddit" else from_shelf)(box.home, wish, keep, dice)
    return from_source(box, ask, source, wish, keep, dice)
