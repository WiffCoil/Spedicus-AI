"""An art style is a scheme and no filter.

A filter lies over a film that was shot anyway: the same people in the same room do the same thing, only in other colours.
A scheme makes the film itself. It has its own kinds of scenes, its own people, its own way to move, to go on to the next
scene and to write. stage/schemes.json says in words what the scenes of a scheme are and when they fit, Spedicus chooses one
for each line and the words that are seen in it, and stage/scheme_ID.js draws them.

To make a new one: think of what that thing does in real life (a book is opened, a board is wiped, a sign flickers), write
eight or more scenes that only it can have into schemes.json, and draw them in scheme_ID.js. If a scene would work just as
well in another style, it is not finished.
"""
import json
import re
from pathlib import Path

from . import cartoon, shorts, styles

ALL = json.loads((Path(__file__).with_name("stage") / "schemes.json").read_text(encoding="utf-8"))
ROLE = "You stage films. An art style is no filter that lies over a finished film: it has its own scenes, its own people and its own way to move. You choose which of its scenes tells a line best."
BELIEF = re.compile(r"\b(say|says|said|think|thinks|thought|believe[sd]?|blame[sd]?|swear|guess|sounds? (like|right)|everybody|everyone|most people|rumou?r|myth|legend|supposed)\b", re.I)
TRUTH = re.compile(r"\b(but|actually|really|in fact|nope|wrong|instead|truth|true)\b", re.I)
STEPS = re.compile(r"\b(then|first|next|after|until|again|round|every time|over and over|turns? (in)?to|becomes?|so that|step|from .+ to|and .+ and)\b|,.+,", re.I)
INTO = re.compile(r"\b(turn(s|ed)?|chang(es|ed)) (it |them )?into\b|\b(becomes?|became)\b", re.I)  # Before and after.
CONTRAST = re.compile(r"\b(but|not|instead|than|while|more|less|before|after|or|only|without|though|whereas|\w+er and \w+er)\b|n't\b", re.I)
CHASE = re.compile(r"\b(chas(es?|ed|ing)|follow(s|ed|ing)?|hunt(s|ed|ing)?|attacks?|escapes?|runs? (after|away)|ran (after|away)|comes? (for|after|closer)|coming|catch(es)?|danger(ous)?|monsters?)\b", re.I)
CHANGE = re.compile(r"\b(more and more|less and less|(?:gets?|getting|has|have|with|needs?|makes?) (?:\w+ )?(?:more|less|fewer)|grow(?:s|ing)?|grew|shr[iu]nks?|shrinking|swell(?:s|ing)?|fills? up|hotter|colder|warmer|cooler|bigger|larger|smaller|higher|lower|longer|shorter|taller|wider|thicker|thinner|heavier|lighter|deeper|stronger|weaker|louder|fuller|emptie[rs]|(?:go|goes|going|went|keeps? going) (?:up|down)(?! (?:the|a|his|her|your|to|into|in)\b)|ris(?:e|es|ing)|rose|(?:level|price|number|temperature|fever|pressure|sugar|heat|rate|speed|count)s? (?:\w+ )?(?:falls?|fell|drops?|dropped|sinks?|climbs?|jumps?|doubles?))\b", re.I)  # Something gets more or less of it. "Blood rushes down into your legs" is a way to go, and nothing grows.
UPS = re.compile(r"\b(wak(?:es?|ing)|woke|gets?|got|stands?|stood|gives?|gave|picks?|sits?|sat|lies?|lay|shows?|ends?|throws?|threw|looks?|made|makes?|jump(?:s|ed)?|hops?|climb(?:s|ed)?|speeds?|slows?|calms?|bends?|comes?|came) (up|down)\b", re.I)  # Who wakes up does not grow.
TROUBLE = re.compile(r"\b(dies?|dead|broken?|breaks?|ruin(s|ed)?|fails?|lost|loses?|stops?|stuck|never|too late|wrong|worse|hurts?|kills?|gone|empty|nothing|bad|trouble|trap(ped)?|cannot|can't)\b", re.I)
TURNS = re.compile(r"\b(but|actually|really|in fact|nope|instead|truth is)\b", re.I)  # After this comes what is true.
# Somebody does something: "You wake up in the kitchen with a fork". Then that somebody has to be seen, and not the fork by itself.
DOER = re.compile(r"^(?:(?:and|but|so|then|now|at night|at first|in the (?:morning|evening|end)|it is (?:\w+ )?\w+ to|one (?:day|night)|every (?:day|night|morning)),? )*(?:(?<= to )(?=\w)|(?:you|he|she|they|we|(?:some |most |many |the |a |an |two |three |your )?(?:people|men|man|women|woman|children|child|kids?|boys?|girls?|king|queen|"
                  r"knights?|pirates?|sailors?|soldiers?|doctors?|farmers?|monks?|cooks?|workers?|scientists?|astronauts?|thieves|thief|burglars?|mom|mother|dad|father|grandma|grandpa|friends?|teachers?|judges?|wizards?))\b)(?!'d)"
                  r"(?! (?:can |may |might |could |also |just |even )?(?:see|sees|know|knows|need|needs|have to|has to|think|thinks|say|says|said|thought|believed?|hear|feel|smell|are made|want)\b)", re.I)
