"""Film school: how Spedicus makes an acted-out cartoon, step by step.

It is taught the way a person would teach it: one small task at a time, with a worked example, and a
check that says what is wrong in words it can use. The model invents and chooses. Code holds it to
the rules, and stage/play.js draws what it chose. Things it has to draw itself are looked at without
saying what they should be; only one that is recognized goes into the sketchbook, where it stays.
"""
import base64
import difflib
import json
import os
import random
import re
import shutil
from pathlib import Path

from . import addons, live, paint, realistic, shorts, sound, styles, voices
from .library import words

ENDING = "Subscribe for more."
MADE_BY = "This video was made by AI."
TRIES, MOST_PARTS = 3, 16
FAR = ["castle", "tower room", "cave", "mountain", "old village", "harbor", "ship", "train", "attic", "library", "market", "snow", "desert", "campfire", "swamp"]  # Where stories go. Films that explain have their own, see explain.py.
PLACES = ["bedroom", "kitchen", "bathroom", "living room", "street", "car", "laundry room", "park", "school", "office", "shop", "space", "sea",
          "inside the body", "nowhere", "forest", "beach", "farm", "restaurant", "hospital", "garden", "bus", "roof", "hallway", *FAR]
PEOPLE = ["you", "mom", "dad", "grandma", "kid", "friend", "boss", "nobody"]
ACTS = ["stands", "walks", "runs", "jumps", "falls", "points", "holds", "eats", "throws", "hides", "sleeps", "shakes", "cheers", "cries",
        "thinks", "looks closely", "panics", "hugs", "is stuck", "pushes", "pulls", "locks the door", "knocks", "gives", "climbs", "laughs", "digs",
        "calls", "sits down", "dances with", "argues", "pulls away", "sneaks", "whispers", "waves"]
FEELINGS = ["happy", "scared", "angry", "sad", "surprised", "tired", "disgusted", "proud", "embarrassed", "calm"]
MOVES = ["sits", "falls", "flies in", "grows", "shrinks", "shakes", "spins", "floats away", "chases", "hits", "swallows", "melts", "hides", "multiplies",
         "explodes", "burns", "stinks", "splashes", "talks", "jumps", "runs", "breaks", "glows", "climbs on", "opens the door", "knocks at the door",
         "grabs", "hides behind", "follows", "sits in your chair", "waves"]
CAMERAS = ["push in", "zoom in", "zoom out", "shake", "close on face", "close on thing"]
SIZES = ["small", "big", "giant"]
COLORS = {"white": "#ffffff", "light grey": "#dfe6f2", "grey": "#aab4c8", "dark grey": "#7d8aa5", "black": "#2b2840", "red": "#e8432e", "dark red": "#b52a18",
          "orange": "#ff9d3c", "yellow": "#ffd83b", "cream": "#ffe0b8", "tan": "#d9a066", "brown": "#a8653a", "dark brown": "#7a4a34", "pink": "#ff9fc0",
          "hot pink": "#e8558a", "light purple": "#c9a8ee", "purple": "#9a6fd0", "dark purple": "#5b3b8c", "light blue": "#bfeaff", "blue": "#4aa3ff",
          "dark blue": "#2f5fb8", "teal": "#18b3a6", "light green": "#b4ec7a", "green": "#62c455", "dark green": "#2f8f4e"}
SURFACES = ["furry", "feathered", "scaly", "spotted", "striped", "wooden", "checked", "shiny"]
KINDS = ["oval", "box", "triangle", "dome", "bowl", "drop", "star", "heart"]
# Words in a line that say where it happens, or when. Without one the story stays where it is.
# No "train", "tower", "snow", "deck", "captain", "crew", "stall" or "tent" here: they mean too many other things. The far places come before the sea, the beach and the park, whose words are in them too.
HINTS = {"desert": "desert deserts dune dunes oasis", "swamp": "swamp swamps marsh bog", "campfire": "campfire campfires campsite camping bonfire", "harbor": "harbor harbour lighthouse pier docks quay",
         "attic": "attic loft", "cave": "cave cavern", "market": "market marketplace bazaar", "train": "railway locomotive", "snow": "igloo sled sledding skiing glacier",
         "bedroom": "bed blanket bedroom mattress", "kitchen": "kitchen fridge freezer stove oven cereal counter", "bathroom": "bathroom shower toilet bathtub tub",
         "laundry room": "washing washer dryer laundry", "living room": "sofa couch tv television carpet living", "car": "seatbelt dashboard steering wheel driver driver's backseat windshield drives driving", "street": "street outside road bus sidewalk traffic", "park": "park tree grass bench", "school": "school classroom teacher",
         "office": "office work desk meeting", "shop": "shop store supermarket mall", "space": "space moon rocket planet", "ship": "ship ships shipwreck sailors mast", "mountain": "mountain mountains summit cliff", "sea": "sea ocean beach boat island swim swims swimming underwater",
         "inside the body": "stomach belly brain lungs",
         "forest": "forest woods jungle", "beach": "beach sand sandcastle shore", "farm": "farm barn farmer tractor", "restaurant": "restaurant waiter cafe",
         "hospital": "hospital doctor nurse ambulance", "garden": "garden backyard yard flowerbed", "bus": "passenger passengers", "roof": "roof rooftop chimney",
         "hallway": "hallway doormat doorbell",
         "castle": "castle castles palace throne", "tower room": "turret", "old village": "village villages villagers blacksmith", "library": "library librarian bookshelf bookshelves"}
# What a thing can put on. From then on it wears it in every picture.
WEARS = {"mustache": r"mo?ustache", "hat": r"hat\b", "glasses": r"glasses", "crown": r"crown", "tie": r"\b(bow ?)?tie\b", "scarf": r"scarf"}
NIGHT, DAY = r"\b(night|midnight|dark|asleep|a\.?m\.?)\b|in the morning", r"\b(sunrise|daylight|noon|lunch|next (day|morning)|breakfast)\b"
# Who speaks how: a voice, and how much higher or lower than usual.
VOICES = {"you": ("puck", 1.0), "mom": ("bella", 1.0), "dad": ("michael", 1.0), "grandma": ("emma", 0.95), "kid": ("sarah", 1.22),
          "friend": ("eric", 1.0), "boss": ("onyx", 1.0), "thing": ("lily", 1.25)}
# What is heard when something happens.
SOUNDS = {"falls": "thud", "flies in": "whoosh", "grows": "pop", "shrinks": "stop", "shakes": "shake", "spins": "spin", "floats away": "swim",
          "chases": "whoosh", "hits": "thud", "melts": "stop", "hides": "pop", "multiplies": "pop", "explodes": "boom", "burns": "whoosh",
          "stinks": "creak", "splashes": "swim", "jumps": "pop", "runs": "whoosh", "breaks": "snap", "glows": "ding",
          "climbs on": "pop", "opens the door": "creak", "knocks at the door": "thud", "grabs": "snap", "hides behind": "pop", "follows": "shake",
          "sits in your chair": "creak", "waves": "ding"}
ACT_SOUNDS = {"falls": "thud", "runs": "whoosh", "jumps": "pop", "throws": "whoosh", "panics": "shake", "cheers": "ding", "hides": "creak",
              "pushes": "creak", "pulls": "creak", "locks the door": "snap", "knocks": "thud", "gives": "ding", "climbs": "creak", "digs": "shake",
              "sits down": "pop", "dances with": "ding", "pulls away": "creak", "waves": "ding"}

ROLE = "You make short funny cartoons that people watch to the end. You do each task by filling in a form."

STORY = """You write a short cartoon, one line at a time. A voice says the lines, and every line gets its own moving picture.
One thing makes trouble for "you", because it WANTS something. You try to stop it, and it gets around every try.
- Everything happens BECAUSE of the line before. No new creature, person or thing joins in without a reason.
- Every line is something that a camera can film: somebody does something, or something moves, breaks or grows.
- 4 to 12 short spoken words. Tell it to "you", as if it happens right now. Never explain a feeling.
- Cartoon things may do what people do: ring a doorbell, wear a hat, call your mom."""
# One worked example: the idea, the trouble, what it wants, line 1, and every other line with the reason why it follows.
TOLD = ("you forgot to feed the cat", "cat", "its dinner", "You forgot to feed the cat.", [
    ("It is hungry, so it wakes you up.", "It sits on your face. At three in the morning."),
    ("It sits on your face, so you cover your face.", "You hide under the blanket."),
    ("You are under the blanket, so it gets under there first.", "The cat is already in there."),
    ("The blanket did not help, so you put a door between you.", "So you lock it out of the bedroom."),
    ("It is outside now, so it uses the doorbell.", "It rings the doorbell. All night."),
    ("It wants its dinner and you forgot.", "You had one job."),
    ("It wants dinner, so you look for cat food.", "You run for the cat food. The bag is empty."),
    ("There is no food, so it waits at the table.", "So it sits down at the table. With a knife and a fork."),
    ("The only food left is yours.", "You give it your own dinner."),
    ("It has the dinner now, but cats are picky.", "It sniffs once. And it walks away."),
    ("It began with a hungry cat. Now you are the hungry one.", "Now you are hungry. And you sit on its face.")])
TRY = 'Begin with "You" or "So you".'
# What each line after the first is for. The third and fourth are left out of a short cartoon.
BEATS = ["The first thing the {trouble} does to get {wants}. You notice it.",
         f"You do something simple and sensible against that. {TRY}",
         "How the {trouble} gets around exactly what you just did. Use the same place or object again.",
         f"You try something bigger. {TRY}",
         "How the {trouble} gets around exactly that too. Sillier than before: it does what a person would do.",
         "What the {trouble} says to you now, out loud, in at most 8 words. It is about {wants}.",
         f"Your last, desperate try to get rid of it. The biggest one. You do not give in yet. {TRY}",
         "The craziest thing of all: what comes out of exactly that last try. It is far too big, too many or too much.",
         'You give the {trouble} what it wants: {wants}. Begin with "Fine." or "So you".',
         "The {trouble} has {wants} now. It behaves as if that was always so, and there is no room left for you.",
         'The very last line turns the beginning around. It began with: "{first}" Now the same thing happens to you. Begin with "Now you".']
SPEAKS = 5
# What a thing may want. Each is easy to understand, funny for a thing, and something that you can give it at the end.
WANTS = ["an apology", "a hug", "to sleep in your bed", "your dinner", "to go home", "to be your best friend", "a birthday party", "to wear your clothes",
         "to watch TV with you", "your job", "a holiday", "your phone", "to meet your mom", "a bath", "to drive your car", "to go to school"]
COMMON = set("""with from your you're into that this they them then there have has had over under back down what when will would could just like more very
you does doesn't don't didn't it's its the and but now out all off for are was were not one two gets get goes comes your you're""".split())

CAST = """These are the lines of a cartoon. Which things must be drawn for it? Things are objects, animals and monsters. People, body parts, \
rooms, furniture and weather are there already, so leave those out.
- "name": one or two plain words for one single thing, such as "cat" or "alarm clock". What it is, not how big or how angry it is.
- Whatever does something in a line has to be there: if the milk turns into a worm, there is a "milk carton" and a "worm".
- "alive": true if it acts like a character: it speaks, chases or looks at somebody. Then it gets a face.
- "looks": what it is made of, from the biggest part to the smallest, each with its color.
At most four, the most important first."""

DIRECT = """You are the director of a cartoon. For one line at a time you choose what is seen.
Everything in the film is drawn in one art style: people, things and places belong together. No photos.
- "a_picture": in one short sentence, what we see happen. Show the line itself, as big and silly as you can.
- "b_place": bedroom, kitchen, bathroom, living room, street, car (sitting in it), laundry room, park, school, office, shop, space, sea (under water), forest, beach, farm, restaurant, hospital, garden, bus (sitting in it), roof, hallway (at the front door), castle (its throne hall), tower room, cave, mountain, old village (of long ago), harbor (with a lighthouse), ship (on its deck), train (inside a carriage), attic, library, market, snow (a white winter land), desert, campfire (in the woods), swamp, inside the body or nowhere. Stay where the story is, until it goes somewhere else. "nowhere" is a bright background for a thought or a joke.
- "c_night": true if it is dark.
- "d_who": you, mom, dad, grandma, kid, friend, boss or nobody. "you" is the hero. "nobody" if only the thing matters.
- "e_does": what that person does: stands, walks, runs, jumps, falls, points, holds, eats, throws, hides (behind a box), sleeps, shakes, cheers, \
cries, thinks, looks closely, panics, pushes, pulls (with a rope), locks the door, knocks, gives, climbs (a ladder), laughs, digs, calls (on the phone), sits down, hugs, dances with (hand in hand), argues, pulls away (two people pull at the thing), sneaks (on tiptoe), whispers (into an ear), waves (hello or goodbye) or is stuck (in a basket). "holds", "eats", "throws" and "hugs" are done with the thing.
- "f_feels": their face: happy, scared, angry, sad, surprised, tired, disgusted, proud, embarrassed or calm.
- "g_thing": the thing in the picture, or "nothing".
- "h_thing_does": what the thing does: sits, falls (from above), flies in, grows, shrinks, shakes, spins, floats away, chases (the person), hits (the \
person), swallows (what lies there), melts, hides, multiplies, explodes, burns, stinks, splashes, talks, jumps, runs, breaks, glows, climbs on (your head, or another thing), opens the door, knocks at the door, grabs, hides behind (your back), follows, sits in your chair or waves. "sits" only if it really does nothing.
- "i_thing_feels": its face, if it is alive.
- "j_size": how big the thing is: small, big or giant. "giant" when it is scary or too much.
- "k_camera": "close on face" for a feeling, "close on thing" to look at it, "shake" for a shock, "zoom out" to show how many or how big, \
"zoom in" for a surprise, otherwise "push in".
- "l_word": the one word of the line at which it happens, copied from the line.
- "m_shout": a sound or a shout in big letters over the picture, such as "CRASH!" or "NO!", at most 8 letters. Usually empty.
Each picture must differ from the one before in what is done, and in the camera."""
# The same story as in STORY, directed.
SHOWN = [("You forgot to feed the cat.", "The cat stares at you, and you see the empty bowl.", "kitchen", False, "you", "stands", "surprised", "cat", "sits", "angry",
          "big", "zoom in", "cat", ""),
         ("Then it sits on your face. At three in the morning.", "The cat drops onto you from above in the dark.", "bedroom", True, "you", "sleeps",
          "tired", "cat", "falls", "calm", "giant", "shake", "face", "THUD"),
         ("It pushes your cup off the table. And it looks right at you.", "Close up, the cup breaks.", "kitchen", False, "nobody", "stands",
          "calm", "cup", "breaks", "calm", "big", "close on thing", "cup", "CRASH!"),
         ("And now there are nine cats. You only have one cat.", "Cats pop up all around you.", "kitchen", False, "you", "panics",
          "scared", "cat", "multiplies", "angry", "big", "zoom out", "nine", ""),
         ("You had one job.", "The giant cat speaks to you.", "kitchen", False, "you", "stands", "embarrassed", "cat", "talks", "angry", "giant",
          "push in", "job", "")]

DRAW = """You draw things for a cartoon by sticking simple shapes together, the way a child builds something. Each line is one part:
name: shape, color, size and form, surface, on OTHER PART at PLACE, behind, turn
- The first line is the biggest part, and it is not on anything. Every other part is stuck on a part that was named before.
- shape: oval, box, triangle (points up), dome (half a ball, flat below), bowl (half a ball, flat on top), drop, star, heart.
- color: white, light grey, grey, dark grey, black, red, dark red, orange, yellow, cream, tan, brown, dark brown, pink, hot pink, light purple, purple, \
dark purple, light blue, blue, dark blue, teal, light green, green, dark green. Parts that touch need different colors.
- size: tiny, small, medium, big, huge, or "same": as wide as the part it is stuck on.
- form: round, wide, tall, long (like a snake lying down), thin (like a stick standing up).
- surface, only if it is not plain: furry, feathered, scaly, spotted, striped, wooden, checked, shiny.
- place: middle, top, bottom, left, right, top left, top right, bottom left, bottom right. "both sides", "both top corners" and "both bottom corners" draw \
it twice, and what is stuck on such a pair is drawn twice too. "inside top", "inside bottom", "inside left", "inside right", "inside top left" and "inside \
top right" are for what lies on the part, such as a window or a spot.
- "behind" only if it is behind that part. The turn only if it is not straight: leans left, leans right, upside down.
How a good drawing is made:
1. What makes everybody see at once what it is? Ears and a tail for a cat, a handle for a cup, wheels for a car. Make that big.
2. Animals that walk, swim or crawl are drawn from the side, with the head on the left.
3. Flat things that are seen from the side, such as a propeller, a table top or the brim of a hat, are long.
4. 5 to 9 parts. If it is a living thing, call its head "head" and draw no eyes, nose or mouth: the face is added later."""
SIZES_OF = {"tiny": 36, "small": 75, "medium": 125, "big": 200, "huge": 290}
FORMS = {"round": (1, 1), "wide": (1, 0.62), "tall": (0.62, 1), "long": (1, 0.24), "thin": (0.2, 1)}
WHERE = {"middle": (0, 0), "top": (0, -1), "bottom": (0, 1), "left": (-1, 0), "right": (1, 0), "top left": (-1, -1), "top right": (1, -1),
         "bottom left": (-1, 1), "bottom right": (1, 1)}
INSIDE = {"inside top": (0, -1), "inside bottom": (0, 1), "inside left": (-1, 0), "inside right": (1, 0), "inside top left": (-1, -1), "inside top right": (1, -1)}
PAIRS = {"both sides": ("left", "right"), "both top corners": ("top left", "top right"), "both bottom corners": ("bottom left", "bottom right")}
TURNS = {"straight": 0, "leans left": -28, "leans right": 28, "upside down": 180}
# Things that are taken apart in this way, to show how it is done.
APART = {
    "cat": ["body: oval, orange, big tall", "belly: oval, cream, medium tall, on body at middle", "tail: oval, orange, big thin, on body at right, behind, leans right",
            "head: oval, orange, big wide, on body at top", "ears: triangle, dark brown, small tall, on head at both top corners, behind",
            "feet: oval, cream, small wide, on body at both bottom corners"],
    "coffee cup": ["cup: box, white, big tall", "coffee: oval, dark brown, same long, on cup at top", "handle: oval, light grey, medium round, on cup at right, behind",
                   "stripe: box, red, same long, on cup at middle"],
    "duck": ["body: oval, yellow, huge wide", "wing: oval, orange, medium wide, on body at middle", "tail: triangle, yellow, small round, on body at top right, behind, leans right",
             "head: oval, yellow, medium round, on body at top left", "beak: oval, orange, small wide, on head at left"],
    "car": ["car: box, red, huge wide", "window: dome, light blue, big wide, on car at top, behind", "wheels: oval, black, medium round, on car at both bottom corners",
            "lamp: oval, yellow, small tall, on car at left"]}

LOOK = """This is a simple cartoon drawing of one thing. What is it?
- "a_parts": the parts you see, in a few words.
- "b_name": what it is, in one or two words. Give your best guess."""


def form(**fields):
    """A form with these fields: str, bool, int or a list of what may be chosen."""
    kinds = {str: "string", bool: "boolean", int: "integer"}
    return {"type": "object", "required": sorted(fields), "properties": {
        name: {"type": "string", "enum": kind} if isinstance(kind, list) else kind if isinstance(kind, dict) else {"type": kinds[kind]}
        for name, kind in sorted(fields.items())}}


def rows(shape, least, most):
    return {"type": "array", "minItems": least, "maxItems": most, "items": shape}


def shot_form(things, done={}, people=PEOPLE, acts=ACTS, moves=MOVES, places=PLACES):
    """What can be chosen for one picture, without what is used up."""
    left = {k: [c for c in choices if c not in done.get(k, ())] for k, choices in (("e_does", acts), ("h_thing_does", moves), ("k_camera", CAMERAS))}
    return form(a_picture=str, b_place=places, c_night=bool, d_who=people, e_does=left["e_does"], f_feels=FEELINGS, g_thing=[*things, "nothing"],
                h_thing_does=left["h_thing_does"], i_thing_feels=FEELINGS, j_size=SIZES, k_camera=left["k_camera"], l_word=str, m_shout=str)


# Where the word for a place means something else. "They ship it" is on no ship, but "the ship that they love" is.
ELSE = {"cave": r"\b(?:you|i|we|they|to|will|would|could|can|might|may|must|should|do|not|never|finally|almost|always|and|then|just|[a-z]+['\u2019](?:t|ll|d)) cave in\b",
        "ship": r"\b(?:you|i|we|they|will|would|could|can|must|should|not|never|please|just|and|to|[a-z]+['\u2019](?:t|ll|d)) ship (?!and\b)\w|^\W*ship (?:it|them|this|that|him|her|me|us|your|my|the|a|out)\b|\bjump(?:s|ed|ing)? ship\b|\bship out\b",
        "ships": r"\b(?:he|she|it|who|that|shop|store|company|factory|everybody|nobody) ships (?:it|them|this|that|him|her|me|us|you|your|my|his|the|a|an|out|for)\b|\bfree\b.*\bships\b",
        "market": r"\b(?:stock|housing|job|labou?r|black|free|bull|bear|money|crypto|bond|dating|property|real estate|world|(?:on|off|corners?|cornered) the) market\b"
                  r"|\b(?:to|you|we|they|can|must) market (?:it|them|this|that|your|my|the|a)\b|\bmarket (?:shares?|value|price|research|crash\w*|crisis|analysts?|forces|leader)\b"}