PEOPLE = set("people person persons man men woman women child children kid kids boy boys girl girls everybody everyone someone somebody nobody friend friends".split())
BODY = ("sneezes", "coughs", "yawns", "shivers", "scratches", "sweats", "is dizzy", "blushes", "hiccups", "bites nails", "holds the belly", "feels sick", "has to go", "stretches", "sleeps", "screams", "covers the ears", "covers the nose", "wakes up", "waves", "cries", "claps", "shakes the head", "breathes", "whispers", "rubs the eyes", "looks up")  # What a body does by itself. It is seen on somebody.
VAGUE = re.compile(r"(?:ed|ing|ly)$|^(?:always|between|stays?|alive|catch(?:es)?|together|each|slips?|past|travels?|feels?|become|becomes|dries|sends?|ends?|says?|hear|hears|own|like|big|small|good|bad|great|more|less|much|many|several)$", re.I)  # Words that are poor labels.
BUST = re.compile(r"\b(?:neck|head|face|forehead|chin|belly|back|nose|mouth|ear|eye|throat|hair|scalp|cheeks?|shoulder|knee|elbow|foot|hand|wrist|ankle|jaw bone|concussion|ponytail|braid)$")  # Nobody holds somebody else's head in both hands.
HELD = ("holds", "eats", "throws", "gives", "looks closely", "hugs", "drinks", "brushes", "scrolls", "reads", "writes", "stirs", "smells", "pours", "types", "lifts", "plays", "cuts", "sweeps", "takes a photo", "blows on")
HANDS = (*HELD[6:], "eats")  # What a hand does with something small.  # The thing is in a hand.
GRAB = re.compile(r"\b(hold|held|eat|ate|bite|throw|threw|give|gave|hug|hand|pick|grab|take|took)", re.I)
HUGE = set("orca narwhal beluga manatee yak wildebeest okapi emu cougar antelope ostrich griffin elephant giraffe whale shark dinosaur dragon horse cow camel bear lion tiger gorilla crocodile rhinoceros hippopotamus house car truck bus train airplane rocket ship tree tower castle bridge mountain volcano "
           "refrigerator oven bathtub toilet bed couch factory tractor ambulance sun moon earth".split()) | {"washing machine"}  # Nobody holds one of these in a hand.
# How tall things are in the world, in metres. The blueprints know it: a door is taller than a man, in every style.
TALL = {part.get("picture") or part.get("thing") or part.get("beast") or name: round(sum(part["h"]) / 2, 2) for name, part in json.loads((Path(__file__).with_name("stage") / "blueprints.json").read_text(encoding="utf-8"))["parts"].items()}
TALL |= {name: tall for name, tall in {"refrigerator": 1.85, "open refrigerator": 1.85, "open door": 2.1, "car": 1.5, "bus": 2.8, "truck": 2.6, "train": 3, "ship": 4, "horse": 1.9, "bear": 1.9, "griffin": 2.2, "dragon": 3, "tree": 4, "deciduous tree": 4, "evergreen tree": 4, "palm tree": 4,
                                     "house": 5, "bridge": 4, "tower": 5, "factory": 5, "eiffel tower": 8, "snow-capped mountain": 8, "giraffe": 4, "elephant": 3}.items() if name not in TALL}