def place_of(line, hints=HINTS):
    """The place that a line names, or ""."""
    said = set(shorts.bare(line).split())
    said -= {word for word, other in ELSE.items() if word in said and re.search(other, line, re.I)}
    if "space" in said and not re.search(r"\b(in|into|to|from|through|outer) space\b", line, re.I):
        said.discard("space")  # "It fills the space where you were" is not on the moon.
    return next((place for place, hints in hints.items() if said & set(hints.split())), "")


def one(word):
    """Without the s at the end: cats is cat, but glass stays glass."""
    return re.sub(r"(?<=[^s])s$", "", word)


def named(shot):
    """All words that a shot consists of, also inside of what it holds. The names of the things to draw are among them."""
    return {shot} if isinstance(shot, str) else {w for v in (shot.values() if isinstance(shot, dict) else shot) for w in named(v)} if isinstance(shot, (dict, list, tuple, set)) else set()


def worn_out(lines, allowed=""):
    """The words that two lines have used already. A small model that has said "glass" twice says it for ever."""
    allowed, count = {one(w) for w in shorts.bare(allowed).split()}, {}
    for line in lines:
        for word in {one(w) for w in shorts.bare(line).split() if len(w) > 2 and w not in COMMON}:
            count[word] = count.get(word, 0) + 1
    return sorted(word for word, times in count.items() if times > 1 and word not in allowed)


# When a line says how something moves, that is what must be seen.
MOVING = {"swallows": r"\b(swallow|gobble|devour|eat)s?\b|drinks", "grows": r"grow|swell|gets? (big|huge|giant)", "shrinks": r"shrink", "falls": r"\bfalls?\b|drops? ", "flies in": r"\bfl(y|ies)\b", "melts": r"melt",
          "explodes": r"explod|bursts?\b", "breaks": r"\bbreaks?\b|shatter|cracks?\b", "jumps": r"\b(jump|hop|leap|climb)s?\b", "chases": r"chas|follows?\b",
          "runs": r"\b(run|drive|roll|race)s?\b|escap", "spins": r"\b(spin|dance)", "shakes": r"shiver|trembl|shak", "hides": r"\bhid(es?|ing)\b|sneak",
          "knocks at the door": r"\b(knock|bang)s? (at|on) (the|your)\b|rings? (the|your) (door)?bell", "opens the door": r"\bopens? (the|your) (front )?door\b",
          "sits in your chair": r"\bsits?\b.*\b(chair|sofa|couch|seat|armchair)\b", "waves": r"\bwaves?\b", "talks": r"\b(sing|shout|scream|say|speak|talk|yell|whisper|hum|howl)s?\b",
          "grabs": r"\b(steal|snatch|grab|take|knock|pull)s?\b"}
CLOSE = ("close on face", "close on thing", "close on with")  # The last one only comes from screenplay.py: it needs somebody to talk to.


# The same for "you", when a line says what you do.
DOING = {"is stuck": r"^\W*now you\b.*\b(in|inside|into) (the|a|an|its|your|my)\b.*\b(basket|box|jar|bag|drawer|machine|carton|fridge|cage|bowl|closet|bin|can)\b",
         "hugs": r"\bhug (it|the|your|him|her)\b|(give|here is|gets?).{0,20}\bhug\b", "throws": r"^\W*\w* ?\w* ?(throw|toss)", "eats": r"\b(eat|drink|swallow)\b",
         "holds": r"\b(grab|hold|pick up|carry)\b", "runs": r"\brun\b", "hides": r"\bhide\b", "sleeps": r"\b(sleep|fall asleep)\b",
         "locks the door": r"\b(lock|bolt)\b|\b(shut|close|slam)\b.*\bdoor\b", "knocks": r"\bknock (at|on)\b", "calls": r"\b(call|phone|dial) (the|your|a|an|for|mom|dad|911)\b|\banswer the (phone|call)\b",
         "digs": r"\bdig\b", "climbs": r"\bclimb\b", "pushes": r"\b(push|shove|slap|hit|kick|swat|punch|smack)\b", "pulls": r"\b(pull|drag|tug|tie|yank)\b", "gives": r"\b(give|offer|feed)\b",
         "sits down": r"\bsit\b", "falls": r"\b(fall|trip|slip) ?(down|over|on|off|into)?\b", "jumps": r"\bjump\b", "cheers": r"\b(cheer|dance|clap)\b", "laughs": r"\blaugh\b", "cries": r"\bcry\b",
         "points": r"\b(turn|switch) (it |the \w+ )?(on|off|up|down)\b|\b(press|point)\b", "looks closely": r"\b(look|search|check|stare|watch|read|find)\b", "walks": r"\b(walk|go|leave|follow)\b"}
# These bring a bed, a door or a ladder along. A small model picks them at random, so the line has to say something of the kind.
NEEDS = {"sleeps": r"sle(e|p)|\bbeds?\b|\bnap|dream|snor|blanket|pillow|\bwakes?\b|tired|at night|in the morning", "is stuck": r"stuck|trap|\b(in|inside|into)\b", "locks the door": r"lock|door|shut|out of", "knocks": r"knock|door|bell",
         "calls": r"\bcall|phone|\brings?\b|dial|hello|\btell", "climbs": r"climb|ladder|roof|tree|\bup\b|\btop\b|high", "digs": r"\bdig|hole|bur(y|ied)|garden|sand|dirt|shovel", "gives": r"giv|offer|hand|here|feed|share|\bget",
         "eats": r"\beat|food|dinner|lunch|breakfast|bite|taste|drink|swallow|hungry|snack", "hides": r"hid|sneak|under|behind|duck",
         "knocks at the door": r"knock|door|bell|enter|come|arriv|visit|outside", "opens the door": r"door|enter|come|arriv|visit|outside|\bin(side)?\b", "sits in your chair": r"chair|sofa|couch|seat|\bsit|table"}
INSTEAD = {"scared": "panics", "surprised": "panics", "angry": "points", "happy": "cheers", "sad": "cries", "embarrassed": "shakes", "disgusted": "shakes"}
SINGS = r"\b(sing|hum)(s|ing)?\b|\bsong\b|\bopera\b"


def doing(line):
    """What "you" do, if the line says so."""
    about = re.match(r"(so|then|now|and|but|fine|okay)?\W*(you\b|here is)", line, re.I) and not re.search(r"\b(not|never|n't|no)\b", line, re.I)
    return next((act for act, look in DOING.items() if about and re.search(look, line, re.I)), "")


def moving(line, name):
    """How the thing moves, if the line is about the thing and says so."""
    about = re.match(rf"(the |your |then |now |and |so |suddenly,? )*({re.escape(name)}|it)\b(.*)", line, re.I) if name else None
    return next((move for move, look in MOVING.items() if about and move in MOVES and re.search(look, about[3], re.I)), "")


def put_on(line):
    """What the thing puts on in this line."""
    if not re.search(r"\b(wear|puts? on|dress|with an?|in an?)", line, re.I) or re.search(r"\byou (wear|put)", line, re.I):
        return []
    return [name for name, look in WEARS.items() if re.search(look, line, re.I)]


def used_up(choices, line):
    """What was just seen, except what the line itself says: "You run" needs somebody who runs, also twice in a row."""
    return {c for c in choices if not re.search(r"\b" + re.escape(re.sub(r"(es|s)$", "", c.split()[0])), line.lower())}


NICKNAME = r"\byou (little|big|silly|stupid|old|tiny|dirty|smelly)\b.*"


def meant(say, chosen, cast, last, trouble=""):
    """The thing that a line is about. A small model keeps showing the first one, also when the milk has become a puddle."""
    if not chosen:
        return chosen
    if trouble in cast and re.search(NICKNAME, say, re.I):
        return trouble  # "You little monster" is no monster, but the sock that is talked to.
    if re.match(r"((then|and|now|so|but|suddenly|at first),? )*it\b", say.lower()):  # "It chases you" is whatever was there just now.
        return trouble if trouble in cast else last if last in cast else chosen
    said = {word.rstrip("s") for word in shorts.bare(say).split()}
    heard = {name: sum(word.rstrip("s") in said for word in name.split()) for name in cast}
    if heard.get(trouble):
        return trouble  # "The milk pulls the seatbelt through the steering wheel" is about the milk.
    best = max(heard.values())
    return chosen if not best or heard[chosen] == best else next(name for name in cast if heard[name] == best)


def one_of(choices):
    return "(" + "|".join(sorted(choices, key=len, reverse=True)) + ")"


NAME = "([a-z][a-z ]{1,20})"
PART = (f"{NAME}: {one_of(KINDS)}, {one_of(COLORS)}, {one_of([*SIZES_OF, 'same'])} {one_of(FORMS)}(, {one_of(SURFACES)})?"
        f"(, on {NAME} at {one_of([*WHERE, *PAIRS, *INSIDE])}(, behind)?)?(, {one_of([t for t in TURNS if t != 'straight'])})?")
DETAIL = """Now give it more to look at, so that it seems real. Do not repeat the parts that are there.
- "a_part": the part whose surface matters most; and "a_surface": what a real {name} is covered with there. "plain" if it is smooth.
- "b_parts": 2 to 5 new small parts that a real {name} has, {ideas}. Stick each on the part where it belongs, and choose another color than that part has. \
Give each its own name."""
IDEAS = {True: "such as toes, inner ears, whiskers, a tail tip, horns, a collar or a spot", False: "such as a lamp, a handle, a button, a stripe, a label, a lid or a crack"}
DRAWING = form(parts=rows({"type": "string", "pattern": f"^{PART}$"}, 4, 10))


# ---- What the code can see is wrong. Each fault is told in words that help to do it better. ----

EMPTY = re.compile(r"\b(chaos|lesson|reminder|journey|adventure|nightmare|disaster|regrets?|moral|realize[sd]?|remember that|learn(ed|s)?|imagine|welcome|"
                   r"in this video|did you know|scene|let's|story|stress(ful)?|feels? like|important)\b", re.I)


def line_fault(say, first=False, others=()):
    """What is wrong with one line of a story, or ""."""
    count = len(say.split())
    if count > 15:
        return f"It has {count} words. Say it in at most 12."
    if count < 2 and first:
        return "It is too short to understand."
    if first and not re.search(r"\b(you|your|you're|you've)\b", say, re.I):
        return 'Line 1 has to happen to "you": begin with You or Your. Tell only the first thing that goes wrong, in at most 9 words.'
    if first and "?" in say:
        return "Line 1 is a question. Say what goes wrong instead."
    if found := EMPTY.search(say):
        return f'"{found[0]}" cannot be filmed. Say what happens instead: who does what, or what moves.'
    if any(shorts.bare(say) == shorts.bare(other) for other in others):
        return "Another line says this already. Let something new happen."
    return ""


def copied(say, others):
    """Whether a line, or a sentence in it, is mostly one of the others."""
    for part in [say, *re.split(r"[.!?]+", say)]:
        said = set(shorts.bare(part).split())
        if len(said) > 2 and any(len(said & set(shorts.bare(other).split())) >= 0.75 * len(said) for other in others):
            return True
    return False