CARRIED = {"spear", "flag", "surfboard", "cello", "ladder", "harp", "sewing dummy", "hammock", "cattails", "crystals", "pipes"}  # Long, but one can hold it.
HUGE |= {name for name, tall in TALL.items() if tall >= 1.3} - CARRIED
TINY = set("egg ant bee fly mosquito ladybug butterfly spider snail worm caterpillar cricket coin key ring gem pill seed bean kernel chestnut cherry cherries strawberry olive candy lollipop button needle pin nail screw bolt tooth droplet snowflake dice "
           "marble bullet microbe virus germ cell cookie match matchstick stamp ticket battery peanut grape grapes blueberries popcorn tick louse leech".split())
# How big animals are beside each other. Without this a coyote was as small as the opossum it hunted, and an apple bigger than both.
BEASTS = {1.3: "mouse rat hamster mole frog toad lizard sparrow robin canary chick crab shrimp goldfish hummingbird quail salamander chameleon bat", 1.7: "squirrel hedgehog guinea+pig pigeon dove crow magpie parrot blue+jay red+cardinal kingfisher puffin seagull falcon hawk ferret naked+mole+rat kiwi+bird snake turtle duck octopus",
          2: "cat opossum raccoon rabbit skunk chicken rooster owl eagle goose meerkat armadillo fox badger otter platypus pelican heron stork flamingo turkey lemur wombat koala penguin porcupine pangolin sloth monkey", 2.7: "dog coyote jackal wolf hyena lynx sheep goat pig boar swan seal kangaroo deer donkey reindeer leopard cheetah "
          "black+panther chimpanzee baboon orangutan llama panda tapir aardvark anteater capybara",
          3.2: "horse cow ox camel bear lion tiger gorilla crocodile moose zebra walrus cougar antelope ostrich emu okapi yak wildebeest manatee beluga narwhal unicorn pegasus swordfish", 3.8: "elephant giraffe whale orca shark mammoth rhinoceros hippopotamus dinosaur triceratops stegosaurus dragon griffin"}
BEASTS = {name.replace("+", " "): size for size, names in BEASTS.items() for name in names.split()}
MORSEL = re.compile(r"\b(apple|pear|plum|peach|lemon|orange fruit|lime|banana|fig|mushroom|carrot|tomato|potato|onion|egg|acorn|walnuts?|peanuts?|almonds?|cookie|bread|cheese|sandwich|hamburger|hot dog|slice of pizza|doughnut|cut of meat|poultry leg|bone|heart|brain|lungs|stomach|liver|kidneys?|eye|ear|tooth|nose|tongue)\b")
CHILDREN = {"piglet", "kitten", "puppy", "puppie", "lamb", "duckling", "chick"}
LITTLE = cartoon.COMMON | set("look looks see sees watch belongs because when until who she her his him they their them this that these those with from your you about into than then does did doing very really just even still been have has had was were will "
                              "would could should what where which there here every some any all its it's a an the and but or so not strange weird crazy part here's while why how often once alone ever yet also again almost maybe may might can could enough nobody somebody anybody everybody anyone everyone want wants wanted got only met near later took take takes without thing things after before still board never let lets don't won't can't isn't hide hides hidden keep keeps put puts start starts stop stops come comes go goes went make makes made give gives find finds happen happens need needs use uses try tries sit sits stand stands close open turn turns".split())


def of(style):
    """The scheme of a style, or None for a style that only paints over the usual film."""
    return ALL.get(style["id"]) if styles.has_scheme(style) else None


def scales(thing, also):
    """How much smaller one of two things has to be drawn when they stand next to each other: {name: scale}. An egg is not as tall as a lion."""
    if not thing or not also or thing == also:
        return {}
    size = lambda name: 3 if name in HUGE else 1 if name.split()[-1] in TINY or name.rstrip("s") in CHILDREN else 2
    if thing in BEASTS or also in BEASTS:
        one, two = (BEASTS.get(name) or (-.3 if MORSEL.search(name) else 3.6 if name in HUGE else size(name)) for name in (thing, also))
        return {also if one > two else thing: round(max(.3, .68 ** abs(one - two)), 2)} if abs(one - two) > .25 else {}
    apart = size(thing) - size(also)
    return {also if apart > 0 else thing: {1: .72, 2: .5}[abs(apart)]} if apart else {}

# Where somebody can go through the country. "nowhere" is no place at all, so there it is only an image.
_PLACES = json.loads((Path(__file__).with_name("stage") / "blueprints.json").read_text(encoding="utf-8"))["places"]
WATER = {"sea", "ship deck", "swimming pool"}
LAND = {"nowhere", *(name for name, place in _PLACES.items() if place.get("outside") and not place.get("own"))} - WATER


def fits(scene, shot, say, words):
    """Whether a kind of scene can show this line at all."""
    need, person = scene["needs"], shot["who"] != "nobody"
    if scene.get("land") and (place := shot.get("place", "nowhere")) not in LAND and (person or place in WATER):  # A pirate who ran down the stairs of his ship once did it between hills and pines.
        return False
    if need and need != "people" and scene["marks"] > 1 and len(words) < 2 or need not in ("", "people", "belief", "truth") and not shot["thing"] and not (scene.get("alone") and person):  # "alone": with people it is a picture even without a thing.
        return False
    return {"": True, "thing": bool(shot["thing"]), "number": bool(shot["shout"]), "steps": bool(STEPS.search(say)) and len(words) > 2, "contrast": bool(CONTRAST.search(say)), "people": bool(BELIEF.search(say)),
            "chase": bool(shot["thing"]) and bool(CHASE.search(say)), "belief": bool(BELIEF.search(say)), "truth": bool(BELIEF.search(say) and TRUTH.search(say) and right(say)), "change": bool(CHANGE.search(UPS.sub("", say))), "trouble": bool(TROUBLE.search(say)), "person": person}[need]


def words_of(say):
    """The words of a line that mean something by themselves, in their order."""
    return list(dict.fromkeys(w for w in re.findall(r"[\w'-]+", say) if len(w) > 2 and not {w.lower(), re.sub(r"'(s|re|ll|ve|d|m)$", "", w.lower())} & LITTLE and not re.search(r"n't$", w)))


def right(say):
    """What a line says is true, after the wrong idea, or "". "You'd think it burns like a candle, but that's wrong" does not tell it."""
    turn = max(TURNS.finditer(say), key=lambda m: m.start(), default=None)
    rest = say[turn.end():] if turn else ""
    return rest if [w for w in words_of(rest) if w.lower() not in ("wrong", "true", "truth", "right", "false", "that's", "it's", "case", "nonsense", "myth", "way")] else ""


def marks(chosen, say, most):
    """The words that are seen in a scene. Only what the voice says, short, in the order in which it says them, so that eye and ear get the same."""
    bare, found = f" {shorts.bare(say)} ", {}
    for text in chosen or []:
        text = " ".join(re.sub(r"[^\w '%$!?-]", "", str(text)).split())
        plain = shorts.bare(text)
        if plain and words_of(text) and len(text) <= 18 and len(plain.split()) <= 3 and f" {plain} " in bare and not any(plain in shorts.bare(o) or shorts.bare(o) in plain for o in found.values()):
            found[bare.index(f" {plain} ")] = text
    return [found[at] for at in sorted(found)][:most]