def box_of(shape):
    return shape["x"] - shape["w"] / 2, shape["y"] - shape["h"] / 2, shape["x"] + shape["w"] / 2, shape["y"] + shape["h"] / 2


FACE = re.compile(r"\b(eyes?|eyelids?|pupils?|mouth|smile|nose|eyebrows?|shadow|background|ground)\b")


def told(parts):
    return json.dumps({"parts": parts})


def build(parts):
    """The shapes on the sheet for parts that are stuck to each other."""
    shapes = []
    for line in parts:
        if not (read := re.fullmatch(PART, " ".join(line.lower().split()).rstrip("."))):
            continue  # Only an old Ollama lets such a line through.
        name, kind, color, big, shaped, _, surface, _, onto, place, behind, _, turn = read.groups()
        if FACE.search(name):
            continue
        found = [s for s in shapes if s["part"] == onto] or shapes[:1]
        wide, high = FORMS[shaped]
        spots = [(on, spot) for on in found for spot in PAIRS.get(place, (place or "middle",))] if len(found) < 2 else \
            [(on, PAIRS.get(place, (place or "middle",))[0]) for on in found]
        for number, (on, spot) in enumerate(spots or [(None, "middle")]):
            size = SIZES_OF.get(big) or (on["w"] / wide if on else SIZES_OF["big"])
            w, h, x, y = size * wide, size * high, 200.0, 200.0
            to_x, to_y = {**WHERE, **INSIDE}[spot]
            if len(found) > 1 and on["x"] > found[0]["x"]:  # The right one of a pair mirrors the left one.
                to_x = -to_x
            if on:
                rounded = on["kind"] in ("oval", "drop", "dome", "heart")
                corner = 1 if not (to_x and to_y) else 0.72 if rounded else 0.68  # The edge of a round part is nearer at its corners.
                if spot in INSIDE:
                    x, y = on["x"] + to_x * on["w"] * 0.25 * corner, on["y"] + to_y * on["h"] * 0.27 * corner
                else:  # Its middle lies a little outside the edge, so that the two overlap and still can be told apart.
                    x = on["x"] + to_x * (on["w"] / 2 * corner + w * 0.22)
                    y = on["y"] + to_y * (on["h"] / 2 * corner + h * (0.22 if big != "same" else 0))
            leans = TURNS.get(turn, 0)
            shape = {"part": name, "kind": kind, "x": round(x), "y": round(y), "w": round(w), "h": round(h), "color": COLORS[color], "surface": surface or "",
                     "tilt": -leans if number == 0 and len(spots) == 2 else leans}
            if on and behind:
                shapes.insert(next(n for n, s in enumerate(shapes) if s is on), shape)
            else:
                shapes.append(shape)
    return shapes


def drawing_faults(shapes):
    """What is wrong with a drawing, as far as numbers can tell."""
    if len({s["part"] for s in shapes}) < 3:
        return ["It has too few parts. Add the parts that make it easy to recognize."]
    faults = []
    for number, shape in enumerate(shapes):
        a = box_of(shape)
        for cover in shapes[number + 1:]:
            b = box_of(cover)
            if b[0] <= a[0] and b[1] <= a[1] and b[2] >= a[2] and b[3] >= a[3] and cover["kind"] in ("box", "oval"):
                faults.append(f'"{shape["part"]}" cannot be seen: "{cover["part"]}" is bigger and covers it. Choose another place for it, or another size.')
                break
            if a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3] and shape["color"] == cover["color"]:
                faults.append(f'"{cover["part"]}" cannot be seen: it has the same color as "{shape["part"]}" behind it.')
                break
    return list(dict.fromkeys(faults))[:4]


def tinted(shapes, looks):
    """A drawing in the color this story gives it: a green puddle, although the one in the sketchbook is blue."""
    first = shorts.bare(looks.split(",")[0])
    color = next((c for c in sorted(COLORS, key=len, reverse=True) if re.search(rf"\b{c}\b", first)), None)
    if not color:
        return shapes
    most = max(shapes, key=lambda s: s["w"] * s["h"])["color"]
    new = [{**s, "color": COLORS[color]} if s["color"] == most else s for s in shapes]
    return new if drawing_faults(new) == drawing_faults(shapes) else shapes


class Sketchbook:
    """What can be drawn already: the teacher's drawings, and Spedicus's own that somebody recognized."""

    def __init__(self, home):
        self.file = Path(home) / "sketchbook.json"
        self.recipes = json.loads((Path(__file__).with_name("stage") / "sketchbook.json").read_text(encoding="utf-8"))
        # Some were drawn with exact numbers; most are lists of parts, which can be built on.
        self.given = {name: drawn if isinstance(drawn[0], dict) else build(drawn) for name, drawn in self.recipes.items()}
        try:
            made = json.loads(self.file.read_text(encoding="utf-8"))
            self.own = {name: build(drawn) for name, drawn in made.items()}
            self.recipes.update(made)
        except (OSError, ValueError, AttributeError, TypeError):
            self.own = {}
        self.recipes = {name: drawn for name, drawn in self.recipes.items() if isinstance(drawn[0], str)}

    def find(self, name):
        """The shapes of a thing by this name, or of the plain thing: a cat for "hungry cat"."""
        known, plain = {**self.given, **self.own}, " ".join(name.lower().split())
        for tried in (plain, plain.rstrip("s"), plain.split()[-1] if plain else "", plain.split()[-1].rstrip("s") if plain else ""):
            if tried in known:
                return known[tried]
        return next((drawn for full, drawn in known.items() if plain in full.split()), None)  # "milk" is the milk carton.

    def keep(self, name, parts):
        name = " ".join(name.lower().split())
        self.own[name], self.recipes[name] = build(parts), list(parts)
        draft = self.file.with_suffix(".tmp")
        draft.write_text(json.dumps({n: self.recipes[n] for n in self.own}, ensure_ascii=False), encoding="utf-8")
        draft.replace(self.file)