def apart(say, one, two, named):
    """Whether a line speaks of two things, each by itself: "the nest is huge and the egg is heavy", but not "the griffin egg"."""
    words = [named(w) if w.lower() not in LITTLE else "" for w in re.findall(r"[\w'-]+", say)]
    a, b = ([n for n, w in enumerate(words) if w == name] for name in (one, two))
    return bool(one and two and one != two) and all(any(all(abs(n - m) > 1 for m in there) for n in here) and there for here, there in ((a, b), (b, a)))


def pair(shot, say, words, named):
    """Two different pictures for a contrast, or None: twice the same candle, once red and once blue, is none."""
    found = list(dict.fromkeys(filter(None, map(named, words))))
    if turn := INTO.search(say):
        was, now = (next(filter(None, map(named, words_of(part))), "") for part in (say[:turn.start()], say[turn.end():]))
        if now and now != was:  # Without a name for what it was, stage() puts there what the film is about.
            return was, now
    if len(found) > 1:
        return found[0], found[1]
    also = shot.get("also")
    if also and shot["thing"] and also != shot["thing"]:
        return also, shot["thing"]
    return (shot["thing"], found[0]) if found and shot["thing"] and found[0] != shot["thing"] else None


def choices(scheme, shot, say, seen, named=None, new=False, acts=False):
    """The kinds of scenes for this line: those that fit, without the two just seen and without those that were seen often enough."""
    words = words_of(say)
    can = [name for name, scene in scheme["scenes"].items() if fits(scene, shot, say, words) and (seen or not scene.get("later"))]  # Where the title would lie over its words.
    if named and not pair(shot, say, words, named):
        can = [name for name in can if scheme["scenes"][name]["needs"] != "contrast"] or can
    if INTO.search(say) and shot["thing"] and len(words) > 1:  # What it was and what it became belong next to each other, and not both on one thing.
        can = [n for n, scene in scheme["scenes"].items() if scene.get("becomes") and (not named or scene["needs"] != "contrast" or pair(shot, say, words, named))] or can
    if new:  # "Look at the big nest where an ostrich lays her egg": both have to be there, and most scenes have room for one.
        can = [n for n in can if scheme["scenes"][n].get("both") or scheme["scenes"][n]["needs"] == "contrast"] or can
    if acts:  # Something happens to the thing. A scene that only shows it, or its name, would leave that out.
        can = [n for n in scheme["scenes"] if scheme["scenes"][n].get("acts") and (scheme["scenes"][n]["needs"] in ("", "thing", "steps", "change", "contrast") or n in can) and (seen or not scheme["scenes"][n].get("later")) and (not new or scheme["scenes"][n].get("both"))] or can
    if shot.get("on") or shot["who"] != "nobody" and shot["does"] in HANDS:  # Somebody sits on a chair or drinks: that needs the whole stage. Not for ever the same one, if another scene shows people as well.
        whole = [n for n in can if scheme["scenes"][n].get("often")] or [n for n, scene in scheme["scenes"].items() if scene.get("often")]
        return whole + ([] if shot.get("on") else [n for n in can if scheme["scenes"][n]["needs"] == "" and scheme["scenes"][n].get("both") and n not in [*whole, *seen[-1:]]])
    if shot["who"] != "nobody" and shot["does"] in BODY:  # One has to see who cries or takes a deep breath, and no small figure that hops over the word "cry".
        seen_ = [n for n, scene in scheme["scenes"].items() if (n in can or scene.get("often")) and (scene["needs"] == "" or scene["needs"] == "trouble" and scene.get("both")) and (scene.get("often") or n not in seen[-1:] and seen.count(n) < 2)]
        return [n for n in seen_ if n not in seen[-1:]] if seen[-2:] == seen[-1:] * 2 and len(seen_) > 1 else seen_
    if shot["who"] != "nobody" and not new and DOER.search(say) and (shown := [n for n in can if scheme["scenes"][n]["needs"] != "thing" and n not in seen[-1:] and seen.count(n) < (5 if scheme["scenes"][n].get("often") else 2)]):
        return shown  # The line tells what somebody does.
    fresh = [n for n in can if n not in seen[-2:] and seen.count(n) < (4 if scheme["scenes"][n].get("often") else 2)]
    return fresh or [n for n in can if n not in seen[-1:]] or can


def request(scheme, shot, say, number, count, can, seen):
    scenes = "\n".join(f'- "{name}": {scheme["scenes"][name]["is"]}. ' + (f'Up to {scheme["scenes"][name]["marks"]} words can be read in it.' if scheme["scenes"][name]["marks"] else "Nothing is written in it.") for name in can)
    return f"""The film: {scheme["idea"]}
Its people: {scheme["people"]}.

Line {number} of {count}: "{say}"
In it: {shot["thing"] or "no thing"}{f' and {shot["also"]}' if shot["also"] else ""}; {f'{shot["who"]}, who {shot["does"]}' if shot["who"] != "nobody" else "nobody"}; {f'the {shot["thing"]} {shot["thing_does"]}; ' if shot["thing"] and shot["thing_does"] != "sits" else ""}the place is {shot["place"]}.

The scenes that can show it:
{scenes}
{f"Just seen: {', '.join(seen[-2:])}." if seen else "It is the first picture, so it has to stop somebody who is scrolling."}

- "a_shows": in one sentence, what is seen, so that somebody without sound understands this line.
- "b_scene": the scene that shows it best.
- "c_marks": the words that can be read in it, 1 to 3 words each, copied from the line, in the order in which they are said. The most telling ones: names of parts, what goes in, what comes out, what changes. None if nothing is written in it."""


ALIKE = re.compile(r"(?<=\w)(?<!\b[Yy]ou)(?<!\bwe)(?<!\bthey)(?<!\bpeople) (?:just |almost |exactly )?like (?:you|he|she|they|it|an?|the|your|his|her)\b[^.,;:?!]*", re.I)