class Cartoon(shorts.Line):
    """Makes one cartoon. The voice, the music, the captions and the checks come from the assembly line."""

    book, drawn, ending, kept_wishes, trouble, wants = None, None, ENDING, "", "", ""
    fresh = 4  # So many things are painted from scratch for one film. A graphics card needs a while for each.
    crew_too = {}  # People that come with this kind of film.
    can_paint, folk = None, None  # Not known yet; and who can be in it, see folk.py.
    players = ()  # Who of the story is a person and no thing: a pirate, a chef.
    style = None  # An art style from styles.py. None is the usual look.
    overall = None  # An art style from styles.py that is painted over the drawn stage, for the whole film; see stage/brush.js.
    kept = {}  # {id: style} of the ones he invented himself that single lines are in.
    sets = {}  # The places that were designed for this film, see places.py.
    toon = False  # People are painted, see puppets.py. With this they are the drawn ones, "human (super toon)".
    sounds = SOUNDS
    tale = None  # Who acts in a story without words; see silent.py.
    reel = voices = None  # The film as it is shown while it is made, and the lines that are recorded meanwhile; see live.py.
    voicing, directed = {}, ()  # {name: (voice, pitch)} if this film gives everybody a voice of their own, see voices.py; and all its shots once they are chosen.
    undrawn, packed = (), None  # Things that are drawn once a scene needs them, and the painted people that were packed for the stage.

    # 1. The story

    # What explain.py does differently. Its stage is solid, and shows two words of the text at a time.
    role, rules, shown, people, acts, moves, places, solid, together = ROLE, DIRECT, SHOWN, PEOPLE, ACTS, MOVES, PLACES, False, 3

    def story(self, idea, seconds):
        """Line by line: the one thing that makes trouble, what it wants, and what follows from what."""
        self.box.tell("1. Making up the story.")
        old, trouble, wants, first, rest = TOLD
        shown = "\n".join(f"{n}. (because: {why}) {say}" for n, (why, say) in enumerate(rest, 2))
        # What stays the same goes into the role, so that the model has to read it only once.
        role = (f"{ROLE}\n\n{STORY}{self.kept_wishes}\n\nAn example. Idea: {old}\nThe trouble: {trouble}. It wants: {wants}.\n1. {first}\n{shown}\n\n"
                "That example is used up: never take its lines or its jokes. Now a new cartoon.")
        used = [first, *(say for _, say in rest)]
        plan, fault = {}, ""
        offered = random.Random(idea).sample(WANTS, 6)  # Another idea gets other wishes to choose from, so that the films differ.
        for go in range(TRIES):
            self._go_on()
            plan = self.ask(role, f"Idea: {idea}\nFill in:\n- \"a_first\": line 1, the idea itself happening to \"you\". Begin with You or Your, at most 9 words.\n"
                                  "- \"b_trouble\": the one thing that makes the trouble. One or two plain words from the idea.\n- \"c_wants\": what it wants from you. Choose "
                                  f"the funniest that fits: {'; '.join(offered)}.{fault}", form(a_first=str, b_trouble=str, c_wants=offered), steady=False)
            known = {one(w) for w in shorts.bare(f"{idea} {plan['a_first']}").split()}
            if fault := line_fault(plan["a_first"], True):
                fault = f"\nYour last line 1 was \"{plan['a_first']}\". {fault}"
            elif not known & {one(w) for w in shorts.bare(plan["b_trouble"]).split() if w not in COMMON}:
                fault = f"\nThere is no {plan['b_trouble']} in the idea. The trouble is a thing that the idea names, even if it is not alive: it comes to life."
            else:
                break
        trouble, wants = re.sub(r"^(the|a|an|your|my) ", "", plan["b_trouble"].strip(" .").lower()) or "it", plan["c_wants"].strip(" .")
        self.trouble, self.wants = trouble, wants
        lines = [{"say": " ".join(plan["a_first"].split()).strip('"'), "who": "narrator"}]
        beats = [(n, beat) for n, beat in enumerate(BEATS) if seconds >= 30 or n not in (3, 4)]
        for number, beat in beats:
            self.box.tell(f"1. Writing line {len(lines) + 1} of {len(beats) + 1}.")
            say, why = self.next_line(role, idea, trouble, wants, [l["say"] for l in lines], beat, used, number == SPEAKS)
            if say:
                lines.append({"say": say, "who": trouble if number == SPEAKS else "narrator", "why": why})
        if len(lines) < 6:
            raise shorts.ShortError("The story did not work out. Try again, or describe the idea in more words.")
        return self.proofread(lines)

    def proofread(self, lines):
        """Slips of grammar are heard at once when a voice reads them. Only small corrections count, so that the story stays the same."""
        told = "\n".join(f"{n}. {line['say']}" for n, line in enumerate(lines, 1))
        made = self.ask("You correct the grammar and spelling of short lines. You change as few words as you can, and you copy a line that is correct already.",
                        f"{told}\n\nFill in every line, corrected, without its number. \"line_01\" is line 1, and so on.",
                        form(**{f"line_{n:02}": str for n in range(1, len(lines) + 1)}))
        corrected = []
        for n, line in enumerate(lines, 1):
            say = re.sub(r"^\d+\. *", "", " ".join(made[f"line_{n:02}"].split()).strip('"'))
            near = difflib.SequenceMatcher(None, shorts.bare(line["say"]).split(), shorts.bare(say).split()).ratio()
            corrected.append({**line, "say": say} if near >= 0.7 and not line_fault(say, n == 1) else line)
        return corrected

    def next_line(self, role, idea, trouble, wants, before, beat, used, speaks=False):
        """The next line, with the reason for it first: a small model that has to say why does not jump to something else."""
        told, fault, best = "\n".join(f"{n}. {say}" for n, say in enumerate(before, 1)), "", ""
        task, worn = beat.format(trouble=trouble, wants=wants, first=before[0]), worn_out(before, f"{trouble} {wants}")
        if worn:
            task += f" Worn out, so do not use these words again: {', '.join(worn)}."
        for go in range(TRIES):
            self._go_on()
            made = self.ask(role, f"Idea: {idea}\nThe trouble: {trouble}. It wants: {wants}.\n{told}\n\nNow line {len(before) + 1}. {task}\n- \"a_because\": in at most 12 "
                                  f"words, why this comes from line {len(before)}: \"{before[-1]}\"\n- \"b_say\": the line itself.{fault}",
                            form(a_because=str, b_say=str), steady=False)
            say = re.sub(r"^[\w ]{2,20}:\s+", "", " ".join(made["b_say"].split())).strip('"')
            wrong = (line_fault(say, False, before) or (copied(say, used) and "That is taken from the example. Make up your own.")
                     or (not speaks and re.search(r"\b(I|I'm|I'll|my|me)\b", say) and f'This line is told to "you". Call the {trouble} "it", not "I".')
                     or (len(again := [w for w in worn if re.search(rf"\b{re.escape(w)}s?\b", say, re.I)]) > 0 and f"Do not use {', '.join(again)} again. Let something else happen.")
                     or (copied(say, before) and "That is almost the same as a line before. Something new has to happen."))
            if not wrong:
                return say, made["a_because"]
            best = best or (say if re.search(r"\w", say) and len(say.split()) <= 15 and not copied(say, [*used, *before]) else "")
            fault = f"\nYour last try was \"{say}\". {wrong}"
        return best, ""

    # 2. What has to be drawn

    def cast(self, lines):
        self.box.tell("2. Choosing what has to be drawn.")
        said = "\n".join(f"{l['who']}: {l['say']}" for l in lines)
        main = f"\nThe {self.trouble} makes the trouble and is in the whole story, so it comes first. It keeps one name and one look." if self.trouble else ""
        found = self.ask(ROLE, f"{CAST}{main}\n\n{said}", form(things=rows(form(alive=bool, looks=str, name=str), 1, 4)))["things"]
        cast = {}
        if self.trouble:  # Whoever makes the trouble is in every scene, so it is one thing that looks the same all the time.
            same = [t for t in found if set(shorts.bare(t["name"]).split()) & set(shorts.bare(self.trouble).split())]
            cast[self.trouble] = {"alive": True, "looks": same[0]["looks"] if same else self.trouble}
            found = [t for t in found if t not in same]
        for thing in found:
            name = " ".join(re.findall(r"[a-z'-]+", thing["name"].lower())[:3])
            if name and name not in cast and name not in (*PEOPLE, *PLACES, *SIZES):
                cast[name] = {"alive": thing["alive"], "looks": thing["looks"]}
        heard = f" {shorts.bare(' '.join(l['say'] for l in lines))} "
        for name in (*self.book.given, *self.book.own):  # What can be drawn already costs nothing.
            if re.search(rf"\b{re.escape(name)}s?\b", heard) and name not in cast and len(cast) < 6 and not any(name in n for n in cast):
                cast[name] = {"alive": False, "looks": ""}
        for line in lines:  # So does what there is a picture of. Small models forget half of what the lines name.
            for name in realistic.heard(line["say"], self.box.home):
                shown = {w for n in cast for w in (n, one(n), *n.split())} | {one(w) for w in " ".join(HINTS.values()).split()} | set(WEARS)
                if len(cast) < 8 and not {name, one(name), name.split()[-1]} & shown and name not in (*self.people, *PLACES):
                    cast[one(name)] = {"alive": False, "looks": name}
        last = None
        for line in lines:  # Whoever speaks and is no person is a thing with a face.
            who = line["who"]
            if who not in PEOPLE and who != "narrator":
                near = next((n for n in cast if n in who or who in n), last)  # "The giant" is the worm that was there just now.
                line["who"] = near or "narrator"
                if near:
                    cast[near]["alive"] = True
            last = next((n for n in cast if n in line["say"].lower()), last)
        return cast

    # 3. Drawing, and looking at it without knowing what it should be

    def draw_thing(self, name, looks, alive):
        """The shapes of a thing, and whether they were recognized."""
        if real := self.real_thing(name, looks, alive):
            return real
        looks = ", ".join(look.strip() for look in looks.split(",") if not FACE.search(look.lower())) or name  # The stage adds the face.
        if known := self.book.find(name):
            parts = self.book.recipes.get(name, [])
            if name in self.book.own and len(parts) < MOST_PARTS:  # Its own drawings get better every time they are used.
                self.book.keep(name, self.detail(name, looks, parts, name, alive))
                known = self.book.find(name)
            return known if name in self.book.own else tinted(known, looks), True
        examples = "\n\n".join(f"Example, {n}:\n{told(parts)}" for n, parts in APART.items())
        wish, best, seen = f"\n\nNow draw: {name}\nIt looks like this: {looks}" + ("\nIt is alive, so it needs a head or one big part for its face." if alive else ""), None, ""
        like = self.ask(ROLE, f"You are going to draw: {name}\nIt looks like this: {looks}\n\nThese are things you can draw already: {', '.join(self.book.recipes)}.\n\nFill in: \"a_like\", the one "
                              f"of them that is the same kind of thing and has the same shape as a {name}; \"b_change\", in a few words, which parts must be different so that everybody sees that it is a "
                              f"{name}.", form(a_like=list(self.book.recipes), b_change=str))
        wish += (f"\n\nA {name} is a bit like the {like['a_like']}, which you draw like this:\n{told(self.book.recipes[like['a_like']])}\n"
                 f"Start from that, and change this: {like['b_change']}")
        advice = ""
        for number in range(1, TRIES + 1):
            self._go_on()
            self.box.tell(f"3. Drawing: {name}" + (f", try {number}" if number > 1 else "") + ".")
            parts = self.ask(ROLE, f"{DRAW}\n\n{examples}{wish}{advice}", DRAWING, steady=number == 1)["parts"]
            shapes = build(parts)
            if faults := drawing_faults(shapes):
                best = best or shapes
                if len(faced := [n for line in parts if FACE.search(n := line.split(":")[0].lower())]) > 1:
                    faults = [f"Leave out {', '.join(dict.fromkeys(faced))}: the face is added by itself later. Draw what else a {name} has."] + \
                        [f for f in faults if "too few" not in f]
                advice = f"\n\nThis was a try: {told(parts)}\nWhat is wrong with it:\n" + "\n".join(f"- {f}" for f in faults) + "\nDraw it again, better."
                continue
            picture = self.draw_sheets([shapes])[0]
            seen = self.name_it(picture)
            if not seen:  # A model without eyes.
                return shapes, False
            if self.same(seen, name) or self.pick_it(picture, name, seen):
                parts = self.detail(name, looks, parts, seen, alive)
                self.book.keep(name, parts)
                return build(parts), True
            best = shapes
            advice = (f"\n\nThis was a try: {told(parts)}\nSomebody looked at it and thought it was: {seen}. "
                      f"Which parts make everybody see that it is a {name}? Draw those bigger and in the right place.")
        return best, False

    def real_thing(self, name, looks, alive):
        """A picture as from an animated film instead of a drawing: one painted from scratch for this film if this computer can, or a ready one. None if there is neither."""
        home, art = self.box.home, lambda file: realistic.art(realistic.coat(file, f"{name}, {looks}"), self.toon)  # Beside people with thick lines, things have thick lines.
        if file := self.fresh_thing(name, looks, alive) or realistic.find(name, home, loose=False):
            return art(file), True
        near = None if name in self.book.own else realistic.find(name, home)  # What he drew himself fits better than something similar.
        if not self.paints():
            return (art(near), True) if near else None
        file = self.paint_thing(name, realistic.noted(name, home) or realistic.says(name, looks, alive))
        if file and file.parent != self.temp:
            return art(file), True
        return (art(near), True) if near else (art(file), False) if file else None

    def paints(self):
        if self.can_paint is None:
            self.can_paint = realistic.can_paint(self.box)
        return self.can_paint

    def fresh_thing(self, name, looks, alive=False):
        """The same ready bread in every film gets boring. So the first things of a film, which matter most, are painted from scratch the way this story
        describes them, for this film only. None if that is not possible or did not work out; then there is still the ready one."""
        if wished := realistic.chosen(name, self.box.home):
            return wished
        if self.fresh < 1 or not realistic.find(name, loose=False) or not self.paints():
            return None
        self.fresh -= 1
        told = {w for w in realistic.plain(looks).split()} - {w for w in realistic.plain(name).split()}
        file = self.paint_thing(name, realistic.says(name, looks, alive) if told else realistic.noted(name, self.box.home), once=True)
        return file if file and file.parent != self.temp else None  # In the temporary folder itself is what nobody could name.

    def paint_thing(self, name, says, sure=False, once=False):
        """Paint it until somebody can name it, and learn from every try. Returns the picture, in the temporary folder if nobody could name it, or None.
        With sure, the user asked for exactly this, so it counts even if it is not recognized. With once, it is for this film only."""
        best, look = None, self.temp / "look.jpg"
        for number in range(1, TRIES + 1):
            self._go_on()
            draft = self.temp / f"painted-{abs(hash(name))}-{number}.webp"
            self.box.tell(f"3. Painting: {name}" + (f", try {number}" if number > 1 else "") + ".")
            try:
                fine = realistic.make(self.box, name, says, draft, look=look)
            except (addons.AddonError, paint.PaintError, OSError, ValueError, LookupError):
                self._go_on()  # Stopped by the user is not the same as broken.
                break
            best = draft if fine else best
            seen = self.name_it(look.read_bytes()) if fine else "a thing that runs into its background"
            if fine and (sure or not seen or self.same(seen, name)):
                try:
                    return realistic.keep(name, self.temp if self.box.private or once else self.box.home, draft, says, sure)
                except OSError:
                    if sure:
                        raise
                    break
            if number < TRIES:
                better = self.ask("You describe things so that a painter can paint them without having seen them.", f"The painter was told: {says}\nIt was meant to be: {name}\nSomebody who looked at "
                                  f"the picture took it for: {seen}\n\nDescribe the {name} again in at most 35 words: its whole shape, its parts, its colors, and what makes everybody see that it is a {name} "
                                  f"and not {seen}. Only the thing itself, no background.", form(a_says={"type": "string", "maxLength": 300}))["a_says"]
                says = " ".join(better.split()).strip(' ."') or says
        return best

    def change_look(self, name, wish, picture=None):
        """The user wants something or somebody to look different from now on. Returns (what was done, a picture of it)."""
        from . import folk
        self.folk, name = folk.Folk(self.box.home), re.sub(r"^(the|a|an|your|my) ", "", realistic.plain(name))
        if not re.search("[a-z0-9]", name):
            raise shorts.ShortError("Say in one or two plain English words what should look different.")
        if picture and not folk.plain(name):
            raise shorts.ShortError("Give the person a name of one or two words.")
        if who := folk.plain(name) if picture else next((n for n in (folk.plain(name),) if n in (*self.folk.ready, *self.folk.own)), None):
            from . import puppets
            there, was = None if picture else puppets.before(who, self.box.home), self.folk.own.get(who)
            parts = folk.portray(self, who, picture, wish) if picture else folk.change(self, who, wish)
            if there and realistic.can_paint(self.box):  # Only what the wish is about is painted again, so it is still the same person.
                if not self.puppet(who, again=True, change=(there, parts, wish)):
                    self.folk.keep(who, was) if was else self.folk.drop(who)
                    raise shorts.ShortError(f"The new look of the {who} did not work out, so the old one stays. Try again with other words.")
                return self.introduce(who)
            old = self.box.home / "folk" / who.replace(" ", "_")  # The painting of the old look goes, and self.puppets paints the new one.
            (old / "puppet.json").unlink(missing_ok=True)
            shutil.rmtree(old, ignore_errors=True)
            return self.introduce(who)
        if self.ask(ROLE, f"Somebody wants this in a cartoon: {name}\nIs that a human being, such as a dentist or a witch, and not an animal, a monster or a thing?", form(yes=bool))["yes"] and (who := folk.plain(name)):
            folk.change(self, who, wish)  # Somebody new.
            return self.introduce(who)
        if not realistic.can_paint(self.box):
            raise shorts.ShortError("Things are painted with the picture model, which is not installed or has no graphics card to work with. Make any picture first: that installs it.")
        if ready := realistic.find(name, loose=False):
            name = ready.stem.replace("_", " ")  # A phone is the mobile phone.
        old = realistic.noted(name, self.box.home) or name
        made = self.ask("You describe things so that a painter can paint them without having seen them.", f"The painter was told: {old}\nThe user wants this changed: {wish}\n\nDescribe the whole {name} "
                        "again in at most 35 words, with that change clearly in it. Only the thing itself, no background.", form(a_says={"type": "string", "maxLength": 300}))["a_says"]
        if not self.paint_thing(name, " ".join(made.split()).strip(' ."') or f"{old}, {wish}", sure=True):
            raise shorts.ShortError("The picture did not work out. Try again with other words.")
        return f"The {name} looks like this in all cartoons from now on.", self.temp / "look.jpg"

    def introduce(self, who):
        """Paint somebody whose look is new. Returns (what was done, a picture of it)."""
        shot = {**self.goodbye(""), "who": who, "does": "stands", "camera": "still", "speaker": "narrator", "end": ""}
        people = self.puppets([shot])
        self.stage({"book": {}, "shots": [shot], "timeline": [{"start": 0, "end": 2, "words": []}], "rate": shorts.RATE, "stills": [30], "people": self.folk.own, "puppets": people}, self.temp)
        painted = "" if people else " This one is drawn, because this computer could not paint a new picture."
        return f"The {who} looks like this in all cartoons from now on.{painted}", self.temp / "still-30.jpg"

    def detail(self, name, looks, parts, seen, alive=False):
        """A drawing with more to look at, if it can still be recognized as well as the plain one."""
        self._go_on()
        self.box.tell(f"3. Adding details to the {name}.")
        more = self.ask(ROLE, f"{DRAW}\n\nThis is your drawing of a {name} ({looks}). Everybody recognizes it:\n{told(parts)}\n\n"
                              + DETAIL.format(name=name, ideas=IDEAS[alive]),
                        form(a_part=list(dict.fromkeys(line.split(":")[0] for line in parts)), a_surface=[*SURFACES, "plain"],
                             b_parts=rows({"type": "string", "pattern": f"^{PART}$"}, 2, 5)), steady=True)
        # The plain drawing stays as it is. It only gets surfaces and more parts.
        made = {line.split(":")[0]: words for line in parts for words in [more["a_surface"]] if line.split(":")[0] == more["a_part"] and words != "plain"}
        better = [re.sub(r"^([^,]+, [^,]+, [a-z]+ [a-z]+)(?!, (?:" + "|".join(SURFACES) + r"))", rf"\1, {made[n]}", line) if (n := line.split(":")[0]) in made else line
                  for line in parts]
        known = {line.split(":")[0] for line in parts}
        plain = drawing_faults(build(parts))
        for line in more["b_parts"]:  # Only what adds something: not twice the same, and nothing that hides or cannot be seen.
            if line.split(":")[0] not in known and ", on " in line and drawing_faults(build([*better, line])) == plain:
                better.append(line)
        if better == list(parts):
            return parts
        shapes = build(better)
        picture = self.draw_sheets([shapes])[0]
        now = self.name_it(picture)
        return better if now and (now == seen or self.same(now, name) or self.pick_it(picture, name, now)) else parts

    def name_it(self, picture):
        """What somebody sees in the picture who was not told what it should be."""
        return self.judge(picture, LOOK, form(a_parts={"type": "string", "maxLength": 120}, b_name={"type": "string", "pattern": "^[A-Za-z]+( [A-Za-z]+){0,2}$"})).get("b_name", "").strip().lower()

    def pick_it(self, picture, name, seen):
        """Whether it is the first choice among a few things, one of which is what it was taken for."""
        others = [n for n in self.book.recipes if not {*n.split()} & {*name.split()}]
        step = len(others) // 4
        names = sorted({name, seen, *others[len(name) % step::step][:4]}, key=lambda n: n[::-1])
        question = f"This is a simple cartoon drawing of one of these: {', '.join(names)}. Which one fits best?"
        return self.judge(picture, question, form(b_choice=[*names, "none of them"])).get("b_choice") == name

    def same(self, seen, name):
        if {shorts.stem(w) for w in words(seen)} & {shorts.stem(w) for w in words(name)}:
            return True
        return self.ask(ROLE, f"Somebody guessed what a drawing shows, and said: {seen}\nIt was meant to be: {name}\nIs that the same kind of thing, "
                              "or another word for it?", form(yes=bool))["yes"]

    # 4. Directing

    def puppet(self, name, again=False, change=None):
        """The folder of the painted person, who is painted now if there is none yet. None if only the drawn one can be shown."""
        from . import folk, puppets
        own = self.box.home / "folk" / name.replace(" ", "_")
        if not again and (there := own if name in self.folk.own and (own / "puppet.json").is_file() else None if name in self.folk.own else puppets.find(name, self.box.home)):
            return there
        look = self.folk.own.get(name)
        if not look or not realistic.can_paint(self.box):
            return None
        self.box.tell(f"Changing the {name}." if change else f"Painting a new person: the {name}.")
        fresh = self.temp / f"folk-{name.replace(' ', '_')}"
        try:
            if not puppets.make(self.box, name, look, fresh, self.box.tell, critic=folk.critic(self, name), **({"change": change} if change else {})):
                return None
        except (addons.AddonError, paint.PaintError, OSError, ValueError, LookupError, StopIteration):
            self._go_on()  # Stopped by the user is not the same as broken.
            return None
        if self.box.private:
            return fresh
        try:
            (own / "puppet.json").unlink(missing_ok=True)
            shutil.rmtree(own, ignore_errors=True)
            if own.exists():  # Something still holds on to it. Moving would put the new folder inside the old one.
                return fresh
            own.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(fresh), own)
        except OSError:
            return fresh if (fresh / "puppet.json").is_file() else None
        return own

    def puppets(self, shots):
        """The painted people of these shots, for the stage."""
        if self.toon or self.solid or not self.folk:
            return {}
        from . import puppets
        self.packed = {} if self.packed is None else self.packed
        names = dict.fromkeys(n for shot in shots for n in (shot.get("who"), shot.get("with"), *(shot.get("crowd") or {}).get("who", ())) if n and n != "nobody")
        for name in names:  # Each scene that is shown while the film is made asks for its people, and at the end the film asks for all of them.
            if name not in self.packed:
                self.packed[name] = puppets.pack(folder) if (folder := self.puppet(name)) else None  # Painting somebody is tried once for each film.
        return {name: self.packed[name] for name in names if self.packed[name]}

    def crew(self):
        """Everybody who can play along."""
        from . import folk  # It takes its lists from here.
        self.folk = self.folk or folk.Folk(self.box.home)
        if self.box.private:
            self.folk.file = self.temp / "people.json"
        return self.folk

    def actors(self, cast):
        """Takes those out of the things that are people. Otherwise a pirate would be there twice, as an actor and as a picture."""
        there = {name: who for name in cast if (who := self.crew().find(name)) and not realistic.find(name, loose=False)}
        for name in there:
            cast.pop(name)
        self.players = tuple(dict.fromkeys(there.values()))
        return there

    def gather(self, lines):
        """The people of this story, also new ones."""
        from . import folk
        self.crew()
        try:
            more = folk.cast(self, lines, self.people)
        except (RuntimeError, LookupError, TypeError, AttributeError, OSError):
            self._go_on()
            more = []  # The film works without them.
        more = [*more, *(name for name in self.players if name not in (*self.people, *more))]
        self.people = [*self.people[:-1], *more, "nobody"]

    def draw_for(self, names, cast):
        """Draw those of these things that are not drawn yet. Returns whether one of them is left out of the film."""
        out = False
        for name in [n for n in self.undrawn if n in names]:
            self.undrawn.remove(name)
            self.box.tell(f"3. Drawing {self.many - len(self.undrawn)} of {self.many}: the {name}.")
            shapes, known = self.draw_thing(name, cast[name]["looks"], cast[name]["alive"])
            if shapes and (known or name == self.trouble or cast[name]["alive"]):
                self.drawn[name] = shapes
            else:  # A drawing that nobody can name only confuses. The one who makes the trouble is shown instead.
                cast.pop(name)
                out = True
            if shapes and not known and name in cast:
                self.notes.append(f"I am not sure that my drawing of the {name} can be recognized.")
        return out

    @property
    def along(self):
        """Whether the director of this kind of film shows every scene as soon as it is chosen; see below. One that was written without knowing of it does not."""
        return getattr(type(self).direct, "along", False)

    def own_styles(self, shots):
        """{id: design} of the styles in this film that he invented himself: the stage only knows those that came with it."""
        there = {**self.kept, **{s["id"]: s for s in (self.style, self.overall) if s}}
        used = {*(shot.get("look") for shot in shots), *(s["id"] for s in (self.style, self.overall) if s)}
        return {i: s["design"] for i, s in there.items() if i in used and s.get("own")}

    def publish(self, lines, shots):
        """Let whoever has the page open see the scenes so far. A director that comes along calls it after every line, with all shots until then."""
        for line, shot in zip(lines, shots):
            if look := self.overall["id"] if self.overall else line.get("look"):
                shot["look"] = look
        if self.reel:
            self.voices.give(self.voice_job(lines[:len(shots)], self.voice, shots))
            self.reel.direct(lines, shots, self.puppets(shots))

    def direct(self, lines, cast):
        """What is seen during each line."""
        ways = {"people": self.people, "acts": self.acts, "moves": self.moves, "places": self.places}
        shape, shots, wearing = shot_form(cast, **ways), [], []
        examples = "\n\n".join(f"Line: {row[0]}\n" + json.dumps(dict(zip(shape["required"], row[1:]))) for row in self.shown)
        story = "\n".join(f"{n}. {l['who']}: {l['say']}" for n, l in enumerate(lines, 1))
        things = "\n".join(f"- {name}" + (" (alive)" if thing["alive"] else "") for name, thing in cast.items())
        role = f"{self.role}\n\n{self.rules}\n\nExamples from another film:\n\n{examples}\n\nNow this one. All its lines:\n{story}\n\nThings that can be seen:\n{things}"
        for number, line in enumerate(lines, 1):
            self._go_on()
            self.box.tell(f"4. Directing line {number} of {len(lines)}.")
            before, done = "\nIt is the first picture, so it must be a shock.", {}
            if shots:  # A small model likes to repeat itself, so what was just seen is not on its lists this time.
                last = [made for _, made in shots[-2:]]
                done = {"e_does": {m["e_does"] for m in last if m["d_who"] != "nobody"}, "h_thing_does": {m["h_thing_does"] for m in last if m["g_thing"] != "nothing"},
                        "k_camera": {last[-1]["k_camera"]}}
                done = {k: used_up(used, line["say"]) for k, used in done.items()}
                before = (f"\nThe picture just before: {last[-1]['a_picture']} It was in the {last[-1]['b_place']}{', in the dark' if last[-1]['c_night'] else ''}.\n"
                          f"Now something else happens. Used up for now: {', '.join(sorted(set().union(*done.values()))) or 'nothing'}.")
            speaks = f"\n{line['who']} says this line." if line["who"] != "narrator" else ""
            speaks += f"\nWhy it happens: {line['why']}" if line.get("why") else ""
            made = self.ask(role, f"{before.strip()}\n\nLine {number}: {line['say']}{speaks}", shot_form(cast, done, **ways))
            seen = shots[-1][0] if shots else None
            if seen and re.search(r"\bleft\b.*\ball night", lines[number - 2]["say"], re.I):
                seen = {**seen, "night": False}  # What was out all night is found in the morning.
            shot = self.shot(made, line, cast, seen)
            while self.undrawn and self.draw_for(named(shot), cast):  # Something in it could not be drawn, so something else is shown.
                shot = self.shot(made, line, cast, seen)
            wearing = list(dict.fromkeys([*wearing, *put_on(line["say"])]))
            if set(shot["also"].split()) & set(wearing):  # It is on its head already.
                shot["also"] = ""
            shots.append(({**shot, "wears": wearing if shot["thing"] == self.trouble else []}, made))
            if self.along:
                self.publish(lines, [shot for shot, _ in shots])
        return [shot for shot, _ in shots]

    direct.along = True  # It publishes every scene as soon as it is chosen. Without this mark, all scenes are shown together at the end.
    ahead = False  # Whether everything has to be drawn before the first scene, because the director must know what there is. Otherwise each thing is drawn for the first scene that needs it.

    def shot(self, made, line, cast, before):
        """A choice that was made, put right where it cannot be drawn or where it repeats the last one."""
        thing = meant(line["say"], made["g_thing"] if made["g_thing"] in cast else "", cast, before["thing"] if before and before["thing"] in cast else "", self.trouble if self.trouble in cast else "")
        thing = thing if thing in cast else ""
        spoken = shorts.bare(line["say"]).split()
        when = next((w for w in shorts.bare(made["l_word"]).split() if w in spoken), "")
        shout = re.sub(r"[^\w !?']", "", made["m_shout"]).strip().upper()
        shot = {"place": made["b_place"], "night": made["c_night"], "who": made["d_who"], "does": made["e_does"], "feels": made["f_feels"], "thing": thing,
                "thing_does": made["h_thing_does"], "thing_feels": made["i_thing_feels"], "size": made["j_size"], "camera": made["k_camera"], "when": when,
                "shout": shout if len(shout) <= 10 and shorts.bare(shout) not in ("empty", "none") else "", "alive": bool(thing) and cast[thing]["alive"],
                "speaker": "thing" if line["who"] in cast else line["who"]}
        shot["also"] = next((name for name in cast if name not in (thing, self.trouble) and not cast[name]["alive"]
                             and re.search(rf"\b{re.escape(name)}\b", re.sub(NICKNAME, "", line["say"], flags=re.I), re.I)), "")  # "The sock uses the book as a ramp" needs both.
        for name in self.players:  # Who makes the trouble is a person here, so both of you are seen.
            if line["who"] == name or re.search(rf"\b{re.escape(name)}\b", line["say"], re.I) or name == self.trouble and re.match(r"\W*(he|she|it)\b", line["say"], re.I):
                mine = line["who"] != name and re.match(r"\W*((so|then|now|and|fine)\W+)*you\b", line["say"], re.I)
                shot.update({"who": "you", "with": name, "with_feels": "angry"} if mine else {"who": name, "with": "you", "with_feels": "surprised"})
                if mine and (act := doing(line["say"])) and not thing:
                    shot["does"] = "points" if act in ("hugs", "holds", "eats", "throws", "is stuck", "pushes", "pulls") else act
                break
        if before:  # The story stays where it is until a line says something else. Otherwise nobody understands where we are.
            shot["place"] = before["place"]
            shot["night"] = True if re.search(NIGHT, line["say"], re.I) else False if re.search(DAY, line["say"], re.I) else before["night"]
        shot["place"] = place_of(line["say"]) or shot["place"]
        if shot["place"] == "nowhere" and "living room" in self.places:
            shot["place"] = "living room"  # Every story happens somewhere.
        if shot["does"] in NEEDS and (shot["thing"] or shot["does"] != "eats") and not re.search(NEEDS[shot["does"]], line["say"], re.I):
            act = INSTEAD.get(shot["feels"], "stands")
            shot["does"] = act if act in self.acts and not (before and before["does"] == act) else "points"
        if shot["thing_does"] in NEEDS and not re.search(NEEDS[shot["thing_does"]], line["say"], re.I):
            shot["thing_does"] = "jumps" if not before or before["thing_does"] != "jumps" else "shakes"
        if shot["who"] != "nobody" and shot["thing"] and (act := doing(line["say"])):
            shot["does"] = act
            if act in ("hugs", "holds", "eats", "throws"):  # It has to fit into two arms, and both have to be seen.
                shot.update(thing_does="sits", size="big" if shot["size"] == "giant" else shot["size"], camera="zoom in" if shot["camera"] in CLOSE else shot["camera"])
            if act == "is stuck":  # The end of many stories: you sit where the thing was, and it looks at you.
                shot.update(thing_does="sits", size="big", camera="zoom out", feels="embarrassed", thing_feels="happy", also="")
            if act == "hugs":
                shot.update(feels="happy", thing_feels="happy")
        for heard, feels in ((r"laugh|smil|giggl|grin", "happy"), (r"angr|furious|growl", "angry"), (r"\bcr(y|ies|ied)\b|\bsad", "sad")):
            if re.search(heard, line["say"].lower()) and not re.search(r"\byou (laugh|smil|cry)", line["say"].lower()):
                shot["thing_feels"] = feels
        if line["who"] in cast:
            shot.update(thing=line["who"], alive=True)
        elif line["who"] in self.people[:-1]:
            shot["who"] = line["who"]
            if shot["does"] == "sleeps":
                shot["does"] = "points"
        if not shot["thing"] and shot["who"] == "nobody":
            shot["who"] = "you"
        if shot.get("with") == shot["who"]:
            shot["with"] = ""
        if not shot["thing"] and (shot["does"] in ("holds", "eats", "throws") or shot["camera"] == "close on thing"):
            shot["does"], shot["camera"] = "looks closely" if shot["does"] in ("holds", "eats", "throws") else shot["does"], "zoom in"
        if shot["who"] == "nobody" and shot["camera"] == "close on face":
            shot["camera"] = "close on thing"
        shot["thing_does"] = moving(line["say"], shot["thing"]) or shot["thing_does"]
        if re.search(SINGS, line["say"], re.I):  # Notes come out of whoever sings.
            shot["sings"] = "who" if re.match(r"\W*(so |then |now |and )*you\b[^,.]*\b(sing|hum)\b", line["say"], re.I) or not shot["thing"] else "thing"
        if shot["thing_does"] == "swallows" and not re.search(MOVING["swallows"], line["say"], re.I):
            shot["thing_does"] = "jumps"  # Nothing is eaten that the line does not mention.
        if shot["camera"] == "close on face" and shot["thing"] and moving(line["say"], shot["thing"]):
            shot["camera"] = "zoom out"  # Something happens here, so all of it must be seen.
        if shot["thing_does"] == "hits" and shot["who"] != "nobody":
            shot.update(camera="shake", size="big")  # Who is hit has to be seen as well.
        if set(shorts.bare(shot["also"]).split()) & set(HINTS.get(shot["place"], "").split()):
            shot["also"] = ""  # The place shows it already.
        if before and shot["camera"] in CLOSE and (before["camera"] in CLOSE or before.get("near")):
            shot["camera"] = "push in" if before["camera"] != "push in" else "zoom out"
        shot["near"] = bool(before) and before["camera"] in CLOSE  # After a close picture come two that show the whole place.
        if before and shot["camera"] == before["camera"]:
            shot["camera"] = next(c for c in ("push in", "zoom in", "zoom out", "shake") if c != before["camera"] and c != "shake")
        if before and all(shot[k] == before[k] for k in ("does", "thing_does", "thing", "who")):
            if shot["thing"] and shot["who"] != "nobody":
                shot["camera"] = "zoom out" if before["camera"] != "zoom out" else "zoom in"
        return shot

    # The tools it works with

    def draw_sheets(self, drawings):
        """Pictures of single things, to look at."""
        out = self.temp / "sheets"
        out.mkdir(exist_ok=True)
        self.stage({"sheets": drawings}, out)
        small = []
        for number in range(len(drawings)):  # Small pictures are looked at much faster.
            self._ffmpeg("-i", f"sheets/sheet-{number}.jpg", "-vf", "crop=1000:1000:40:390,scale=448:448", "-frames:v", 1, "-update", 1, f"sheets/small-{number}.jpg")
            small.append((out / f"small-{number}.jpg").read_bytes())
        return small

    def stage(self, job, out):
        file = self.temp / "stage.json"
        file.write_text(json.dumps(job), encoding="utf-8")
        # As long as pictures come, it may go on: a long film without a graphics card takes its time. The worker stops by itself when none come.
        pictures = round(job["timeline"][-1]["end"] * job["rate"]) if "timeline" in job else 0
        addons.work(self._addon("stage"), "stage", file, self._program(), out, stopping=self.box.stopping, timeout=600 + 10 * pictures)

    # 5. Voices, filming and sound

    def voice_job(self, lines, voice, shots=()):
        """Who says each line, and how, if the film says how its scenes feel. The voices of the other films stay as they were."""
        mine = self.folk.voices() if self.folk else {}
        cast = [(voice, 1) if l["who"] == "narrator" else self.voicing.get(l["who"]) or VOICES.get(l["who"]) or mine.get(l["who"]) or VOICES["thing"] for l in lines]
        ways = {"ways": voices.ways(lines, shots)} if len(shots) == len(lines) and any(s.get("mood") for s in shots) else {}
        return {"voice": voice, "speed": shorts.SPEED, "cast": cast, "lines": [l["say"] for l in lines], **ways}

    def speak(self, lines, voice):
        self.box.tell("5. Recording the voices.")
        what, job = self.voice_job(lines, voice, self.directed), self.temp / "voice.json"
        spoken = self.voices.of(what) if self.voices else None  # Most of it is there already, if the film is watched while it is made.
        if not spoken:
            self._go_on()
            job.write_text(json.dumps(what), encoding="utf-8")
            spoken = json.loads(addons.work(self._addon("voice"), "voice", job, self.temp, stopping=self.box.stopping, timeout=3600))  # A slow processor, and a long story.
        if (length := sum(v["lasts"] + shorts.GAP for v in spoken)) > shorts.MOST:
            raise shorts.ShortError(f"The story takes {length:.0f} seconds to say, and the most is {shorts.MOST}.")
        return spoken

    def timeline(self, lines, spoken):
        """When each line is on screen, in whole pictures, and when each of its words is said."""
        out, start = [], 0.0
        for line, voice in zip(lines, spoken):
            end = round((start + voice["lasts"] + shorts.GAP) * shorts.RATE) / shorts.RATE
            out.append({"start": start, "end": end, "words": [[w, a, b] for w, a, b in shorts.word_times(line["say"], start, voice["lasts"], voice["pauses"])]})
            start = end
        return out

    def moments(self, shots, timeline):
        """[(sound, seconds)]: what is heard, at the word where play.js lets it happen."""
        cues, starts = [], [t["start"] for t in timeline]
        self.heard = {"story": sound.story(shots, starts, timeline[-1]["end"]), "places": sound.scenery(shots, starts, timeline[-1]["end"])} if any(s.get("mood") for s in shots) else {}
        for number, (shot, part) in enumerate(zip(shots, timeline)):
            long = part["end"] - part["start"]
            said = next((a - part["start"] for w, a, _ in part["words"] if shot["when"] and shorts.bare(w).startswith(shot["when"])), long * 0.35)
            at = part["start"] + (0.12 if number == 0 else max(0.12, min(said, long * 0.75)))
            kind = self.sounds.get(shot["thing_does"]) if shot["thing"] else None
            told, before = bool(self.heard), shots[number - 1] if number else {}
            if number and (not told or before["place"] != shot["place"] and part["start"] not in self.heard["story"]["big"]):  # A talk of ten short lines needs no ten cuts that are heard, and the big moment has silence before it.
                cues.append(("cut", part["start"]))
            if told:
                cues += (walks := sound.walks(shot, part["start"], part["end"]))
                if shot.get("enters") in ("who", "both"):  # First they come in, and then they do it. The same times as in play.js.
                    door = 0.75 if shot["place"] in sound.INDOORS and long > 2.2 else 0.1
                    at = max(at, part["start"] + min(door + min(max(long * 0.45, 0.65), 1.35), long * 0.7))
                kind = kind if walks and shot["does"] == "walks" else sound.deed(shot) or kind
            if kind := kind or ACT_SOUNDS.get(shot["does"]):
                cues.append((kind, at))
            elif shot["shout"] or shot["camera"] == "shake":
                cues.append(("thud", at))
        return cues

    def mix(self, spoken, cues, starts, length, mood):
        self.box.tell("7. Making the music and the sounds.")
        heard = getattr(self, "heard", {})
        told = heard and mood == "auto"  # With any other word the user asked for one kind of music, and gets it.
        self.sounds_job({"length": length, "seed": self.topic, "mood": "" if told else "upbeat" if mood == "auto" else mood, "own": "", "places": heard.get("places", []), **({"story": heard["story"]} if told else {}),
                         "voice": [[str(self.temp / f"{n}.wav"), start] for n, start in enumerate(starts)],
                         "cues": [[kind, at, 1, n % 5] for n, (kind, at) in enumerate(cues)]})

    def sounds_job(self, what):
        """Have sound_worker.py write mix.wav."""
        job = self.temp / "sound.json"
        job.write_text(json.dumps(what), encoding="utf-8")
        addons.work(self._addon("voice"), "sound", job, self.temp, stopping=self.box.stopping, timeout=3600)

    def film(self, lines, shots, spoken, mood):
        """The finished video from what was chosen."""
        timeline = self.timeline(lines, spoken)
        length = timeline[-1]["end"]
        self.mix(spoken, self.moments(shots, timeline), [t["start"] for t in timeline], length, mood)
        self.box.tell(f"8. Filming {round(length * shorts.RATE)} pictures.")
        most = 2 if self.solid and os.name == "nt" else 4  # A graphics card is quick enough with two, and is not to be filled up.
        parts = max(1, min(most, (os.cpu_count() or 2) - 1))
        self.stage({"book": self.drawn, "shots": shots, "timeline": timeline, "rate": shorts.RATE, "parts": parts, "solid": self.solid, "people": {**self.crew_too, **(self.folk.own if self.folk else {})},
                    "sets": self.sets, "puppets": self.puppets(shots), "style": styles.job(self.style), "own": self.own_styles(shots), **({"tale": self.tale} if self.tale else {})}, self.temp)
        if lettering := styles.job(self.style or self.overall):
            shutil.copy(styles.FONTS / lettering["font"], self.temp)
        (self.temp / "words.ass").write_text(shorts.captions([l["say"] for l in lines], [{**v, "lasts": t["end"] - t["start"] - shorts.GAP} for v, t in zip(spoken, timeline)], self.together, self.style or self.overall),
                                             encoding="utf-8")
        (self.temp / "parts.txt").write_text("".join(f"file part{n}.mp4\n" for n in range(parts)), encoding="utf-8")
        self._ffmpeg("-f", "concat", "-i", "parts.txt", "-i", "mix.wav", *([] if styles.has_scheme(self.style) else ["-vf", "ass=words.ass:fontsdir=."]), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,volume=0.42", "-ar", 48000,
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", 20, "-pix_fmt", "yuv420p", "-r", shorts.RATE, "-c:a", "aac", "-b:a", "160k",
                     "-movflags", "+faststart", "-shortest", "video.mp4")
        return self.temp / "video.mp4", length

    def wrap(self, idea, lines):
        said = "\n".join(l["say"] for l in lines)
        made = self.ask(ROLE, f"This is a finished cartoon:\n{said}\n\nFill in: \"title\", under 60 characters, that says what goes wrong for \"you\" and makes "
                              "people want to see it; \"caption\", one short question to the viewers about their own life; \"hashtags\", 3 to 5 words that say what "
                              "it is about.", form(caption=str, hashtags=rows({"type": "string"}, 3, 5), title=str))
        return {"title": " ".join(made["title"].split()).strip('"')[:90], "caption": f"{made['caption'].strip()}\n\n{MADE_BY}", "hashtags": made["hashtags"], "lines": lines}

    def make(self, idea, seconds, voice, music, channel=""):
        """The whole way, from an idea to a folder with a video that is ready to post. Whoever has the page open can watch it from the first scenes on."""
        self.known(voice, "auto")  # Now, and not after an hour of directing.
        with live.follow(self):
            return self.produce(idea, seconds, voice, music, channel)

    def produce(self, idea, seconds, voice, music, channel):
        self.topic, self.book, self.drawn = idea, Sketchbook(self.box.home), {}
        wishes = [f for f in self.box.facts() if re.search(r"\b(videos?|cartoons?|films?|shorts|draw\w*|stor(y|ies)|funny|jokes?)\b", f, re.I)][:8]
        self.kept_wishes = "\nWhat the user told you to keep to:\n" + "\n".join(f"- {f}" for f in wishes) if wishes else ""
        for part in ("stage", "video", "voice"):  # First, so that the work is not lost because a part cannot be fetched.
            self._addon(part)
        lines = self.story(idea, seconds)
        cast = self.cast(lines)
        there = self.actors(cast)
        lines = [{**line, "who": there.get(line["who"], line["who"])} for line in lines]
        self.undrawn, self.many = list(cast), len(cast)
        if self.ahead or not (self.reel and self.along):
            self.draw_for(set(cast), cast)
        self.gather(lines)
        self.voice = voice
        if self.reel:  # Its model loads while the first scene is chosen.
            self.voices = live.Voices(self, voice)
            self.voices.start()
        shots = self.direct(lines, cast)
        self.undrawn = ()  # What no scene shows is not drawn.
        lines = [*lines, {"say": self.ending, "who": "narrator"}]
        shots.append(self.goodbye(channel))
        self.publish(lines, shots)
        script, self.directed = self.wrap(idea, lines), shots
        spoken = self.speak(lines, voice)
        if self.reel:
            for number, said in enumerate(spoken):
                self.reel.hear(number, said, live.patiently((self.temp / f"{number}.wav").read_bytes))
            self.reel.whole()
        mood = self.mood(music, shots)
        self.box.rest()  # Drawing thousands of pictures needs the memory that the chat model holds. It loads again by itself.
        video, length = self.film(lines, shots, spoken, mood)
        self.inspect(video, length)
        return self.pack(script, video, []), script, length

    def mood(self, music, shots):
        """The music for mix(). "auto" follows the scenes if they say how they feel."""
        told = music == "auto" and any(s.get("mood") for s in shots)
        return "" if music in ("none", "effects") else music if told or music in sound.MUSIC else "upbeat"

    def goodbye(self, channel):
        """The last picture: subscribe, with the name of the channel and its picture if there is one."""
        picture = next((f for f in (self.box.folder / "channel.png", self.box.folder / "channel.jpg") if f.is_file()), None)
        return {"place": "nowhere", "night": False, "who": "you", "does": "cheers", "feels": "happy", "thing": "", "thing_does": "sits", "size": "big",
                "alive": False, "camera": "push in", "when": "", "shout": "", "speaker": "narrator", "end": channel or "SUBSCRIBE",
                "picture": f"data:image/{'png' if picture.suffix == '.png' else 'jpeg'};base64,{base64.b64encode(picture.read_bytes()).decode()}" if picture else ""}

    def report(self):
        return "This is a made-up story. Nothing in it was looked up.\n"