def stage(style, shots, lines, ask, chance, called=lambda text: "", stands=lambda say, thing: True):
    """Gives every shot its scene and the words in it. ask(number, request, form) is his choice, or None if he found none; chance chooses then.
    called(text) is the thing on the stage that a text names, or "". stands(say, thing): whether the line means that thing. "It tears him to pieces" has no tears."""
    scheme, seen, told, known = of(style), [], [], set()
    for number, (shot, line) in enumerate(zip(shots, lines), 1):
        say = line["say"]
        tells = ALIKE.sub("", say)  # "You cry like you lost your best friend": no friend stands there in big letters.
        named = lambda text, say=say: thing if (thing := called(text)) and stands(say, thing) else ""
        can = choices(scheme, shot, say, seen, named, bool(shot["also"]) and (shot["also"] in line.get("named", ()) and shot["also"] not in known or apart(say, shot["thing"], shot["also"], named) or shot["thing_does"] in ("goes in", "comes out") or shot["who"] == "nobody" and shot["thing"] in BEASTS), bool(line.get("plan")) and not INTO.search(say))
        known |= {shot["thing"], shot["also"]}
        form = cartoon.form(a_shows={"type": "string", "maxLength": 200}, b_scene=can, c_marks={"type": "array", "maxItems": 4, "items": {"type": "string", "maxLength": 18}})
        made = (ask(number, request(scheme, shot, say, number, len(lines), can, seen), form) if len(can) > 1 or scheme["scenes"][can[0]]["marks"] else None) or {}
        sure = [n for n in can if scheme["scenes"][n]["needs"] != "truth"]  # What is wrong and what is true, only he can say. Words that a rule picked could turn that round.
        name = made.get("b_scene") if made.get("b_scene") in can else chance.choice([n for n in sure if not scheme["scenes"][n].get("often")] or sure)
        one = scheme["scenes"][name]["needs"] == "thing"  # A word on a picture of one thing names that thing or a part of it. "Egg" on an ostrich is wrong.
        about = lambda w: not one or named(w) in ("", shot["thing"]) and w.lower() not in PEOPLE
        words = marks([w for w in made.get("c_marks") or [] if about(str(w))], tells, scheme["scenes"][name]["marks"])
        if name not in sure and (len(words) < 2 or f" {shorts.bare(words[1])} " not in f" {shorts.bare(right(say))} "):  # Green is only what the line calls true.
            name = chance.choice(sure)
        most = scheme["scenes"][name]["marks"]
        words = words[:most]
        if len(words) < min(most, 2):  # He copied too little. The words of the line itself are right in any case.
            more = sorted((w for w in words_of(tells) if about(w)), key=lambda w: (not named(w), shorts.stem(w.lower()) not in shorts.bare(shot["thing"] or ""), bool(VAGUE.search(w)), -len(w)))
            sure_ = [w for w in more if named(w) and w.lower() not in {x.lower() for x in words}]
            words = marks([*words, *(sure_ + [w for w in more if w not in sure_])[:min(most, max(len(sure_), 2 - len(words)))]], say, most)  # What names a thing, and else two words at most: "never" and "let" are no labels.
        shot.update(scene=name, marks=words)
        if shot["who"] != "nobody" and shot["does"] not in HELD and shot["thing"] and shot["thing"] not in HUGE and re.search(r"\bin (your|his|her|their|one|each|both|the) hands?\b", say, re.I):
            shot["does"] = "holds"  # "You wake up with a fork in your hand": no fork as tall as a man beside him.
        if shot["does"] in HELD:
            hand, two = GRAB.search(say), shot["also"] and shot["also"] != shot["thing"] and shot["also"] in line.get("named", ())
            if hand and two and shot["thing"] in HUGE and shot["also"] not in HUGE:
                shot.update(thing=shot["also"], also=shot["thing"])  # "You hold a griffin egg": the egg is in the hand.
            elif shot["thing"] in HUGE or BUST.search(shot["thing"] or "") or two and not hand and shot["does"] not in HANDS and scheme["scenes"][name].get("both"):
                shot["does"] = "points"  # Nobody holds an ostrich in one hand, and what is held hides what stands beside it.
        if scheme["scenes"][name]["needs"] == "steps" or scheme["scenes"][name].get("each"):  # A picture for each word.
            shot["shows"] = [named(w) for w in words]
        if number == 1:  # The first moment belongs to the title.
            shot["label"] = ""
        if scheme["scenes"][name]["needs"] == "contrast" and len(words) > 1:  # Next to "bread" one sees bread, and next to "stone" a stone.
            one, two = named(words[0]), named(words[1])
            shot.update(thing=two or shot["thing"], also=one if one and one != (two or shot["thing"]) else shot["also"])
        if scheme["scenes"][name].get("becomes") and (turn := INTO.search(say)):  # First what it was, then what it is now, in words and in pictures.
            was, now = ([w for w in words_of(part)] for part in (say[:turn.start()], say[turn.end():]))
            if was and now:
                first = next((w for w in was if named(w)), next((w for w in was if w in words), was[0]))
                last = next((w for w in now if named(w)), next((w for w in reversed(now) if w in words), now[-1]))
                main = max((s["thing"] for s in shots if s["thing"]), key=[s["thing"] for s in shots].count, default="")
                now_, was_ = named(last) or shot["thing"], named(first) or main
                shot.update(marks=[first, last], thing=now_, also=was_ if was_ != now_ else "")
        if scheme["scenes"][name]["needs"] == "contrast" and shot["also"] in ("", shot["thing"]) and (two := pair({**shot, "also": ""}, say, words_of(say), named)):
            shot.update(also=two[0], thing=two[1])
        if shot["who"] != "nobody" and scheme["scenes"][name]["needs"] in ("", "trouble") and (tall := {n: TALL[n] for n in (shot["thing"], shot["also"]) if n in HUGE and n in TALL}):
            shot["tall"] = tall
        shot["scales"] = scales(shot["thing"], shot["also"]) if scheme["scenes"][name].get("both") else {}
        for extra in ("shout", "label"):
            if scheme["scenes"][name]["needs"] != "number" and shorts.bare(shot.get(extra) or "") in {shorts.bare(w) for w in words}:
                shot[extra] = ""  # It can be read there already.
        seen.append(name)
        told.append(f"{number}. {name}: {made.get('a_shows') or say}")
    return told
