"""Films a true script on the solid stage: people act out each line in 3D places, with things that can be cut open to see how they work.

The words come from shorts.py, which checks them against sources. The steps and the sounds are those of cartoon.py. The places, things
and people are built in stage/world.js, things.js and solid.js, and act.js moves them. A thing that is not among them is an emoji that is
blown up like a cushion, if a line really names it. What there is no emoji of is looked up, drawn and kept; see wordbook.py.
"""
import base64
import collections
import json
import random
import re
import unicodedata
from pathlib import Path

from . import addons, art, cartoon, likeness, paint, places, realistic, schemes, shorts, sound, stories, storyboard, web, wordbook

WORKERS = ["farmer", "worker", "scientist", "cook", "king"]
PEOPLE = [*cartoon.PEOPLE[:-1], *WORKERS, "nobody"]
# Who can be named in a line, one of them and several of them. The looks of most are in stage/people.js, the others come with the film.
ROLES = {"musician": ("musician|drummer|singer|fiddler", "musicians|a band|the band"), "friend": ("neighbou?r|villager|visitor|passenger", ""), "judge": ("judge", "judges in"), "queen": ("queen|empress|princess|daughter of the king", "queens"), "king": ("king|czar|tsar|emperor|sultan", "kings|emperors|nobles"),
         "knight": ("knight|hero|warrior", "knights|heroes|warriors"), "doctor": ("doctor|physician|surgeon|nurse|dentist|paramedic", "doctors|physicians|surgeons|nurses|dentists|paramedics"),
         "sailor": ("sailor|captain|fisherman", "sailors|fishermen"), "soldier": ("soldier|general", "soldiers|the army"), "burglar": ("thief|robber|burglar|smuggler", "thieves|robbers|burglars|smugglers"),
         "monk": ("monk|priest|bishop", "monks|priests|bishops"), "teacher": ("teacher|professor", "teachers|professors"), "police officer": ("police officer|policeman|cop", "police officers|the police"),
         "scientist": ("scientist|researcher|engineer|inventor|chemist|expert", "scientists|researchers|engineers|inventors|chemists|experts"), "farmer": ("farmer|gardener", "farmers|gardeners"), "pirate": ("pirate", "pirates"),
         "astronaut": ("astronaut", "astronauts"), "firefighter": ("firefighter|fireman", "firefighters|firemen"), "cook": ("cook|chef|baker|butcher", "chefs|bakers|butchers"), "worker": ("worker|builder|miner|plumber|electrician|carpenter|mechanic|janitor", "workers|builders|miners|plumbers|electricians|carpenters|mechanics"),
         "cowboy": ("cowboy|cowgirl|sheriff", "cowboys"), "viking": ("viking(?! ship)", "vikings"), "ninja": ("ninja", "ninjas"), "clown": ("clown(?! ?fish)|jester", "clowns"), "detective": ("detective|spy|secret agent", "detectives|spies"), "pilot": ("pilot(?! light| episode| whale| study)", "pilots"),
         "bride": ("bride", "brides"), "nun": ("nun", "nuns"), "diver": ("diver", "divers"), "samurai": ("samurai", ""), "santa": ("santa", "santa(?: claus)?"), "roman": ("gladiator|centurion|roman (?:soldier|general|emperor)", "the romans|gladiators|roman soldiers"), "artist": ("artist|sculptor", "artists"),
         "explorer": ("explorer|hiker|tourist|camper|archaeologist", "explorers|hikers|tourists|campers|archaeologists"), "caveman": ("caveman|neanderthal", "cavemen|neanderthals"), "prisoner": ("prisoner|convict", "prisoners|inmates"),
         "waiter": ("waiter|waitress|bartender|barista|barber|hairdresser|cashier|shopkeeper", "waiters|waitresses|barbers|hairdressers"), "dancer": ("dancer|ballerina", "ballerinas"), "student": ("student|teenager", "students|teenagers"), "athlete": ("athlete|runner(?!-?up| up)|swimmer|cyclist|surfer|boxer(?! shorts| dog)|sprinter", "athletes|runners|swimmers|cyclists|surfers|boxers(?! shorts)|sprinters"),
         "superhero": ("superhero", "superheroes"), "grandpa": ("old man|grandpa|grandfather", ""), "grandma": ("old woman|old lady|grandma|grandmother", ""), "boss": ("boss|lawyer|manager|mayor|businessman", "lawyers|managers|businessmen"),
         "wizard": ("wizard|magician", "wizards|magicians"), "mom": ("woman who|woman began|woman started|woman asked", ""), "kid": ("child|kid|boy|girl", "children|kids")}
MANY = {who: many or "-" for who, (_, many) in ROLES.items()}
ROLES = {who: re.compile(rf"\b(?:an?|the|one|his|her|their|some|this|that|another|every|called|named) (?:\w+ )?(?:{one_})\b" + (rf"|\b(?:{many})\b" if many else ""), re.I) for who, (one_, many) in ROLES.items()}
CREW = {"musician": {"age": "adult", "build": "slim", "hair": "#8a4a22", "cut": "long", "hat": "beanie", "top": "#c23a3a", "top2": "#ffd83b", "legs": "#2f5f9a", "shoe": "#4a3428", "wear": "jacket"},
        "judge": {"gear": "judge", "age": "old", "build": "round", "hair": "#e9e7ef", "cut": "curly", "top": "#2b2b38", "top2": "#c23a3a", "legs": "#2a2d40", "shoe": "#1c1c28", "wear": "robe", "extras": ["specs", "wrinkles"]},
        "sailor": {"gear": "sailor", "age": "adult", "build": "broad", "hair": "#8a4a22", "cut": "short", "hat": "beanie", "top": "#2f5f9a", "top2": "#f4f1e8", "legs": "#e9e2d0", "shoe": "#4a3428", "wear": "sweater", "extras": ["beard"]},
        "soldier": {"gear": "soldier", "age": "adult", "build": "broad", "hair": "#3a2a22", "cut": "short", "hat": "beanie", "top": "#6f7a4a", "top2": "#4f5a34", "legs": "#5f6a40", "shoe": "#3a2a1c", "wear": "uniform"},
        "monk": {"age": "adult", "build": "round", "hair": "#6b4a2f", "cut": "bald", "top": "#7a5236", "top2": "#c9a86a", "legs": "#5a3b22", "shoe": "#4a3428", "wear": "robe"},
        "cowboy": {"age": "adult", "build": "slim", "hair": "#8a5a2a", "cut": "short", "hat": "cowboy", "top": "#b5482f", "top2": "#7d4c26", "legs": "#3f5f8f", "shoe": "#5a3418", "wear": "shirt", "extras": ["scarf", "mustache"]},
        "viking": {"gear": "viking", "age": "adult", "build": "broad", "hair": "#c9652a", "cut": "braids", "hat": "beanie", "top": "#6f5a3c", "top2": "#8f9aa6", "legs": "#4a3a2e", "shoe": "#3a2a1c", "wear": "sweater", "extras": ["beard"]},
        "ninja": {"gear": "ninja", "age": "adult", "build": "slim", "hair": "#1c1c28", "cut": "short", "hat": "beanie", "top": "#2a2c3a", "top2": "#c8332b", "legs": "#23242f", "shoe": "#1c1c28", "wear": "robe"},
        "clown": {"gear": "clown", "age": "adult", "build": "round", "hair": "#ff7a1f", "skin": "#fbeee2", "cut": "curly", "hat": "party", "top": "#ffd83b", "top2": "#e8432e", "legs": "#3f7fc4", "shoe": "#e8332b", "wear": "overalls", "extras": ["bow"]},
        "detective": {"gear": "detective", "age": "adult", "build": "average", "hair": "#3a2a22", "cut": "side", "hat": "cowboy", "top": "#b99a6a", "top2": "#8a6f48", "legs": "#4a4438", "shoe": "#33251f", "wear": "coat", "extras": ["tie"]},
        "pilot": {"gear": "pilot", "age": "adult", "build": "average", "hair": "#2b2330", "skin": "#c98a5c", "cut": "short", "hat": "police", "top": "#22304f", "top2": "#ffd24a", "legs": "#22304f", "shoe": "#1c1c28", "wear": "uniform", "extras": ["tie", "badge"]},
        "bride": {"gear": "bride", "age": "adult", "build": "slim", "hair": "#6b4a2f", "cut": "long", "top": "#fbf9ff", "top2": "#e6dff2", "legs": "#f4f1fa", "shoe": "#fdfdfd", "wear": "dress", "extras": ["lash", "earrings"]},
        "nun": {"gear": "nun", "age": "adult", "build": "average", "hair": "#2a2c3a", "cut": "short", "hat": "beanie", "top": "#2a2c3a", "top2": "#fbfaf5", "legs": "#23242f", "shoe": "#1c1c28", "wear": "robe"},
        "diver": {"gear": "diver", "age": "adult", "build": "slim", "hair": "#25303f", "cut": "short", "hat": "beanie", "top": "#25303f", "top2": "#ff8a1f", "legs": "#25303f", "shoe": "#ff8a1f", "wear": "sport"},
        "samurai": {"gear": "samurai", "age": "adult", "build": "broad", "hair": "#1c1c28", "cut": "short", "hat": "beanie", "top": "#a92a1c", "top2": "#2b2b38", "legs": "#33363f", "shoe": "#1c1c28", "wear": "robe", "extras": ["mustache"]},
        "santa": {"gear": "santa", "age": "old", "build": "round", "hair": "#f4f1e8", "cut": "long", "hat": "beanie", "top": "#d9342b", "top2": "#fbfaf5", "legs": "#c02a22", "shoe": "#1c1c28", "wear": "coat", "extras": ["beard"]},
        "roman": {"gear": "roman", "age": "adult", "build": "broad", "hair": "#3a2a22", "cut": "short", "hat": "fire", "top": "#c8332b", "top2": "#d3a24a", "legs": "#c98a5c", "shoe": "#7a4a26", "wear": "robe"},
        "artist": {"gear": "artist", "age": "adult", "build": "slim", "hair": "#8a3b1e", "cut": "bob", "hat": "beanie", "top": "#fbfaf5", "top2": "#4fb0b8", "legs": "#2f3550", "shoe": "#1c1c28", "wear": "apron", "extras": ["scarf"]},
        "explorer": {"gear": "explorer", "age": "adult", "build": "average", "hair": "#a8622a", "cut": "ponytail", "hat": "cowboy", "top": "#c9a86a", "top2": "#8a6a3a", "legs": "#7a6a48", "shoe": "#5a3b22", "wear": "shirt", "extras": ["scarf"]},
        "caveman": {"gear": "caveman", "age": "adult", "build": "broad", "hair": "#4a2f1e", "skin": "#d09a6c", "cut": "spiky", "top": "#a8743a", "top2": "#7a5026", "legs": "#a8743a", "shoe": "#d09a6c", "wear": "robe", "extras": ["beard"]},
        "prisoner": {"gear": "prisoner", "age": "adult", "build": "average", "hair": "#3a2a22", "cut": "short", "hat": "beanie", "top": "#ff8a1f", "top2": "#d96a08", "legs": "#ff8a1f", "shoe": "#33363f", "wear": "overalls"},
        "waiter": {"age": "adult", "build": "slim", "hair": "#2b2330", "cut": "side", "top": "#33363f", "top2": "#f4f1e8", "legs": "#23242f", "shoe": "#1c1c28", "wear": "apron", "extras": ["bow", "mustache"]},
        "dancer": {"age": "adult", "build": "slim", "hair": "#3a2a22", "skin": "#8f5a3c", "cut": "bun", "top": "#ff9fbf", "top2": "#f5d3e2", "legs": "#fbe3ec", "shoe": "#ff7fa8", "wear": "dress", "extras": ["lash"]},
        "student": {"age": "teen", "build": "slim", "hair": "#2b2330", "skin": "#e0a878", "cut": "side", "top": "#7a5fd0", "top2": "#5a44a8", "legs": "#3f4f7a", "shoe": "#fdfdfd", "wear": "hoodie", "extras": ["freckles"]}}
# What makes no sense when it is true: things that hug, talk or chase somebody.
SILLY = {"chases", "hits", "talks", "swallows", "climbs on", "opens the door", "knocks at the door", "grabs", "hides behind", "follows",
         "sits in your chair", "waves", "stinks"}
MOVES = [m for m in cartoon.MOVES if m not in SILLY]
CUT = "is cut open"
MOVES.append(CUT)
MOVES += storyboard.NEW
COMMON = "COMMON KNOWLEDGE"
JOKE = "Only a joke or a figure of the story talking"
BELIEF = re.compile(r"\W*(?:(?:everybody|everyone|most people|people|they|you) (?:all )?(?:say|think|believe|blame)s?|you(?:'d| would| might| may) (?:think|say|guess))\b", re.I)
SOMEBODY = re.compile(r"\b(I|we|you|your|he|she|they|suspects?|case|let's|nobody|somebody)\b", re.I)
CHECKED = f"Every line was checked. No source that was read says those marked {COMMON}, so look at them before you post the video."
DESIGNED = ["library", "laboratory", "garage", "bakery", "museum", "attic", "mountain", "church", "castle", "courtroom", "old town", "ship deck", "plane cabin"]  # Only a blueprint knows these, see places.py.
PLACES = [*cartoon.PLACES, "under the ground", "inside a machine", *DESIGNED]
HINTS = {"library": "library librarian bookshelf bookshelves", "laboratory": "laboratory lab chemist", "garage": "garage mechanic workbench", "bakery": "bakery baker dough",
         "museum": "museum", "attic": "attic loft", "mountain": "mountain mountains peak peaks cliff cliffs cave caves", "church": "church churches cathedral chapel", "castle": "castle castles throne palace", "courtroom": "courtroom judge jury", "old town": "village villages villagers townspeople marketplace", "ship deck": "deck sailors crew aboard", "plane cabin": "", "under the ground": "underground soil root roots burrow burrows tunnel tunnels dirt buried", "inside a machine": "gear gears piston pistons turbine generator motor",
         **{place: " ".join(w for w in words.split() if w not in ("outside", "work", "wheel", "drives", "driving", "driver", "store", "living")) for place, words in cartoon.HINTS.items()}}
# (A motor that drives a wheel is no car, and what works is no office.)
THERE = [(place, re.compile(rf"\b(?:{words})\b", re.I)) for place, words in (  # What one word alone does not tell: a ship is a thing, but on a ship is a place.
    ("ship deck", r"on (?:a|an|the|his|her|their|your|this) (?:\w+ )?ship|on board"),
    ("plane cabin", r"(?:on|in|inside|out of|sit in|board) (?:a|an|the|your|this) (?:\w+ )?(?:air)?plane|flight attendants?|(?:air)?plane windows?"),
    ("courtroom", r"in court|(?:on|put on|stands?) trial|found (?:not )?guilty|witness(?:es)?"))]
AGE = re.compile(r"\b1[0-8]\d\d\b|\b[4-9]00 years ago|\bMiddle Ages\b", re.I)  # So long ago, a street has no cars.
INSIDE = re.compile(r"\b(inside|within|contains?|made (up )?of|full of|hidden|filled)\b", re.I)
COMPARED = re.compile(r",?\s*\b(?:just )?(?:like|as if|as though)\b[^.,;!?]*|\s*\bas \w+ as [^.,;!?]*", re.I)
ACTS = [*(a for a in cartoon.ACTS if a not in ("hugs", "is stuck", "locks the door", "hides", "cries")), "dances"]
LOUD = {"shrinks": r"shr[iu]nk|small|little|\bless|narrow|squeez|tiny|empt|\blos[et]", "grows": r"\bgr[eo]w|\bbig|swell|swoll|\bmore\b|puff|expand|stretch|giant|huge",
        "spins": r"spin|spun|\bturn|whirl|\bround|rotat|\broll|twist", "splashes": r"water|splash|pour|rain|\bwet|\bsea\b|ocean|drip|drop|swim|swam|spill|wash|milk|juice|coffee|\btea\b|flood|wave", "melts": r"melt|thaw|drip", "burns": r"\b(burn|fire|flame|ignit|blaz|lit\b)", "explodes": r"\b(explo|burst|bang\b|blow(?:s|ing)? up|blew up|blown up|boom|pop(?:s|ped|ping)?\b)", "melts": r"\b(melt|thaw|soft|liquid|drip)",
        "breaks": r"\b(break|broke|crack|smash|snap|split|shatter|fall apart)", "multiplies": r"\b(\d|many|more|thousand|million|billion|hundred|every|all|full|lots|dozen|two|three)"}
YEAR = re.compile(r"\b(?:in|since|around|until|by|of|year|about|before|after|from) (?:1\d{3}|20\d\d)\b(?! (?:people|men|kilomet|miles|meters|degrees|times|of|years|pounds|tons))", re.I)
LABEL = re.compile(r"\$?\d[\d,.]*\d ?%?|\$?\d ?%?")

ROLE = "You make short films that explain something true, so that a child understands it. You do each task by filling in a form."
DIRECT = """You are the director. A voice tells the lines, and for one line at a time you choose what is seen.
Everything in the film is drawn in one art style: people, things and places belong together. No photos.
- "a_picture": in one short sentence, what we see somebody do or what we see happen. It has to show exactly what the line says, so that someone \
without sound understands it too.
- "b_place": where that is: forest, farm, garden, beach, sea (under water), space, street, park, shop, kitchen, restaurant, office, school, hospital, \
roof, bedroom, living room, inside the body, under the ground (the earth is cut open), inside a machine, library, laboratory, garage, bakery, museum, attic, mountain (caves too), church, castle, courtroom, old town (streets of long ago), ship deck, plane cabin (inside an airplane) or another one of the list. A hot far country is forest or farm, a factory is office. Stay where the story is, until \
it goes somewhere else. "nowhere" is a bright background, for a number or an idea.
- "c_night": true if it is dark.
- "d_who": who does it: farmer, worker, scientist, cook, king, you (who is watching), mom, dad, grandma, kid, friend, boss or nobody. "nobody" if only the thing matters.
- "e_does": what that person does with the thing or beside it.
- "f_feels": their face.
- "g_thing": the thing that the line is about.
- "h_thing_does": what happens to the thing: falls (from above), flies in, grows, shrinks, shakes, spins, floats away, melts, multiplies, explodes, \
burns, splashes, jumps, runs, breaks, hangs (from above, on a rope), cracks open, rolls, slides, heats up, freezes, glows, goes dark, is built, goes in or comes out (of the other thing) or is cut open (to see what is inside or how it works). "sits" only if nothing happens to it.
- "i_thing_feels": calm.
- "j_size": how big the thing is: small, big or giant.
- "k_camera": "close on thing" to look at it, "close on face" for a feeling, "zoom out" to show how many or how big, "zoom in" for a surprise, \
"shake" for a shock, otherwise "push in".
- "l_word": the one word of the line at which it happens, copied from the line.
- "m_shout": empty.
It gets worse from line to line, and then it turns. After a surprise, show the face of somebody who saw it.
Each picture must differ from the one before in what is done, and in the camera."""
# Films that people watched to the end, directed line by line in the same form. The one that is most like the new film is its example.
FILMS = json.loads((Path(__file__).with_name("stage") / "films.json").read_text(encoding="utf-8"))
KIND = cartoon.form(kind=[f["kind"] for f in FILMS.values()])
# Five ways to tell something true as a story, each with the turns it takes and a film that people liked, and questions that would make good films.
BOOK = json.loads(Path(__file__).with_name("storybook.json").read_text(encoding="utf-8"))
SHAPES = BOOK["shapes"]
CARDS = BOOK["cards"]  # How it really goes, for each of those questions, written down and checked before. What a small model makes up about noses is wrong.
STORYBOOK = "The storybook of Spedicus, where these facts were written down and checked before"
RIDDLE = SHAPES["riddle"]
# What lives only in old stories is told the way they tell it. Told as a riddle, a griffin broke its egg and flew off, and in the next line all of it was "just a drawing".
LEGEND = re.compile(r"\b(griffins?|gryphons?|(?<!komodo )(?<!bearded )(?<!water )(?<!sea )dragons?(?!\W(?:fruits?|boats?)\b)|unicorns?|mermaids?|phoenix(?:es)?|krakens?|cyclops(?:es)?|basilisks?|werewol(?:f|ves)|vampires?(?! (?:bats?|squids?))|"
                    r"minotaurs?|medusa|hydras?|centaurs?|pegasus|sphinx(?:es)?|goblins?|trolls?|fair(?:y|ies)|elf|elves|gnomes?|leprechauns?|yetis?|bigfoot|loch ness|sea monsters?|chimeras?|cerberus|banshees?)\b", re.I)
NOT_REAL = re.compile(r"\b(?:do(?:es)?(?:n't| not) (?:\w+ ){0,2}exist|never (?:really )?existed|(?:is|are|was|were)(?:n't| not) real|made[- ]up|(?:\w+'s|is|are|was|were) (?:all )?(?:just|only) (?:in )?(?:an? |the )?(?:\w+ ){0,2}(?:drawings?|paintings?|pictures?|paper|story|stories|fantasy|tales?|myths?|legends?|pencil)|no (?:such thing|\w+ (?:ever )?(?:lives?|exists?))|trick of (?:the )?light|fictional|imaginary|fake|mythical (?:creatures?|beings?|animals?)|never (?:flew|lived|walked))\b", re.I)
DRAFTS = 3  # How often he tells the story. The one that hangs together best is taken.
THINGS = """You choose the props for a short film. For each line, give 1 or 2 emoji of the things that it talks about, the most important first: the animal, plant, \
food, tool, machine or stuff itself, not what it is only compared with. If the line says "it", show what "it" is. Show the same thing with the same emoji in every line. No faces, people, \
hands, arrows, signs or symbols.
- "a_things": for each line, the 1 to 3 things in it that one could take a photo of, each in 1 or 2 words copied from the line, such as "nest", "glass tube" or "ostrich". \
Every animal, plant, tool, food and place that the line talks about, so that one sees what is told. Nothing that nobody can see: no question, joke, reason, heat or time.
- "lines": the emoji for each line."""
for place, plan in places.PLACES.items():  # A place whose blueprint says by which words it is known needs nothing else here.
    if "words" in plan:
        DESIGNED.append(place)
        PLACES.append(place)
        HINTS[place] = plan["words"]
        if "phrases" in plan:
            THERE.append((place, re.compile(rf"\b(?:{plan['phrases']})\b", re.I)))
del place, plan
INNER = ("inside the body", "inside a machine", "under the ground")
HOME = """Think of {thing}, in a film that answers: {topic}
- "a_who": who uses it or has it, and what for, in a few words.
- "b_home": the one place of the list where people normally see it."""  # In one form with the props, he once put a fridge on a farm.
LIVES = cartoon.form(a_who={"type": "string", "maxLength": 80}, b_home=[p for p in PLACES if p not in (*INNER, "attic")])
LOOK_THERE = re.compile(r"^\W*(?:(?:but|so|now|then|and|here),? )*(?:look at|look closely at|see|watch|notice|imagine|picture)\b", re.I)  # The film shows it. The voice tells it.
POINTS = re.compile(r"^((?:(?:but|so|now|then|and),? )*)(?:look (?:closely )?at|see|watch|picture) ((?:the|a|an|this|that|your) [^,]{2,40}), (where|and (?:it|he|she|they)) (.+)$", re.I)
TORN = re.compile(r"\btears?(?! (?:\w+ )?(?:roll|fall|run|stream|drip|wash|come)s?\b)(?= (?:[\w']+ ){0,4}(?:to (?:pieces|shreds|bits)|apart|open|off|up|down)\b)", re.I)  # Nobody cries there.
MIXED = re.compile(r"\b(?:half|part)[- ](?:an? )?\w+\W+(?:and |with )?(?:half|part)[- ](?:an? )?\w+", re.I)
BACKDROP = {"mountain": ("snow-capped mountain", "mountain"), "church": ("church",), "castle": ("castle", "european castle"),
            "old town": ("house", "houses", "derelict house"), "ship deck": ("ship", "sailboat", "passenger ship"), "plane cabin": ("airplane",)}
FABLED = ["mountain", "castle", "church", "forest", "sea"]  # Where the old stories happen. He once put a griffin's egg in a car.
LIVED = cartoon.form(a_who={"type": "string", "maxLength": 80}, b_home=FABLED)
NEW = 5  # Things to look up and draw from scratch for one film, at most. Without a graphics card, one drawing takes some 10 minutes, so then it is 1.
PROPS = cartoon.form(a_things={"type": "array", "items": {"type": "array", "items": {"type": "string", "maxLength": 30}, "maxItems": 3}}, lines={"type": "array", "items": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 2}})
CHAIN = """You find out how something really works, before a film is made about it.
{notes}The film is about: {topic}
- "a_question": the one question about it that everybody has asked themselves. It begins with How or Why, and has at most 12 words. It is about a real thing that one can \
point at. If the film is about something that nobody can see, such as a lesson or an idea, take one real thing in it that does something strange.
- "b_steps": how it really goes, 5 to 8 short sentences in the right order: what is there at the beginning, what that does, what happens because of it, and so on, \
until the question is answered. Each names the thing or the part that does it, and says where it is and what then happens. In words that a child knows: say "a gas" or "a helper", never the name of a chemical. Only what you know for certain. \
Something that lives only in old stories, such as a dragon or a mermaid, works the way the stories tell it: "In the old stories, ..." Tell what they say it looks like, does and guards. That it does not exist is one step at most.
- "c_surprise": the one thing about it that most people do not know or have wrong.
- "d_moment": what you do with it at home or outside, and the strange or bad thing that then happens: "You ..., and ...", in the present tense, at most 14 words. \
It names the thing the film is about."""
SEASON = re.compile(r"^(?:the )?(?:summer|winter|spring|autumn|fall|morning|evening|night|day|week|month|year|century|town|village|city|street|music|dance|dancing|people)s?$", re.I)  # "In the summer" once put a red sun into a whole film.
NO_THING = re.compile(r"\b(?:dirt|ground|floor|sky|air|wall|world|place|land|nature|inside|outside|side|top|bottom|middle|surface|space|area|spot|way|dark|darkness|stor(?:y|ies)|tales?|legends?|myths?|times?|years?|things?)$", re.I)  # It is around the things, and no thing that lies there.
REFUTED = re.compile(r"\b(?:that|this|the) (?:(?:guess|idea|answer|story) )?(?:(?:is|was|'s) (?:just |totally |completely |all |quite )?(?:wrong|false|not (?:it|true|right))|(?:isn't|wasn't|cannot be|can't be) (?:it|true|right))\b|\bthat's (?:wrong|not (?:it|true|right))\b|^(?:nope|wrong|no)\b", re.I)
STORY = """You explain things so well that nobody stops watching. You talk to one person, like a funny friend who knows a secret. A film shows what you say, one picture for \
each line.

Write {count} lines, each on its own line, with one to three short spoken sentences of everyday words. It is one story and never a list of facts. These are its turns, in this order. \
A turn may take two lines:
{beats}

How you talk: each line follows from the one before, because of it or against it: But, So, Now, Because. If a line could be left out and nobody would miss it, leave it out. \
Give the parts a character, as if each were somebody with a job who wants something. When a part comes in, say its name and what it does. \
Every line names a thing that can be seen, and says what it does there. Tell what happens and never where to look: not "see the mountain" or "watch the thief climb", but "the thief climbs the mountain". Compare only two or three times in all, and only with a thing from home that really does the same: "like tape". Short sentences. Nothing about what we learn. Each line tells something new: never say again what another line said, also not in the end.

This is how you answered: {asked}
{example}

Now another one, with other things, other jokes and other comparisons. These are the steps, and nothing else is true:
{steps}
What most people do not know: {surprise}
The moment it begins with: {moment}

Only the {count} lines, each on its own line. The question is: {question}"""
RETELL = """You are telling a friend a true story. A film shows what you say, one picture for each line. This is the story, line by line:
{lines}

Tell it line by line in your own voice, as if you had just heard it and could not wait to pass it on. Your line 1 says what line 1 says, your line 2 what line 2 says, and so on. \
Each line follows from the one before, because of it or against it: But, So, Now, Because. Keep every name, number and thing of a line. Bring in nothing that is not in it: no other person, animal, \
thing, joke or reason. Everyday words and short sentences, at most {most} words in a line."""
NO = re.compile(r"\b(?:not|never|no|nobody|nothing|none|cannot|without|hardly)\b|n't\b", re.I)
LINK = """A short film answers: {question}
{lines}

Line {number} comes out of nowhere: "{say}"
"say": the same thing, but so that it follows from line {before}. It takes up something that was just said, and begins with But, So, Now, Because or And. Nothing new. \
One or two spoken sentences, 7 to 20 everyday words."""
LINKED = re.compile(r"(so|but|now|because|and|or|then|that|this|it|he|she|they|which|yeah|nope|well|until|suddenly|maybe|some say|you'd think|case closed)\b", re.I)
END = """A short film answers: {question}
{lines}

Only its last line is missing. "say": one spoken sentence of 8 to 18 everyday words that begins with "So". It goes back to the first moment in new words, and now that \
we know the answer it looks different, a little funny. Nothing new, no lesson and no goodbye. The film "{asked}" began with "{first}" and ended with "{last}" \
Yours is about other things."""
OPENING = """A short film answers: {question}
This is how it really goes:
{steps}

Its first line is missing. "say": a moment at home or on the way in which somebody meets this thing and is surprised, told to that person: "You ...". One sentence of 8 to 16 everyday words. \
Nothing dangerous, and explain nothing yet. Not this, because it is not true: "{wrong}\""""
OPENINGS = ["You have seen it a hundred times, and nobody ever told you why.", "You look at it, and then you look again.", "You walk right past it, and then you stop."]  # When he finds no true one.
SECRETS = ["But here's the thing: ", "And here's the twist: ", "And get this: "]  # How the surprise comes in.
ANSWERS = """A film asks: {question}
This is how it really goes, step by step:
{steps}

"say": the answer, in one spoken sentence of 8 to 16 everyday words with "because", taken from the steps."""
REASON = re.compile(r"\bbecause (?:of )?(.+)|\bthanks to (.+)|\bjust (?:by|when) (.+)", re.I)
TALES = stories.telling("a story, stories, a tale, tales, legends say it is told and true")
DENIED = re.compile(r"\b(?:never|cannot|not|no|nobody|nothing|none)\b|n't\b", re.I)
PACK = """This is what a short film says:
{lines}

- "a_shows": for each of the {count} lines the part or thing that it is about, 1 to 3 words of the line, never what that is only compared with.
- "d_title": at most 8 words, a question or a riddle. "e_post": one or two sentences to post with it, which say only what the film says. "f_hashtags": 3 to 5 words without #."""
TRUTH = """{notes}{before}Sentence: "{say}"
- "a_how": how this really goes, as an encyclopedia for children would say it, in one short sentence.
- "b_true": is the sentence true, too? yes if it says the same in other or simpler words, or something else that is also true. \
no if it says the opposite or something made up. A comparison ("like a slide"), a joke, or a thing that talks and wants something like a person is fine if what it stands for is true."""  # Asked for mistakes first, a small model finds some in everything.
FITS = """{notes}This is how it really goes, step by step:
{steps}

{before}Sentence: "{say}"
- "a_how": what really happens at that point, in one short sentence: which part does what, and where the thing goes.
- "b_true": yes if the sentence tells the same in other or simpler words, or fits with it. no if something in it goes the other way round, goes somewhere else, or is done by \
a part that does not do that. A comparison ("like a slide"), a joke, or a thing that talks and wants something like a person is fine if what it stands for is true."""  # Without the steps, it thinks of an oven when a line is about a fridge.
FLESH = re.compile(r"\b(bod(y|ies)|stomach|bell(y|ies)|tummy|gut|bowels?|intestines?|brains?|lungs?|hearts?|bloods?|veins?|nerves?|muscles?|bones?|skin|nose|noses|ears?|eyes?|eyeballs?|throat|tongue|mouth|teeth|tooth|liver|"
                   r"kidneys?|bladder|germs?|virus(es)?|bacteria|cells?|hormones?|adrenaline|breath|breathing|sleep|sleeping|hunger|hungry|digest\w*|hiccups?|sneez\w*|yawn\w*|cough\w*|sweat\w*)\b", re.I)
YOU = re.compile(r"\b(you|your)\b", re.I)


def meets(say):
    """Whether a line begins with the one who watches. "Electricity flows through the tube when you switch it on" is a fact with a "you" at its end."""
    you = YOU.search(say)
    return bool(you) and len(say[:you.start()].split()) < 5


ASIDE = re.compile(r",? (?:even though|although|even if|while) (.+?)[.!]?$", re.I)
COUNTED = re.compile(r"\d+|\b(?:hundred|thousand|[mb]illion|percent)", re.I)
NO_NUMBER = "No source gives this number. Say it without a number."
COVER = """These words are written big on the first picture of a short video that answers: {question}
It begins: {first}
Give them in two lines of 1 to 3 short words each, such as "NEVER" and "VACUUM IT", or "WHY RABBITS" and "HIDE BABIES". Use words of the question or the line."""
AS_SAID = set("and that is s how why what the a an do does did it its you your so of to in on for with can when they their".split())
HUMAN = re.compile(r"\b(you|people|person|m[ae]n|wom[ae]n|boys?|girls?|kids?|child(ren)?|teachers?|students?|class|friends?|family|mom|dad|doctors?|somebody|everyone)\b", re.I)
PERSON = re.compile("[\U0001f466-\U0001f487\U0001f600-\U0001f64f\U0001f90c-\U0001f91f\U0001f9d0-\U0001f9df\u261d\u2190-\u21ff\u2700-\u27bf]")


# What stands on the stage in 3D, and what else it is called. The names are those in stage/things.js.
SUBJECT = re.compile(r"\W*(?:(?:so|then|now|but|and|because|when|if) )*(?:the|your|an?|this|that) (?!heat\b)([\w-]+(?: [\w-]+)?)", re.I)  # Whom a line is about.
BUILT = json.loads((Path(__file__).with_name("stage") / "things.json").read_text(encoding="utf-8"))


ODD = {"toes": "toe", "leaves": "leaf", "knives": "knife", "teeth": "tooth", "axes": "axe", "mice": "mous", "loaves": "loaf", "wolves": "wolf"}


# "Lions and eagles don't lay eggs": who, how it is denied, and what. A pronoun says nothing by itself, and "the egg" is one that only this film knows.
DENIAL = re.compile(r"(?:^|\b(?:because|since|that|but|so|if|when|while|although|though|and yet)\b|[,;:])\s*((?:[\w'-]+ ){0,4}?[\w'-]+) (don't|do not|doesn't|does not|can't|cannot|can not|never) ([^,.;:!?]+)", re.I)
NOBODY = re.compile(r"^(?:the|your|my|its|his|her|our|their) |\b(i|you|he|she|it|we|they|this|that|these|those|there|who|which|what|nobody|everyone|everybody|people|one|some|most|many)\b", re.I)
NOT_SO = re.compile(r",? (?:and )?(?:not|instead of|rather than)\b (?!only|just)[^,.;!?]*", re.I)  # The part of a line that says what something is not.


def mixed_up(say, steps):
    """The fact, if a line denies it of the wrong thing. "A corn with a tiny crack never pops" became "the crack never pops", and no crack ever does."""
    for step in steps.splitlines():
        step = step.lstrip("- ")
        for who, what in re.findall(r"^((?:[\w'-]+ ){1,12}?)(?:don't|do not|doesn't|does not|can't|cannot|can not|never) ([^,.;:!?]+)", step, re.I):
            main, *more = re.split(r"\b(?:with|without|that|which|who|of|in|on)\b", who, maxsplit=1)
            main, more = stories.telling(main), stories.telling(" ".join(more))
            for said, _, does in DENIAL.findall(say):
                if main and stories.telling(said) & more and not stories.telling(said) & main and stories.telling(does.split(" because ")[0]) & stories.telling(what):
                    return step
    return ""


def denials(say):
    """The plain questions behind what a line denies: "Do lions lay eggs?", "Do eagles lay eggs?". Yes to one of them, and the line is wrong."""
    asked = []
    for who, how, what in DENIAL.findall(say):
        who = re.sub(r"^(?:.* )?(?:and yet|because|since|that|but|so|if|when|while|although|though|now|then|also) ", "", who.strip(), flags=re.I)
        if NOBODY.search(who):
            continue
        for name in re.split(r" (?:and|or) ", who):
            lone = "does" in how.lower() or bool(re.match(r"(?:a|an) ", name, re.I))
            asked.append(f"{'Can' if 'can' in how.lower() else 'Does' if lone else 'Do'} {name.lower()} {'ever ' if how.lower() == 'never' else ''}{what.strip()}?")
    return asked[:4]


def unpointed(say):
    """A line that tells what happens instead of where to look: "Now see the peak, where a griffin builds a nest" is "Now, at the peak, a griffin builds a nest"."""
    if not (m := POINTS.match(say)):
        return say
    link, thing, rest = m[1].strip(" ,"), m[2], m[4]
    if m[3].lower().startswith("where"):
        return f"{link}, at {thing}, {rest}" if link else f"At {thing}, {rest}"
    line = f"{thing} {rest}"
    return f"{link} {line}" if link else line[:1].upper() + line[1:]


def takes_back(question, say):
    """Whether a sentence denies what the film sets out to explain. "How do dragons fly?", and then: "So they cannot fly." """
    if DENIED.search(question) or say.rstrip().endswith("?") or not re.match(r"\W*(?:so |but )?(?:how|why) (?:do|does|did|can|could)\b", question, re.I):
        return False
    asked, said = stories.telling(question), stories.telling(DENIED.sub(" ", say))
    does = re.search(r"\b(?:can ?not|can't|never|(?:do|does|did)(?: not|n't)) (?:really |ever |actually )?(\w+)", say, re.I)
    return bool(does) and (does[1].lower() in shorts.bare(question).split() or bool(stories.telling(does[1]) & asked)) and said <= asked


def one(word):
    """A word as it is looked up, the same for one and many. Cut down any further, "see" was a seed and "tired" a tire, and both stood in a film about numbers."""
    if word in ODD:
        return ODD[word]
    if len(word) > 3 and word[-1] == "s" and word[-2] not in "su":
        word = word[:-2] if re.search(r"(?:[sxz]|[cs]h|to)es$", word) else word[:-1]
    word = word[:-1] if len(word) > 3 and re.search(r"(?:[sxz]|[cs]h|to|i)e$", word) else word  # Only as far as one horse and two horses need it: without its e, a cane was a can and a pine a pin.
    return word[:-1] + "i" if len(word) > 3 and word[-1] == "y" else word


# Words that mean something else more often than the thing: "plugs up your nose", "your head", "never mind", "you water your plant".
LOOSE = {"plug", "mind", "head", "wind", "present", "page", "letter", "bill", "cotton", "balance", "plant", "cell", "trap", "liquid", "sole", "scale", "blade", "hub", "wing", "wave",
         "stem", "root", "screen", "chemical", "glass", "network", "outlet", "drop", "library", "nerve", "medicine", "mail", "beam"}
CALLED = {tuple(one(w) for w in shorts.bare(call).split()): name for name, others in BUILT.items() for call in (*(o for o in others.split("; ") if o and o not in LOOSE), name)}
CALLED |= {("plant",): "potted plant", ("houseplant",): "potted plant"}
PASSING = {"leg", "arm", "human head", "shoulder", "shoulders", "thread", "spool", "hand", "palm", "finger", "index finger", "knee", "elbow", "mouth", "lips", "hair", "hairs", "plastic", "tile", "string", "spark", "ash", "steel", "foot", "iron", "swing", "gut", "nerve", "shades", "nose", "ear", "star", "table", "desk", "stairs", "bowl", "spoon", "fence", "mask", "towel", "bag", "puddle", "stomach", "helmet", "sink", "belly", "gene", "genes", "cap", "coat", "speaker", "die", "paint", "brush", "savings", "checkout", "shell", "straw", "arrow", "arrows", "grave", "boot", "painting", "sweets", "puzzle", "treasure", "stew", "pasta", "banner", "dress", "mole", "robin", "canary", "cricket", "ogre", "manta", "plate", "dashboard", "rover", "wreck", "lander", "reef", "skin", "throat", "joint", "joints", "drill", "drills", "root", "virus", "nails", "hook", "matches", "belt", "buttons", "stool", "shorts", "pen"}  # Words that mostly mean something else, or that lines only name in passing.
# What was painted by stage/wild_things.js and has no solid shape.
PAINTED = json.loads((Path(__file__).with_name("stage") / "painted.json").read_text(encoding="utf-8"))
CALLED = {**{tuple(one(w) for w in shorts.bare(call).split()): name for name in PAINTED for call in (*filter(None, json.loads((realistic.READY / "also.json").read_text(encoding="utf-8")).get(name, "").split("; ")), name) if call not in PASSING}, **CALLED, **{tuple(one(w) for w in shorts.bare(name).split()): name for name in PAINTED if name not in PASSING}}  # "Pillow" once brought a bed.
# What counts only if a line names nothing else, and only as "a swing" or "the big puddle".
MERELY = {one(call): name for name in [*PAINTED, *BUILT] for call in (*(json.loads((realistic.READY / "also.json").read_text(encoding="utf-8")).get(name, "") if name in PAINTED else BUILT[name]).split("; "), name)
          if call in {"swing", "slide", "stairs", "sink", "puddle", "helmet", "mask", "towel", "bag", "desk", "table", "bowl", "spoon", "fence", "shell", "arrow", "grave", "treasure", "plate", "belt", "hook", "coat", "boot", "painting", "puzzle", "speaker", "stew", "pasta", "dress", "pen", "drill", "virus", "star", "brush", "cap", "paint", "string", "wallpaper", "outlet", "ceiling"}} | {"slide": "playground slide"}
# The animals of stage/wild_rare.js: most of them have no emoji that would tell what they are.
WILD = {*json.loads((Path(__file__).with_name("stage") / "wild_eyes.json").read_text(encoding="utf-8"))}  # All that were painted.
RARE = {name.replace("_", " ") for name in re.findall(r"^    (\w+)\(\) \{", (Path(__file__).with_name("stage") / "wild_rare.js").read_text(encoding="utf-8"), re.M)} | {"alien", "capybara", "caterpillar", "dinosaur", "goldfish", "ox", "pigeon", "squirrel"}
CALLED |= {tuple(one(w) for w in shorts.bare(call).split()): name for name in RARE for call in (*filter(None, json.loads((realistic.READY / "also.json").read_text(encoding="utf-8")).get(name, "").split("; ")), name) if call not in PASSING}
# What is like one of the others: a tarantula is shown as a spider. By their own names those are found as emojis.
CALLED |= {tuple(one(w) for w in shorts.bare(call).split()): name for name in {n.replace("_", " ") for n in WILD} - RARE for call in json.loads((realistic.READY / "also.json").read_text(encoding="utf-8")).get(name, "").split("; ")
           if call and call not in {*PASSING, "beast", "creature", "ram", "ewe", "puffer", "undead", "dragon face", "unicorn face", "lamb", "doe"} and tuple(one(w) for w in shorts.bare(call).split()) not in CALLED}
NO_ANIMAL = re.compile(r"(?<=\bin )hives\b|\b(?:python(?= (?:programs?|code|scripts?|library|developers?)\b)|bugs?(?= in (?:the|your|a|this|my) (?:code|programs?|software|games?|apps?|system)\b)|(?:bulls?|bears?)(?= markets?\b)|stag(?= (?:party|night|do)\b)|falcon(?= (?:rockets?|heavy|nine|9)\b)|raptors?(?= engines?\b))|(?<=\bdrive a )jaguar\b|(?<=\bdrives a )jaguar\b|(?<=\braise a )toast\b|(?<=\braises a )toast\b|(?<=\bmake a )toast\b|\broof(?= of (?:your|the|his|her|my) mouths?\b)|(?:(?<=\bin )|(?<=\bin a )|(?<=\bin the )|(?<=\bin an old )|(?<=\bin their )|(?<=\binto )|(?<=\binto a )|(?<=\binto the )|(?<=\binto an old )|(?<=\binto their )|(?<=\binside )|(?<=\binside a )|(?<=\binside the )|(?<=\binside an old )|(?<=\binside their )|(?<=\bto )|(?<=\bto a )|(?<=\bto the )|(?<=\bto an old )|(?<=\bto their )|(?<=\bat )|(?<=\bat a )|(?<=\bat the )|(?<=\bat an old )|(?<=\bat their ))(?:church|cathedral|chapel)\b|\b(?:fairy(?= ?tales?\b)|fairy(?= (?:lights?|floss|dust)\b)|flea(?= markets?\b)|witch(?= hunts?\b)|crow(?:'?s)?(?= (?:feet|bars?|nest)\b)|wasp(?= waists?\b)|troll(?= (?:posts?|comments?|accounts?)\b)|(?<!the )(?<!of )leaves(?= (?:the|an?|your?|its?|them|us|me|him|her|home|for|behind|no|only|nothing|marks?|early|late|without)\b)|ice(?= (?:age|hockey)\b)|sugar(?= (?:crash|rush|levels?)\b)|steam(?= engines?\b)|(?<!your )(?<!bleeding )gums|smok(?:es?|ed|ing)(?= (?:an?|cigarettes?|cigars?|too|every|for)\b)|sticks?(?= (?:to|out|up|together|around|in|on)\b)|cranes?(?= (?:fl(?:y|ies|ew)|stands? on|dances?|migrates?|nests?|(?:your|his|her|my|their) neck)\b)|(?<=\byour )temples?|stocking(?= (?:the|up)\b)|tires?(?= (?:of|out|you|us|them|me|him|her)\b)|logs?(?= (?:in|into|on|out|off)\b)|hail(?= (?:a|the|another) (?:cab|taxi)\b)|head (?=chef|teacher|coach|nurse|start|count|waiter|guard)|arms race|(?<=\btable )legs?\b|(?<=\bchair )legs?\b|(?<=\bwooden )legs?\b|(?<=\bpeg )legs?\b|(?:legs?|arms?|head)(?= of (?:the|a|an|my|our|this)\b))", re.I)  # No fairy is in a fairy tale.
SWUNG = re.compile(r"\b(?:swings?|swinging|swung|baseball|batters?|home runs?|(?:hits?|hitting) (?:the|a) ball|(?:grabs?|picks? up|holds?|raises?) (?:the|a|his|her|your) bat)\b", re.I)  # Then a bat is no animal.
DOES = {one(w) for w in "watch saw pick lock drum rock cooking fire key bowling ship box shower toast steer book ring bat house switch nest sneeze yawn snore burp fan dream kiss stick home trap hip curl".split()}  # "You watch" is no wristwatch.
ACTING = {word: {".", *after.split()} for word, after in {"leaves": "a an the at for from you your him her them us it its no some spots marks traces stains behind home town early late without on to with only nothing every", "jams": "and when again up the",
                                                            "sticks": "to out together up in and around with like when"}.items()}  # Words that are a thing or a deed, and what follows the deed.
BEFORE = set("a an the your his her its my our their this that these those one two three no every each another old new big small tiny little heavy of".split())

# Parts of the body that lines mostly name in passing ("dust tickles your nose"). Where one of them does something itself, it is what the line is about: "your nose runs".
LIMBS = {one(w): name for name, words in {"ear": "ear", "nose": "nose nostril", "skin": "skin", "foot": "foot feet toe", "stomach": "stomach belly tummy gut", "throat": "throat", "hand": "hand palm", "finger": "finger", "knee": "knee", "elbow": "elbow", "shoulder": "shoulder",
                                         "mouth": "mouth lip", "hair": "hair", "leg": "leg", "arm": "arm", "human head": "head"}.items() for w in words.split()}
INTO = {"into", "to", "toward", "towards", "down", "through", "up", "reach", "reaches", "leave", "leaves", "from"}  # "Gravity pulls the blood into your legs" is about the legs as well.
LINKS = set("so then and but when because if that why do does did is are was were how now first once while until as since still even or what where".split())


# What state a thing is in, where a line says it after the name: "your plate is empty". It had a plate like any other. The first group is the name.
IS = r"(?:is|are|was|were|stays?|stands?|looks?|gets?|goes|went|feels?|feel|turns?)(?: (?:now|already|almost|still|wide|all|so|very|completely|slightly))*"
STATES = [(name, re.compile(rf"\b{words}\b")) for name, words in {
    "empty plate": rf"(plates?) {IS} (?:empty|clean)", "empty glass": rf"(glass|cup|bottle) {IS} empty", "dirty dishes": r"(dishes) (?:pile|stack)s? up",
    "open door": rf"(doors?) (?:{IS} open|opens?|opened|swings open|flies open|creaks open)", "open window": rf"(windows?) (?:{IS} open|opens?|opened)", "open refrigerator": rf"(fridge|refrigerator)(?: door)? (?:{IS} open|opens?)",
    "full moon": rf"(moon) {IS} full", "flat tire": rf"(tires?|tyres?) {IS} flat", "cracked screen": rf"(screen)(?: of your phone)? (?:{IS} )?(?:cracks|cracked|shatters|shattered|broken|breaks)",
    "messy hair": r"(hair) (?:is|looks) (?:a mess|messy|tangled|wild)|(hair) (?:sticks|stands) out", "chapped lips": rf"(lips) (?:{IS} (?:dry|cracked|chapped)|crack|dry out)", "wilted flower": rf"(flowers?|roses?|tulips?) (?:wilts?|wilted|droops?|dies|die|{IS} dead)",
    "burnt toast": rf"(toast) (?:burns|burned|{IS} (?:burnt|burned|black))", "spilled coffee": r"(?:spill|spills|spilled|spilt) (?:\w+ ){0,2}(coffee|tea)", "spilled milk": r"(?:spill|spills|spilled|spilt) (?:\w+ ){0,2}(milk)",
    "broken glass": r"(?:the|a|your) (glass) (?:breaks|shatters|shattered|broke)", "icy road": r"(?:slip|slips|slipped|slide|slides|walk|walks|fall|falls) on (?:the |some )?(ice)", "fried egg": r"(?:fry|fries|fried|frying) (?:an |the |your |some |two )?(eggs?)", "boiled egg": r"(?:boil|boils|boiled|boiling) (?:an |the |your |some |two )?(eggs?)", "bottle message": r"(?:message|letter|note) in a (bottle)", "sliced onion": r"(?:slice|slices|sliced|chop|chops|chopped|dice|dices) (?:an |the |your |some )?(onions?)",
    "foot sole": r"\b(soles?|bottoms?) of (?:your|his|her|their|the|my) (?:foot|feet)\b", "volcano crater": r"\b(crater) of (?:a|the|this) volcano\b", "wet hair": r"\b(?:your|his|her|their|my|the) (hair) (?:is|gets|stays|was|got) (?:still |all |soaking )?wet\b", "salmon fillet": r"\b(?:eat|eats|ate|eating|cook|cooks|cooked|fry|fries|grill|grills|order|orders|smoked|grilled|raw|slice of|piece of) (?:some |the |your |a |fresh |raw )*(salmon|trout|cod)\b", "acorn": r"\bsquirrels?\b[^.!?]*\b(nuts?)\b", "sports car": r"\bdrives? a (jaguar)\b",
    "empty wallet": r"(?:your|his|her|the|their|my) (wallet|pockets|purse) (?:is|are|was|were|gets?|stays?) empty", "teardrop": r"(?:a|the|your|his|her|their|those|salty) (tears?) (?:\w+ )?(?:roll|rolls|fall|falls|run|runs|stream|streams|drip|drips|wash|washes|come|comes)", "olive oil": r"(?:cook|cooks|cooked|fry|fries|fried) (?:\w+ ){0,3}(?:in|with) (?:hot |some |the )?(oil)", "megaphone": r"(?:sound|sounds|sounded|raise|raises|raised) the (alarm)", "cheese wheel": r"(?:press|presses|pressed|shape|shapes|shaped) (?:\w+ ){0,3}into (?:\w+ )?(wheels?)"}.items()]


# Places and people in whose name a thing stands, and nobody means the thing: "next door" is no door, and whoever is "in the house" does not see it from the garden.
PASSED_BY = re.compile(r"\bnext[- ]door\b|\block(?= ?keepers?\b)|\bpaper's\b|\b(?:in|into|inside|around|through) (?:the|your|my|his|her|their|our|this) (?:house|home)\b|\b(?:at|to) (?:your|my|his|her|their|our) (?:house|home)\b", re.I)


def standing(text):
    """[(from, to, thing)]: everything in a text that stands on the stage, in the order in which it is said. A longer name goes before a shorter one."""
    whole = shorts.bare(PASSED_BY.sub(lambda m: " ".join(["old"] * len(re.split(r"[\s-]", m[0]))), NO_ANIMAL.sub("old", TORN.sub("rips", text)))).split()
    row, found = [one(w) for w in whole], []
    for n, word in enumerate(whole):  # "The train leaves at noon" has no leaves, "the lock jams" no jam, and "the pan sticks" no branch.
        if n and word in ACTING and whole[n - 1] not in BEFORE and (whole[n + 1:n + 2] or ["."])[0] in ACTING[word]:
            row[n] = ""
    for size in (3, 2, 1):
        for n in range(len(row) - size + 1):
            said = tuple(row[n:n + size])
            if said not in CALLED or any(n < b and a < n + size for a, b, _ in found) or size == 1 and (whole[n] == "glass" or whole[n] == "can" and (whole[n - 1 if n else 0] not in BEFORE or whole[n - 1] in ("that", "this", "these", "those", "one", "no")) or len(row) > 2 and (
                    row[n] in DOES and whole[n - 1 if n else 0] not in BEFORE or n and (whole[n - 1] in ("you", "they", "we") or whole[n - 1] in ("he", "she", "it") and whole[n].endswith("s")) and (n < 2 or whole[n - 2] not in ("give", "gives", "gave", "gets", "got", "brings", "hands", "shows")))):
                continue
            found.append((n, n + size, "baseball bat" if CALLED[said] == "bat" and SWUNG.search(text) else CALLED[said]))
    said = " ".join(whole)
    for name, words in STATES:
        if m := words.search(said):
            n = said[:m.start(next(g for g in range(1, words.groups + 1) if m[g]))].count(" ")
            found = [f for f in found if not f[0] <= n < f[1] and not (name == "cracked screen" and f[2] == "mobile phone")]; found.insert(0, (n, n + 1, name))
    for n, word in enumerate(row):
        if word in LIMBS and n and whole[n - 1] in (("your", "his", "her", "my", "our") if word in ("leg", "arm", "head") else ("your", "the", "his", "her", "my", "our", "their", "its", "a", "an", "each", "every", "both")) and (n == 1 or whole[n - 2] in LINKS) and whole[n + 1:n + 2] not in ([], ["of"]) and not any(a <= n + 1 and n < b for a, b, _ in found if a <= n or whole[n + 1][-1] != "s"):  # "Your mouth waters", but not "the hand cream".
            found.append((n, n + 1, LIMBS[word]))
    found += [(n, n + 1, LIMBS[word]) for n, word in enumerate(row) if word in LIMBS and n > 1 and whole[n - 1] in ("your", "his", "her", "my", "our") and whole[n - 2] in INTO
              and not any(a <= n + 1 and n < b for a, b, _ in found)]
    if not found:  # "It dries out your nose" names nothing else that can be seen.
        found = [(n, n + 1, LIMBS[word]) for n, word in enumerate(row) if LIMBS.get(word) in ("nose", "throat", "mouth", "stomach") and n and whole[n - 1] == "your"][:1]
    if not found:  # "You sit on a swing" names nothing else either.
        found = [(n, n + 1, MERELY[word]) for n, word in enumerate(row) if word in MERELY and n and (whole[n - 1] in BEFORE or n > 1 and whole[n - 2] in BEFORE and whole[n - 1] not in MERELY) and whole[n - 1] not in ("that", "no") and not (word in ("slide", "swing") and whole[n - 1][-1:] == "s") and (whole[n + 1:n + 2] or ["."])[0] not in ("of", "into", "out")][:1]
    return found


def built(text):
    """The thing on the stage that a text names, the longest name first, or "". Of two that stand together it is the second: a griffin egg is an egg."""
    found = standing(text)
    if not found:
        return ""
    at, to, name = found[0]
    while after := next(((b, thing) for a, b, thing in found if a == to), None):
        to, name = after
    return name


def says(say, name):
    """Whether a line names a thing. The last word of its name counts: "hot gas" is no hot dog."""
    words = [w for w in name.split() if w not in ("face", "sign", "symbol")]
    return bool(words) and one(shorts.bare(words[-1])) in {one(w) for w in shorts.bare(say).split()}


def headed(spans):
    """{"ostrich": "egg"} for "ostrich eggs": of two things without a word between them, the second one is meant. Not if it is named by itself as well."""
    pairs = {a[2]: b[2] for a, b in zip(spans, spans[1:]) if a[1] == b[0] and a[2] != b[2]}
    return {a: b for a, b in pairs.items() if sum(q[2] == a for q in spans) == 1}


SAYING = re.compile(r"\b(?:(?:in|of) the (?:whole |entire )?world|on earth|(?:by|at) heart|a piece of cake|on the other hand|smell(?:s|ed)? (?:your|his|her|their|the) breath|keeps? an eye (?:on|out)|in the blink of an eye|(?:a|one) ton of)\b", re.I)


def unseen(say, names, topic=()):
    """Which of these things a line names although they are not in its picture. topic: headed() of the question of the film."""
    gone = set()
    for name in filter(None, names):
        word = re.escape(one(shorts.bare(name).split()[-1]))
        if re.search(rf"\b{word}(?:e?s)? (?:is|was|are|were) (?:missing|gone|not there|nowhere)\b|\b(?:has|have|had|is|are|was|were|got|with|need|needs) no (?:\w+ )?{word}(?:e?s)?\b", say, re.I) or word == "tooth" and re.search(r"\bno teeth\b", say, re.I):  # "Only the griffin was missing." "It has no claws."
            gone.add(name)
        elif name in topic and re.search(rf"\b{word} {re.escape(one(topic[name].split()[-1]))}", say, re.I) and len(re.findall(rf"\b{word}(?:e?s)?\b", say, re.I)) == 1:
            gone.add(name)  # In a film about a griffin egg, the egg is seen. The griffin has its own picture, when the film tells about it.
    return gone


def at_place(say, name):
    """Whether a line names a thing only as the place where something is: "dug from the mountains"."""
    word = re.escape(one(shorts.bare(name).split()[-1]))
    return re.search(rf"\b(?:from|in|into|on|onto|at|near|under|over|behind|among|between|through|across) (?:the |a |an |some |old |high |deep |big )*{word}(?:e?s)?\b", say, re.I)


def whose(say, thing, verb):
    """Whether what a line tells happens to this thing, and not to another one: "the nest is huge and the egg is heavy enough to roll" rolls no nest."""
    if not (hit := re.search(verb, say, re.I)):
        return True
    at, there = len(shorts.bare(say[:hit.start()]).split()), standing(say)
    before = max((q for q in there if q[1] <= at), default=None)
    return not before or before[2] == thing or thing not in {q[2] for q in there}


# What his own drawing may do to an animal when the line itself does not say it. He once let a pig float away and vanish from her trial.
CALM = ("rolls", "falls", "shakes", "spins", "slides", "goes in", "comes out")


def alive(thing):
    """Whether it is an animal or a creature of the old stories."""
    emoji = art.by_name(thing) if thing else ""
    return bool(thing and (thing in RARE or LEGEND.search(thing) or emoji and ord(emoji[0]) in art.ANIMALS and not built(thing)))


def beast(thing):
    """Whether it is an animal, a solid one too."""
    return bool(thing) and (alive(thing) or thing in WILD or thing in ("octopus", "snail", "spider"))


# The parts of a body that are drawn as those of a person. "Its tongue hangs out", said of an opossum, showed the tongue of a man, and "its trunk" a tree.
OF_ONE = {"sticking tongue", "ear", "eye", "nose", "tooth", "mouth", "foot", "hand", "finger", "knee", "elbow", "skin", "hair", "throat", "stomach", "human head", "leg", "arm", "jaw bone", "toes", "foot sole", "cat paw", "cat whiskers", "deciduous tree", "seashell"}
GOES = {act: re.compile(rf"\b(?:{words})\b", re.I) for act, words in {
    "falls": "drops? dead|plays? dead|faints?|collapses?|falls? (?:over|down)|tips? over|passes out", "jumps": "jumps?|leaps?|hops?|pounces?|springs?", "runs": "runs?|walks?|crawls?|sneaks?|races?|hurries|flees?|escapes?|chases?|charges?|marches",
    "shakes": "twitch(?:es)?|shivers?|trembles?|shakes?|wags?|wiggles?|sniffs?", "grows": "swells?(?: up)?|puffs? (?:itself )?up|blows? itself up"}.items()}


def moves(say):
    """How an animal moves in a line, or ""."""
    return min(((m.start(), act) for act, look in GOES.items() if (m := look.search(say)) and not storyboard.NOT.search(re.split(r"[.,;:?!]", say[:m.start()])[-1])), default=(0, ""))[1]


def its(say, star, own):
    """(the animal, what else is seen) of a line about an animal: the one that it names, or the star of the film for "it" and "its". None for a line about something else or about people."""
    named = [n for n in own if beast(n)]
    if beast(star) and re.match(r"(?:(?:so|then|now|but|and|because|when|if|sometimes),? )*its?\b", say, re.I):  # "It cannot win a fight against a coyote."
        named = [star, *(n for n in named if n != star)]
    mine = (art.by_name(star) or "") if star else ""
    others = [e for e in art.subjects(say) if e[:1] != mine[:1]]
    if mine and not named and not others and any(e[:1] == mine[:1] for e in art.subjects(say)):  # A lion or an elephant is found by its emoji.
        named = [star]
    who = named[0] if named else star if re.search(r"\b(?:it|its)\b", say, re.I) and beast(star) and not others else ""
    if not who or re.search(r"\b(?:you|your|we|our|he|she|his|her|i|my|people|somebody|someone|everyone|m[ae]n|wom[ae]n|farmers?|scientists?|hunters?)\b", say, re.I):
        return None
    rest = [n for n in own if n != who and not (n in OF_ONE and re.search(r"\b(?:its|their|has|have)\b", say, re.I) or at_place(say, n))]
    if not rest and star != who and beast(star) and re.search(r"\w (?:it|at it|on it)\b", say, re.I):  # "The coyote sniffs it."
        rest = [star]
    return who, rest[0] if rest else ""


# An opossum that played dead stood there for the whole film. Who falls over stays down until it gets up again.
DOWN = re.compile(r"\b(?:(?:drop(?:s|ped)?|play(?:s|ed|ing)?) (?:dead|possum)|f[ae]lls? (?:over|down)|faint(?:s|ed)?|collapse[sd]?|(?:keels|tips) over|pass(?:es|ed) out|(?:is|was|lies|lay) (?:already )?dead|(?:lies|lay) (?:still|there|down|on its (?:back|side)))\b", re.I)
RISEN = re.compile(r"\b(?:gets?|got|stands?|stood|jumps?|wakes?|woke) (?:back )?up\b|\b(?:walks?|runs?|ran) (?:away|off|on|home)\b", re.I)
ALWAYS = re.compile(r"(?:it|they) (?:is|are|has|have|can|cannot|can't|does not|doesn't|do not|don't) (?!choose|move|breathe|blink|wake|react)", re.I)  # "It is slow, and it has small teeth" tells what it is like on any other day.


def lying(say, star, down):
    """(which animal lies on the ground in a line: {name: [how, at which word]}, how is "falls", "lies" or "rises", and which one still does afterwards). down: who did before."""
    def who(until):
        found = [q[2] for q in standing(say[:until]) if beast(q[2])]
        near = re.split(r"[.,;:?!]", say[:until])[-1]
        return "" if re.search(r"\b(?:you|we|people|he|she|i)\b", near, re.I) or storyboard.NOT.search(near) else star if re.match(r"(?: and| then| so| but)* it\b", near, re.I) else found[-1] if found else star
    seen, left = {name: ["lies", ""] for name in down}, set(down)
    for m in sorted([*DOWN.finditer(say), *RISEN.finditer(say)], key=lambda m: m.start()):
        name, up = who(m.start()), bool(RISEN.fullmatch(m[0]))
        if not beast(name) or up and name not in left:
            continue
        seen[name] = ["rises" if up else "lies" if name in left or re.search(r"dead$|^(?:lies|lay)", m[0], re.I) and not re.search("drop", m[0], re.I) else "falls", m[0].split()[0].lower()]
        (left.discard if up else left.add)(name)
    return {} if ALWAYS.match(say) and not DOWN.search(say) else seen, left


# The young of an animal look like it and are smaller. A piglet drawn from what he found online looked like a dog.
YOUNG = {"piglet": "pig", "kitten": "cat", "puppy": "dog", "calf": "cow", "lamb": "sheep", "foal": "horse", "cub": "bear", "duckling": "duck", "fawn": "deer"}
COUNTS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "several": 4, "dozen": 10, "many": 6, "hundred": 10, "thousand": 10, "million": 10}
MOST = 10  # More of them nobody counts.


def young(name):
    """The grown animal of a young one, or ""."""
    return YOUNG.get("puppy" if name == "puppies" else "calf" if name == "calves" else one(name), "")


def many(say, thing):
    """How many of a thing a line tells of: 6 for "her six piglets", 10 for "twenty thousand big birds" about an emu, and 0 if it does not say."""
    row, name = shorts.bare(say).split(), one(shorts.bare(thing).split()[-1]) if thing else ""
    for n, word in enumerate(row):
        if one(word) != name and not (word in ("birds", "animals") and (name in ("emu", "ostrich") or alive(thing))) or not word.endswith(("s", "ies", "ves")):
            continue
        for back in range(n - 1, max(-1, n - 5), -1):
            if row[back] in ("a", "an", "the", "and", "in", "kinds", "miles", "years", "is", "was", "are", "were"):
                break
            count = COUNTS.get(row[back]) or COUNTS.get(row[back].rstrip("s")) or (int(row[back]) if row[back].isdecimal() and len(row[back]) < 4 else 0)
            if count > 1:
                return min(count, MOST)
    return 0


def role(say):
    """Who does what a line tells, if it names somebody: "She got a judge". A line that talks to "you" shows you, unless you are the king in it."""
    if re.search(r"\byour (?:\w+ )?neighbou?r\b", say, re.I):
        return "friend"
    found = sorted((m.start(), -len(m[0]), who) for who, words in ROLES.items() if (m := words.search(say)))
    if re.search(r"\byou\b", say, re.I) and not (found and re.search(r"\byou(?: are|'re| were)$", say[:found[0][0]].rstrip(), re.I)):
        return ""
    return found[0][2] if found else ""


# Many people in one line. A story about a dancing town had a red sun in every picture, because he only knew how to show a thing.
CROWD = re.compile(r"\b(?:(?:dozens|hundreds|thousands|crowds?) of (?:people|others|men|women)|(?:many|more|some|the|all|other|\d+|two|three|four|five|ten|twenty) (?:\w+ )?(?:people|visitors|guests|villagers|passengers|neighbou?rs|dancers)|(?<!almost )(?:everybody|everyone)(?! else)|the crowd|a crowd|"
                   r"(?:the|a|that|this)(?: whole)? (?:town|village|city)(?= (?:\w+ed|start|began|went|ran|got|had|built|was|could|did)\b)|whole (?:town|village|city))\b", re.I)
HOSTS = re.compile(r"\b(hundreds|thousands|whole|\d{2,}|everybody|everyone|dozens|crowds?)\b", re.I)
OPINION = re.compile(r"\b(people|everybody|everyone|many|some|others) (?:\w+ )?(think|thought|say|said|believed?|called|know|knew|guess)\b", re.I)
# What people do in a line, from its own words.
DEEDS = {"dances": r"\bdanc(?:es?|ed|ing)\b", "falls": r"\b(?:fell|falls?|falling) (?:down|over)\b|\bcollaps", "runs": r"\b(?:ran|runs?|running|fled|flee|chased?)\b", "cheers": r"\bcheer|\bcelebrat|\bclapp", "sleeps": r"\b(?:slept|sleeps?|asleep|sleeping)\b",
         "digs": r"\b(?:dug|digs?|digging)\b", "pushes": r"\bpush", "pulls": r"\bpull", "laughs": r"\blaugh", "climbs": r"\bclimb", "walks": r"\b(?:walk|march)(?:s|es|ed|ing)?\b", "knocks": r"\b(?:musicians?|drumm|(?:played|playing) music|a band)\b"}
PASSERS = ["friend", "farmer", "mom", "worker", "grandpa", "cook", "dad", "grandma", "kid"]


def deed(say):
    """What the people of a line do, or "" if it does not say."""
    say = re.sub(r"\b(?:birds?|animals?|dogs?|horses?|it|that|which) \w+", " ", say, flags=re.I)  # The birds walk there, not the farmer.
    found = sorted((m.start(), act) for act, words in DEEDS.items() if (m := re.search(words, say, re.I)))
    return found[0][1] if found else ""


# What a body does by itself. Most of what happens to "you" is this, and nobody saw it: people stood beside a picture of a nose.
WHO_DOES = r"\b(?:you|we|they|he|she|i|people|everyone|everybody|and|to|who|mom|dad|kids?|boys?|girls?|m[ae]n|wom[ae]n)(?: (?!can't|cannot|never|don't|not)\w+)?"
TICS = {"sneezes": r"\bsneez|\bachoo", "coughs": r"\bcough", "yawns": r"\byawn", "shivers": r"\bshiver|\btrembl|\bteeth (?:\w+ )?(?:to )?chatter", "scratches": r"\bscratch(?:es|ed|ing)? (?:your|his|her|their|at|an?|that|it)\b|\bitch",
        "sweats": r"\bsweat(?:s|ed|ing|y)?\b", "is dizzy": r"\bdizz|\broom (?:\w+ )?(?:to )?spin|\blight-?\s?headed", "blushes": r"\bblush|\b(?:cheeks|face) (?:\w+ )?(?:turn|go|get|went|burn)\w* (?:\w+ )?(?:red|hot)\b", "hiccups": r"\bhicc(?:up|ough)",
        "bites nails": r"\b(?:bit(?:e|es|ing)|chew\w*) (?:on )?(?:(?:your|his|her|their) )?(?:finger)?nails", "holds the belly": r"\b(?:stomach|belly|tummy|gut|womb|uterus)\b[^.,]{0,20}\b(?:hurt|ache|aching|cramp|growl|rumbl|grumbl|knot)|\b(?:stomach|belly|tummy|period|menstrual) ?(?:ache|cramp|pain)",
        "feels sick": r"\bvomit|\bthr(?:ow|ew|owing)s? up\b|\bnause|\bfe(?:el|els|lt|eling) (?:sick|queasy)\b|\b(?:sea|car|motion )sick", "has to go": r"\b(?:need|has|have|had|got|want)(?:s|ed)? to (?:pee|poop|wee|go to the (?:toilet|bathroom))\b|\bhold(?:ing)? (?:in )?your (?:pee|bladder|urine)\b|\bfull bladder\b|\bbladder is full\b",
        "stretches": r"\b(?:you|we|they|he|she|people) stretch(?:ed)?\b(?! (?:of|from|to|across|it|the|an?)\b)", "sleeps": r"\bsnor(?:e|es|ed|ing)\b|\b(?:you|we|they|he|she|people) (?:(?!can't|cannot|never|don't|not)\w+ )?(?:sleep|slept|(?:fall|fell|are|is|was|were) (?:fast |sound )?asleep)\b",
        "screams": r"\b(?:you|we|he|she|i|people|everyone|everybody|nobody|who|mom|dad|sailors?|crowd)(?: \w+)? (?:scream|yell|shout|shriek)(?:s|ed|ing)?\b(?! at night)", "covers the ears": r"\b(?:cover|plug|block|hold)(?:s|ed|ing)? (?:both |up )?(?:your|his|her|their|both) ears\b|\b(?:so|too|very) loud\b",
        "covers the nose": r"\b(?:hold|pinch|cover|plug)(?:es|s|ed|ing)? (?:your|his|her|their) noses?\b|\bstink(?:s|y|ing)?\b|\bstank\b|\bsmell(?:s|ed)? (?:so |really |very |pretty )?(?:bad|awful|terrible|horrible|rotten|gross|disgusting|weird|wrong|funny|like (?:something died|rotten|death|feet|garbage|poop))\b",
        "wakes up": r"\b(?:you|we|they|he|she|i|people|then|and)(?: \w+)? (?:wake|wakes|woke|jolt|jolts|snap|snaps) (?:up|awake)\b", "waves": r"\bwav(?:e|es|ed|ing) (?:at|to|back|goodbye|hello|hi|your hand|his hand|her hand)\b|\b(?:say|says|said) (?:hi|hello|goodbye|bye)\b",
        "cries": rf"{WHO_DOES} (?:cry|cries|cried|weep|weeps|wept|sob|sobs|sobbed)\b(?! (?:wolf|foul|out))|\bcrying\b|\b(?:burst into|in) tears\b|\btears (?:\w+ )?(?:run|roll|stream|fall|come|well|flow|drip)", "claps": rf"{WHO_DOES} (?:clap|claps|clapped|applaud|applauds)\b|\bclap(?:s|ping|ped)? (?:your|his|her|their) hands\b",
        "shakes the head": r"\bsh(?:ak(?:e|es|ing)|ook) (?:your|his|her|their) heads?\b", "whispers": rf"{WHO_DOES} whisper(?:s|ed)?\b|\btell(?:s|ing)? (?:\w+ )?(?:a|the|your|his|her) secret",
        "breathes": r"\b(?:take|takes|took|taking) (?:a|one|another|two|three) (?:\w+ ){0,2}breaths?\b|\b(?:hold|holds|held|holding|catch|catches|caught) (?:your|his|her|their) breath\b|\b(?:breathe|breathes|breathed|inhale|inhales|exhale|exhales) (?:in|out|slowly|deeply|through|normally)\b|\bout of breath\b",
        "rubs the eyes": r"\brub(?:s|bed|bing)? (?:your|his|her|their|both) (?:\w+ )?eyes?\b|\b(?:your|his|her) eyes (?:\w+ )?(?:burn|sting|itch)", "looks up": rf"{WHO_DOES} (?:look|looks|looked|stare|stares|stared|gaze|gazes) (?:\w+ )?up(?=[.,!?]| (?:at|into|and|from)\b|$)|\b(?:look|looks|looking|stare|stares|staring|gaze|gazes) (?:\w+ )?at the (?:\w+ )?(?:ceiling|sky|stars|moon|clouds)\b"}
FACE = {"cries": "sad", "claps": "happy", "shakes the head": "angry", "breathes": "calm", "whispers": "calm", "rubs the eyes": "tired", "looks up": "surprised", "screams": "scared", "covers the ears": "scared", "covers the nose": "disgusted", "wakes up": "surprised", "waves": "happy", "shivers": "scared", "sweats": "tired", "is dizzy": "surprised", "blushes": "embarrassed", "holds the belly": "sad", "feels sick": "disgusted", "has to go": "scared", "sleeps": "calm", "stretches": "happy"}


# What a hand does with something small, and what it holds if the line does not say. "So drink some water" had a glass on the floor and nobody there.
SHOWN = {"cries": {"droplet"}, "breathes": {"lungs", "nose", "mouth"}, "rubs the eyes": {"eye", "eyeball", "hand"}, "claps": {"hand"}, "shakes the head": {"human head"}, "covers the ears": {"ear"}, "covers the nose": {"nose"}}  # Seen on the one who does it, and not once more beside them.
CUPS = {"glass of water", "hot beverage", "glass of milk", "wine glass", "beer mug", "cup with straw", "soda can", "water bottle", "bottle", "juice box", "milkshake", "cocktail", "energy drink", "latte", "protein shake", "milk carton", "baby bottle"}
SCENTS = {"glass of milk", "milk carton", "flower", "rose", "cheese wedge", "running shoe", "sock", "perfume bottle", "bread", "garlic", "onion", "banana", "candle", "sandwich", "soup", "wine glass", "hot beverage", "sunflower", "tulip", "durian", "lemon", "popcorn", "cookie", "bacon", "lavender", "essential oil", "steak"}
POURED = {"glass of milk", "milk carton", "water bottle", "kettle", "teapot", "bucket", "bottle", "pitcher", "watering can", "juice box", "champagne bottle", "salt shaker", "measuring cup", "soda can", "syrup", "ketchup bottle", "glass of water", "hot beverage"}
FOODS = {"chocolate bar", "bread", "egg", "red apple", "green apple", "peach", "pear", "tangerine", "lemon", "banana", "tomato", "potato", "carrot", "ear of maize", "hot pepper", "onion", "garlic", "watermelon", "grapes", "cherries", "strawberry", "coconut", "avocado", "mushroom", "cheese wedge", "cut of meat", "poultry leg", "hamburger", "french fries", "slice of pizza", "soft ice cream", "ice cream", "doughnut", "cookie", "birthday cake", "popcorn", "beans", "rice ball", "pineapple", "hot dog", "sandwich", "soup", "noodles", "cupcake", "pancakes", "taco", "sushi", "bacon", "lollipop", "candy", "pie", "ice cube", "burrito", "salad", "waffle", "pretzel", "broccoli", "cucumber", "pickle", "eggplant", "blueberries", "cereal", "marshmallow", "pumpkin",
         "yogurt", "omelet", "sausages", "ham", "meatballs", "bagel", "croissant", "crackers", "bag of chips", "nachos", "brownie", "popsicle", "chewing gum", "jello", "peanuts", "almonds", "walnuts", "lettuce", "cauliflower", "celery", "peas", "ginger", "zucchini", "radishes", "beet", "orange fruit", "lime", "mango", "kiwi", "plum", "raspberries", "steak", "chicken wings", "dumplings", "kebab", "curry bowl", "paella", "guacamole", "gingerbread man", "melon", "oatmeal", "tofu", "pomegranate", "fig", "dried dates", "raisins", "durian", "cotton candy", "grapefruit", "cabbage", "spinach", "candy cane", "mashed potatoes", "corn dog", "fortune cookie", "papaya", "turnip", "artichoke", "asparagus", "brussels sprout", "lasagna", "ravioli", "french toast", "gyro wrap", "spring rolls", "hummus", "falafel", "kimchi", "granola", "dragon fruit", "cranberries", "roast turkey", "wedding cake", "leftovers", "burnt toast", "rotten apple", "moldy bread", "apple core", "olives"}
SWEEPS = {"mop": "mop", "vacuum": "vacuum cleaner", "rake": "rake", "shovel": "shovel"}
HANDS = {"eats": (rf"{WHO_DOES} (?:eat|eats|ate|eating|munch|munches|nibble|nibbles|taste|tastes|tasted|chew|chews|chewed|lick|licks|licked|bite into|bites into|bit into|snack on|snacks on)\b|^(?:so |just |then |now |and |first |always )*(?:eat|taste|chew|bite into)\b|\b(?:take|takes|took) (?:a|one|another|your first) (?:\w+ )?bite\b|\bwhen eating\b", "", FOODS),
         "types": (rf"{WHO_DOES} (?:type|types|typed)\b(?! of\b)", "laptop", {"laptop", "computer keyboard", "typewriter"}),
         "lifts": (rf"{WHO_DOES} (?:lift|lifts|lifted|hoist|hoists)\b(?! (?:your|his|her|their|up your) (?:head|leg|foot|arm|hand|finger|chin|eyebrow))", "", {"dumbbell", "kettlebell", "package", "suitcase", "rock", "trophy", "backpack", "bucket", "parcel stack", "wooden barrel", "toolbox", "basket", "chair", "stool", "pumpkin", "briefcase", "brick", "wood"}),
         "plays": (rf"{WHO_DOES} (?:play|plays|played|strum|strums|practice|practices|practiced)\b", "", {"guitar", "violin", "banjo", "ukulele", "accordion", "drum", "tambourine", "xylophone", "flute", "trumpet", "saxophone", "clarinet", "trombone", "harmonica", "tuba", "bagpipes"}),
         "cuts": (rf"{WHO_DOES} (?:cut|cuts|chop|chops|chopped|slice|slices|sliced|dice|dices|diced|peel|peels|peeled)\b(?! (?:your|his|her|their) (?:\w+ )?(?:finger|hand|hair|nails?|toenails?|skin|lip)s?\b)|^(?:so |just |then |now |first )*(?:cut|chop|slice|peel|dice)\b", "knife", {"knife"}),
         "sweeps": (rf"{WHO_DOES} (?:sweep|sweeps|swept|mop|mops|mopped|vacuum|vacuums|vacuumed|rake|rakes|raked|shovel|shovels|shoveled)\b(?! (?:you|him|her|them|us|me|away)\b)", "broom", {"broom", "mop", "vacuum cleaner", "rake", "shovel"}),
         "takes a photo": (r"\b(?:take|takes|took|taking|snap|snaps|snapped) (?:(?:a|an|the|another|your|his|her|some|one|this) )?(?:\w+ )?(?:photos?|photographs?|pictures?|selfies?)\b", "camera", {"camera", "mobile phone", "polaroid photo"}),
         "blows on": (r"\b(?:blow|blows|blew|blowing) (?:on|out)\b", "", {"soup", "hot beverage", "candle", "birthday cake", "noodles", "latte", "slice of pizza", "match", "matches", "dandelion", "hot dog", "curry bowl", "oatmeal"}),
         "drinks": (r"\b(?:you|we|they|he|she|people|who)(?: \w+){0,2} (?:drink|drinks|drank|drinking|sip|sips|gulp|gulps|chug|chugs)\b(?! from the)|^(?:so |just |then |now |and |always )?(?:drink|sip)\b|\byou.*\band (?:\w+ )?(?:drink|sip|gulp)\b|^(?:so |just |then |now )?(?:get|stand|go|take|sit|stop|wait|breathe|eat|put)\b.*\band drink\b", "glass of water", CUPS),
         "brushes": (r"\bbrush(?:es|ing|ed)? (?:your|his|her|their|our) teeth\b", "toothbrush", {"toothbrush"}),
         "scrolls": (r"\bscroll(?:s|ing|ed)?\b|\b(?:check|look|star|glanc|tap|unlock|grab|pick|pull|take)\w* (?:\w+ )?(?:your|his|her|their) (?:phone|smartphone|screen)\b|\btext(?:s|ing|ed)? (?:your|his|her|a|the|someone|somebody|back)\b", "mobile phone", {"mobile phone"}),
         "reads": (r"\b(?:you|we|they|he|she|people|to|and|who) read(?:s|ing)?\b(?! (?:your|his|her|the|my) (?:mind|lips|room|face))|^(?:so |just )?read\b|\breading (?:a|the|your|his|her|in)\b", "open book", {"open book", "newspaper", "glossy magazine", "love letter", "envelope"}),
         "writes": (r"\b(?:you|we|they|he|she|people|to|and|who) (?:write|writes|wrote|writing)\b|^(?:so |just )?write\b", "pencil", {"pencil", "pen", "quill pen"}),
         "smells": (r"\b(?:you|we|they|he|she|people|to|and|just)(?: \w+)? (?:smell|smells|smelled|sniff|sniffs|sniffed) (?:the|a|an|your|it|his|her|that|this|at)\b", "", SCENTS),
         "pours": (r"\b(?:you|we|they|he|she|people|to|and|who)(?: \w+)? (?:pour|pours|poured|dump|dumps)\b|^(?:so |just |then |now )?(?:pour|dump)\b", "", POURED),
         "stirs": (r"\b(?:you|we|they|he|she|people|to|and|who) (?:stir|stirs|stirred|cook|cooks|cooked|fry|fries|fried)\b|^(?:so |just )?(?:stir|fry)\b", "frying pan", {"frying pan", "soup ladle", "spoon", "cooking pot"})}
# What one sits or lies on. He sat down in the air beside the couch.
SEATS = {"couch and lamp", "bed", "hospital bed", "chair", "bench", "stool", "throne", "toilet", "hammock", "dentist chair", "swing"}
SITS = re.compile(r"\b(?:sit|sits|sat|sitting|sink|sinks|sank|slump|slumps|plop|plops) (?:\w+ ){0,2}(?:on|in|into|onto)\b", re.I)
LIES = re.compile(r"\b(?:you|we|they|he|she|people|to|and|who|just) (?:lie|lies|lay|lying|sleep|sleeps|slept|nap|naps|doze|dozes|rest|rests|fall asleep|falls asleep) (?:\w+ ){0,2}(?:on|in|into)\b|\b(?:lying|sleeping) (?:on|in) (?:the|your|a|his|her)\b", re.I)


def hand(say, own=()):
    """What a hand does in a line, and with what: ("drinks", "glass of water"), or ("", ""). One smells or pours only what the line names."""
    if art.subjects(say) or any(alive(n) for n in own):  # A camel holds no glass.
        return "", ""
    found = [(m.start(), does, usual, may) for does, (words, usual, may) in HANDS.items() if (m := re.search(words, say, re.I)) and not storyboard.NOT.search(re.split(r"[.,;:?!]", say[:m.start()])[-1])]
    if verb := re.search(r"\b(mop|vacuum|rake|shovel)", say, re.I):  # One mops with a mop.
        found = [(at, does, SWEEPS[verb[1].lower()] if does == "sweeps" else usual, may) for at, does, usual, may in found]
    if not any(n in FOODS for n in own):  # "He cuts the rope" and "you cut class" are something else.
        found = [f for f in found if f[1] != "cuts"]
    return next(((does, held) for _, does, usual, may in sorted(found, key=lambda f: f[0]) if (held := next((n for n in own if n in may), usual))), ("", ""))


# How somebody gets about, or what the whole body does: "you walk down the street", "you slip on the ice".
GAITS = {act: re.compile(rf"\b(?:you|we|they|he|she)(?: (?!can't|cannot|never|don't|not|could|would|might|to)\w+)? (?:{words})", re.I) for act, words in {
    "walks": r"(?:walk|walks|walked|stroll|strolls|wander|wanders|tiptoe|tiptoes|march|marches)\b(?! out on)", "runs": r"(?:run|runs|ran|sprint|sprints|rush|rushes|race|races|flee|flees|jog|jogs)\b(?! (?:out of|into (?:trouble|problems)|late|a|an|the|low|short|on)\b)",
    "jumps": r"(?:jump|jumps|jumped|leap|leaps|leapt|hop|hops|hopped)\b(?! to (?:a )?conclusions?)", "falls": r"(?:fall|falls|fell)(?= (?:down|over|off|flat|out of)\b|[.!,]|$)|(?:slip|slips|slipped|trip|trips|tripped|stumble|stumbles|stumbled|tumble|tumbles)\b(?! (?:your|into a|up your))",
    "climbs": r"(?:climb|climbs|climbed)\b(?! (?:into|in|out|under) )", "dances": r"(?:dance|dances|danced)\b", "knocks": r"(?:knock|knocks|knocked) (?:on|at)\b", "digs": r"(?:dig|digs|dug)\b(?! (?:in|into) your)", "pushes": r"(?:push|pushes|pushed|shove|shoves) (?:the|a|an|your|against)\b(?! (?:\w+ )?buttons?)", "pulls": r"(?:pull|pulls|pulled|tug|tugs|drag|drags|dragged) (?:the|a|an|on)\b(?! each)", "points": r"(?:push|pushes|pushed) (?:the|a|that|your) (?:\w+ )?buttons?\b|(?:reach|reaches|reached) (?:for|into|over|out)\b|(?:press|presses|pressed|hit|hits|touch|touches|touched|ring|rings|rang|open|opens|opened|flip|flips|flipped|point|points|pointed) (?:at )?(?:the|a|an|your)\b(?! (?:mouth|eyes?|mind|heart|brakes?|road|gym|wall|ground))",
    "thinks": r"(?:think|thinks|thought|wonder|wonders|wondered|remember|remembers|remembered|forget|forgets|forgot)\b(?! (?:twice|nothing|it is|it's|you know))", "laughs": r"(?:laugh|laughs|laughed|giggle|giggles|giggled)\b"}.items()}


def gait(say):
    """Whether somebody walks, runs, jumps or falls in a line, and which of them, or ""."""
    if art.subjects(say) and not re.match(r"(?:\w+,? ){0,2}(?:you|he|she|we|they)\b", say, re.I):
        return ""
    found = sorted((m.start(), act) for act, words in GAITS.items() if (m := words.search(say)) and not storyboard.NOT.search(re.split(r"[.,;:?!]", say[:m.start()])[-1]))
    return found[0][1] if found else ""


def seat(say, thing):
    """Whether somebody sits ("sits") or lies ("lies") on the thing of a line, or ""."""
    return "" if thing not in SEATS else "lies" if thing in ("bed", "hospital bed", "couch and lamp", "hammock", "bench") and LIES.search(say) else "sits" if SITS.search(say) else ""


def tic(say):
    """What a body does in a line: it sneezes, yawns, shivers. "" if the line tells of none, or of an animal that does it."""
    say = re.sub(r"\b(?:can't|cannot|can not|couldn't|could not|never|won't|don't) stops?\b", "keep", say, flags=re.I)  # "You can't stop crying."
    found = sorted((m.start(), act, m[0]) for act, words in TICS.items() if (m := re.search(words, say, re.I)))
    if not found or storyboard.NOT.search(re.split(r"[.,;:?!]", say[:found[0][0]])[-1] + found[0][2]):  # "And nobody cries."
        return ""
    if found[0][1] == "cries" and re.search(r"\b(?:baby|babies|newborns?)\b", say[:found[0][0] + 1], re.I):  # Then the baby is seen.
        return ""
    if len(found) > 1 and found[0][1] == "wakes up":  # "You wake up dizzy."
        found = found[1:]
    return "" if re.search(r"\b(?:ground|earth|floor|house|walls?|windows?|building|mountain|volcano|engine|leaf|leaves|air)\b", re.split(r"[.,;:?!]", say[:found[0][0]])[-1], re.I) or (art.subjects(say) or any(alive(q[2]) for q in standing(say))) and not role(say) and not re.search(r"\b(?:you|we|people|he|she|i|bites?|stings?)\b", say, re.I) else found[0][1]


def crowd(say, who="nobody"):
    """Who else is there when a line tells of many people: ["farmer", "mom", ...], or []. Two more doctors come with "the doctors"."""
    if (hit := CROWD.search(say)) and not OPINION.search(say):
        return [n for n in PASSERS if n != who][:6 if HOSTS.search(hit[0]) else 4]
    return [who] * 2 if who in ROLES and re.search(rf"\b(?:{MANY[who]})\b", say, re.I) else []


def people(shot, say, own=()):
    """Puts those into a shot whom its line names, and what they do. False if it names nobody. `own` are the things that the line itself names."""
    acts, shot["folk"], shot["folk_does"] = role(say), [], "stands"
    if acts:  # There was a trial without a judge.
        shot.update(who=acts, does="stands" if shot["who"] == "nobody" else shot["does"])
    if there := crowd(say, acts or "nobody"):
        shot.update(who=acts or there.pop(0), folk=there)
    elif acts and re.search(r"\byour?\b", say, re.I):
        shot["folk"] = ["you"]
    does = deed(say) if acts or there else ""
    if does and acts and re.search(r"\b(said|told|asked|ordered|wanted)\b.*" + DEEDS[does], say, re.I):  # "The doctors said that they had to dance": the doctor points, and others dance.
        shot.update(does="points", folk=[n for n in PASSERS if n != acts][:4], folk_does=does)
    elif does:
        shot.update(does=does, folk_does=does if shot["folk"] != ["you"] else "stands")
    if (acts or shot["folk"]) and not own:  # A line about people shows people, and nothing that only came to his mind.
        shot.update(thing="", thing_does="sits", only_people=True)
    return bool(acts or shot["folk"])


def where(say, old=False):
    """The place that a line names, or "". old: whether the story happens long ago."""
    place = next((p for p, words in THERE if words.search(say)), "") or cartoon.place_of(say, HINTS)
    return "old town" if old and place == "street" and not re.search(r"\b(today|now|these days|your)\b", say, re.I) else place


# "An egg as big as your head hangs there": the comparison ends before what the egg does.
AFTER = re.compile(r"(\s*\bas \w+ as (?:an?|the|your|my|his|her|our|their) .*?)(\s(?:hangs?|hung|sits?|stands?|lies|lay|falls?|fell|rolls?|lands?|is|was|are|were|and|but)\b.*)", re.I)


# What flies or dives has its own place. A small model put a film about an airship on the deck of a sailing ship.
CRAFT = {"zeppelin": "airport", "biplane": "airport", "airplane": "airport", "helicopter": "airport", "hot air balloon": "park", "rocket": "space", "satellite": "space", "ufo": "space", "space station": "space", "drone": "park", "submarine": "sea"}


def aboard(say, star):
    """A line in which "the ship" has its own name, if the film is about a ship of the air or of space."""
    return re.sub(r"\b(the|this|that|its) ((?:\w+ )?)(?:ship|craft|vessel)\b", rf"\1 \2{star}", say, flags=re.I) if star in CRAFT else say


# "It crawls up to warm skin, like your armpit": that is a place it goes to, and no comparison.
EXAMPLE = re.compile(r",\s*(?:just )?like (?=your )", re.I)
# "It climbs up the grass" is about what the film was just talking about. "It takes two days", "it is cold" and "it turns out" are about nothing.
MEANT = re.compile(r"\b(?:it|its)\b(?!(?:'s| is| was| has| will be| gets| got)? (?:just |only |also |so |very |too |really |not |been )*(?:takes?|took|turns? out|seems?|rain(?:s|ing|ed)?|snow(?:s|ing|ed)?|cold|hot|dark|late|early|night|morning|winter|summer|time|true|possible|easy|hard to|called|because|why|how|\d+)\b)", re.I)


def plain(say):
    """(a line without its comparisons, the comparisons). "It hums like a bear" is about what hums, not about a bear.
    What somebody only believes has to be seen all the same: "You'd think it burns like a candle"."""
    if BELIEF.match(say):
        return say, ""
    say = EXAMPLE.sub(", ", say)
    parts = [(AFTER.fullmatch(m) or [m, m, ""]) for m in COMPARED.findall(say)]
    ends = iter(parts)
    left = COMPARED.sub(lambda m: next(ends)[2], say).strip()
    return (left, " ".join(p[1] for p in parts)) if len(left.split()) > 2 else (say, "")


# "Make a video about an education prompt you choose": the model then made one about the words "education prompt".
CHOICE = re.compile(r"\b(you|u) (get to |can |may |should )?(choose|pick|decide|want|like)\b|\b(your|ur) (own )?(choice|idea|pick|topic)\b|\bsurprise me\b|\b(any|random|whatever) ?(thing|topic|subject|idea|one)?\b", re.I)
VAGUE = stories.telling("""make create film video short clip cartoon second minute long about topic prompt subject idea theme question fact thing education educational learning lesson teach school
    explain explainer interesting random fun funny cool good new choose pick decide want like choice surprise whatever something anything please viral tiktok reel youtube instagram story one post upload spedicus thanks hey""")


def card_of(topic):
    """The question of the storybook that a topic is about, or ""."""
    def meant(text):
        return {one(w) for w in shorts.bare(text).split()} - cartoon.COMMON - {"why", "how", "who", "did", "doe", "do", "are", "can", "make", "made", "video", "short", "the", "a", "an", "your", "you", "of", "in", "at", "to"}
    wanted = meant(topic)
    for question, card in CARDS.items():  # "A video about dragons", or about a griffin's egg: what is known about the creature has one card. How it flies is another question.
        if len(wanted & (asked := {one(w) for w in card.get("asks", "").split()})) > 1 and wanted <= asked | {one(w) for w in "actually always just so really when i we my me our us on in of at with to from it its they them their this that have has get gets got one about".split()}:  # The same question in other words.
            return question
        if wanted & {one(w) for w in card.get("about", ())} and wanted <= {one(w) for w in [*card["about"], *card["also"].split(), *"about film story stories tell me is was in old".split()]}:
            return question
    best = max(CARDS, key=lambda q: len(wanted & meant(q)) / len(wanted | meant(q)))
    return best if topic.strip() == best or len(wanted & meant(best)) > 1 and len(wanted & meant(best)) >= .6 * len(wanted | meant(best)) else ""


def left_to_him(asked):
    """Whether the user left the topic to him altogether: they say so and name nothing. "Any animal" is a wish, and what the model made of it stays."""
    return bool(CHOICE.search(asked)) and not {w for w in stories.telling(CHOICE.sub(" ", asked)) if not w.isdigit()} - VAGUE


ASKS = (r"(?:how(?! about)|why(?! not| don'?t (?:you|we))|when|where|who|what(?! (?:if|about))|which)\b")
QUESTION = re.compile(rf"\b({ASKS}[^.!?\n]{{8,200}}\?)", re.I)
UNMARKED = re.compile(rf"\bvideo\b(?: about| on| of| with| for me| that (?:tells|explains|shows)| explaining| telling| showing| called|[\s:,.\"-])*\b({ASKS} (?:[\w'-]+ ){{0,3}}?(?:did|do|does|is|are|was|were|can|could|has|have|had|would|will)\b[^.!?\n]{{4,200}})", re.I)
BESIDES = re.compile(r",? (?:but|instead|please|and make|(?:in|with) (?:the|an?|your|my) (?:[\w-]+ ){1,4}(?:style|look|version)|in \d+ seconds)\b.*", re.I | re.S)  # How it should be made is no part of the question.
INVENTED = re.compile(r"\b(cartoons?|funny|fun|joke|silly|story|stories|tale|made[- ]?up|make up|invent\w*|imagin\w*|pretend|skit|act(?:s|ed|ing)? (?:it )?out|in this town)\b", re.I)


def real_question(asked):
    """The question about the world that the user wants a video on, or "". Not if they ask for a cartoon or a story."""
    found = not INVENTED.search(asked) and (QUESTION.search(asked) or UNMARKED.search(asked))
    return BESIDES.split(found[1].strip().rstrip("?"))[0].strip() + "?" if found else ""


AGAIN = re.compile(r"\b(again|same|instead|re-?do|re-?make|another (?:one|try|version)|(?:make|do|try|film) (?:it|that|this)|this time|but (?:in|with))\b", re.I)


def same_again(asked, earlier):
    """The question of the video before, when the user wants that one once more, such as in another style. Otherwise ""."""
    return real_question(earlier) if AGAIN.search(asked) and not INVENTED.search(asked) else ""


UP_TO_YOU = re.compile(r"\W*(?:(?:your|my|own|an?|any|some|new|good) )*(?:ideas?|choice|anything|whatever|surprise(?: me)?|something|random|topic)?(?: (?:you|of|own|your|like|want|choice|interesting|cool|fun|good))*\W*", re.I)


def own_idea(home, keep=True):
    """A question from the storybook that he has not used yet, and of another kind than the last one."""
    file, done = home / "ideas-used.json", []
    try:
        done = [q for q in json.loads(file.read_text(encoding="utf-8")) if isinstance(q, str)]
    except (OSError, ValueError, TypeError):
        pass
    kinds = dict(BOOK["ideas"])
    left = [q for q in kinds if q not in done] or [*kinds]
    done = done if len(done) < len(kinds) else done[-1:]
    recent = [kinds.get(q) for q in done[-3:]]
    idea = min(left, key=lambda q: recent[::-1].index(kinds[q]) * -1 if kinds[q] in recent else -9)
    if keep:
        file.write_text(json.dumps([*done, idea], ensure_ascii=False), encoding="utf-8")
    return idea


# An onion has one culprit, and no use for a detective. What goes wrong for you again and again may have several.
TROUBLE = re.compile(r"\b(can't|cannot|empty|always|never|again|keeps?|tired|slow|wrong|broken|ruin(?:s|ed)?|los(?:e|t|es|ing)|dies|died|dead|dying|bad|stale|dirty|messy)\b", re.I)
MADE = re.compile(r"\b(ha(?:ve|s) (?:an?|the|tiny|small|little|two|metal|holes?|ridges?|lines|bumps)\b|bent|bend|shaped?|invent\w*|design\w*|built|holes?|made of|there for|for\?)", re.I)
PAST = re.compile(r"\b(did(?! you)|nobody|was|were|had|ancient|medieval|history|century|war|king|pirates?|1\d{3})\b", re.I)
HARD = re.compile(r"\b\w+-\w+-\w+-?\w*\b|\b(?!(?:in|de)crease|release|disease|purchase|\w*case\b|database)\w{4,}ase\b|\b\w{15,}\b", re.I)  # Names that nobody can say aloud, such as alliinase.
TURN = stories.telling("suspect number one two three first second third")  # They say where we are in the story, not what happens.


EMPTY = re.compile(r"\W*(?:this is (?:real|true|it)|(?:there (?:is|are) )?so (?:much|many)(?: of (?:it|them))?(?: there)?|it is (?:there|real|true)|that is (?:it|true|real)|look at (?:it|that|this))\W*", re.I)  # Said, and nothing told.


def pointed(say, before, steps):
    """ "The heat makes that water turn into steam" points at water nobody has heard of yet. Then it is just "the water"."""
    known = stories.telling(before)

    def the(found):
        word = found[2]
        if stories.telling(word) & known or not re.search(rf"\b(?:the|an?|of|its|every)\s+(?:\w+\s+)?{re.escape(word)}\b", steps, re.I):
            return found[0]
        return ("The " if found[1][0].isupper() else "the ") + word
    return re.sub(r"\b(that|this|those|these) (\w+)\b", the, say, flags=re.I)


def unheard(says, steps, known=""):
    """[(number of the line, the fact that is missing before it)]: "The steam pushes out", and nobody said that there is water in the corn and that it turns to steam."""
    steps, missing = [s.lstrip("- ") for s in steps.splitlines()], []
    for number, say in enumerate(says):
        if number and "?" not in say and not REFUTED.search(say):
            heard = stories.telling(f"{known} {' '.join(says[:number])}")
            here = max(range(len(steps)), key=lambda n: len(stories.telling(steps[n]) & stories.telling(say)))  # The step it tells. What comes after that one is not told before it.
            for word in re.findall(r"\b(?:the|its|that|this|those|these) (?:[\w'-]+ )??([\w'-]+)", say, re.I):
                if not (stem := stories.telling(word)) or stem & heard:
                    continue
                first = next((s for s in steps[:here] if stem & stories.telling(s)), "")  # Only a fact that brings it in: "a hard shell", "turns to steam".
                if first and any(stem & stories.telling(w) for w in re.findall(r"\b(?:an?|some|to|into|of|called) ((?:[\w'-]+ ?){1,4})", first, re.I)) and len(stories.telling(say) & stories.telling(first)) < 2:  # "The hard shell" brings itself in.
                    missing.append((number, first))
                    break
    return missing


CONTRAST = re.compile(r"\b(but|not|never|instead|\w+n't)\b", re.I)  # "Most people think it is the glass, but it is the gas" is not told by "The gas gets hot and glows".


def agrees(say, how):
    """Whether what is said to be right instead of a line only says the line again: "Not right: the fire warms its big body, because the fire warms its big body." Then the line is right."""
    if bool(DENIED.search(say)) != bool(DENIED.search(how)):
        return False
    words, rest = [one(w) for w in shorts.bare(re.sub(r"^\s*(?:so|but|now|because|and|or|then|well)\b", "", say, flags=re.I)).split()], iter([one(w) for w in shorts.bare(how).split()])
    words = [w for w in words if w not in {"a", "an", "the", "is", "are", "wa", "was", "be", "just", "really", "very", "so", "now", "then"}]
    return len(words) > 1 and all(w in rest for w in words)  # In the same order: "the dog bites the man" is not "the man bites the dog".


def goes_before(n, fact, says, steps):
    """Where a sentence comes in that line n cannot do without. What is there at the beginning is told at the beginning, right after the question.
    "A tall tower stands on a rocky coast" once came just before the end, because only the last line said "the tower"."""
    first = steps.splitlines()[0].lstrip("- ") if steps else ""
    asks = next((k for k, s in enumerate(says[:3]) if "?" in s), None)
    return min(n, asks + 1) if fact == first and asks is not None else n


def untold(says, steps, known=""):
    """The surprise, if nobody tells it. It is what one tells a friend afterwards, and a small model often forgets it."""
    *steps, surprise = [s.lstrip("- ") for s in steps.splitlines()] or [""]
    own = stories.telling(surprise) - stories.telling(f"{known} {' '.join(steps)} {says[0]}")
    return surprise if own and not own & stories.telling(" ".join(says)) else ""


def retells(end, says, steps, known=""):
    """Whether an end only says once more how it goes: "So the steam pops the shell", after the shell has burst. An end goes back to the first moment instead."""
    if stories.telling(end) & (stories.telling(says[0]) - stories.telling(f"{known} {steps}")) or YOU.search(end) \
            or stories.telling(end) & stories.telling(steps) - stories.telling(" ".join(says)):  # It tells something new.
        return False
    parts = [stories.telling(s) for s in steps.splitlines()[:-1]]
    return any(len(p & stories.telling(end)) > 1 and any(len(p & stories.telling(s)) > 1 for s in says) for p in parts)


def stray(say, known):
    """The line without what it denies though nobody ever thought of it: "a funny party, not a falling lizard", in a film about popcorn. The lizard was in the example he learned from."""
    for found in reversed(list(re.finditer(r",? (?:and )?not (?:(?:just|only) )?(?:an?|the|some|any) ([^,.;:!?]+)", say, re.I))):
        rest = say[:found.start()] + say[found.end():]
        if stories.telling(found[1]) and not stories.telling(found[1]) & stories.telling(known) and found[0].startswith(",") and len(rest.split()) > 4:
            say = rest
    return say


def echoes(say, other, most=4):
    """Whether two lines share a whole run of words, as in "a joke about a fake egg all along" twice. That is heard at once."""
    one_, two = shorts.bare(say).split(), f" {shorts.bare(other)} "
    return any(f" {' '.join(run)} " in two and len(stories.telling(" ".join(run)) - TURN) > 1 for n in range(len(one_) - most + 1) if (run := one_[n:n + most]))


MORNING = re.compile(r"\b(w[ao]ke up|next (day|morning)|sunrise|breakfast|lunch|noon|(this|in the) morning)\b", re.I)
DARK = re.compile(r"\b(?:is|it's|are|was|were|gets?|becomes?|turns?) (?:\w+ly |so |very |too |as |pitch |pitch-)*(?:dark|black)\b(?! (?:and white|hole|cat|bear|pepper))|\bpitch[- ](?:dark|black)|\b(?:complete|total) darkness", re.I)  # Here and now, without the time going by.
MOVER = re.compile(r"\b(?:s?he|you|we) (?:\w+ly )?(?:runs?|ran|jumps?|jumped|falls?|fell|slides?|slid|rolls?|rolled|hops?|hopped)\b", re.I)
EVENING = re.compile(r"\b((at|that|by|one|last) night|midnight|bedtime|gets? dark|got dark|go(es)? to (bed|sleep))\b", re.I)  # "All night" does not turn the day into a night.


def faithful(new, old, story, before=""):
    """Whether he told a line of the storybook in his own words and left it true. Of "the pig was found guilty", a small model made "the judge says the pig must wear a coat"."""
    said, meant = stories.telling(new), stories.telling(old)
    added = {w for w in re.findall(r"[a-z'-]+", new.lower()) if stories.telling(w) - stories.telling(story)}
    return bool(meant and len(said & meant) >= .6 * len(meant) and len(added) < 2 and not any(art.by_name(w) or built(w) for w in added)
                and sorted(re.findall(r"\d+", new)) == sorted(re.findall(r"\d+", old)) and len(NO.findall(new)) == len(NO.findall(old)) and ("?" in new) == ("?" in old)
                and len(new.split()) <= 1.3 * len(old.split()) + 4 and not LOOK_THERE.match(new) and not re.search(r"\b(?:I|we|our|my)\b", new) and not (before and echoes(new, before)))


STORMY = {"rain": re.compile(r"\b(storms?|stormy|thunder\w*|lightning|rain(?:s|ed|ing|y|drops?|storms?)?|downpours?|drizzl\w+|hail(?:s|stones?|storms?)?)\b(?! (?:coats?|boots?|forests?|barrels?|jackets?))", re.I),
          "snow": re.compile(r"\b(snow(?:s|ed|ing|y|flakes?|storms?|falls?)?|blizzards?)\b(?! (?:globes?|white|leopards?|goggles|boots?|plows?|peas?|cones?))", re.I)}
DRY = re.compile(r"\b(?:no|never|without|hardly|rarely|not|barely|little) (?:\w+ )?(?:rain|storm|snow)|\bn[o']t (?:rain|snow)|\bafter (?:the|a) (?:rain|storm|snow)|\b(?:rain|storm|snow)\w* (?:stops?|stopped|ends?|ended|is gone|melts?|melted)|\bsun (?:comes? out|came out|shines)|\bclear sky|\bdesert", re.I)


def weather(say, now=""):
    """What falls from the sky while a line is told: "rain", "snow" or "". A film about lightning had the moon in a clear sky. It goes on until a line ends it."""
    if DRY.search(say):
        return ""
    return next((kind for kind, words in STORMY.items() if words.search(say)), now)


class Film(cartoon.Cartoon):
    """One film. The steps before the camera are those of any other short video."""
    role, rules, shown, people, acts, moves, places = ROLE, DIRECT, FILMS["making"]["lines"], PEOPLE, ACTS, MOVES, PLACES
    sounds, crew_too = {**cartoon.SOUNDS, **storyboard.SOUNDS}, CREW
    ending, solid, together, question, steps, cover, by_heart, star, home, shape, scenes = cartoon.ENDING, True, 2, "", "", None, True, "", "", SHAPES["riddle"], ()

    def __init__(self, *args):
        self.count = {}
        super().__init__(*args)
        self.taken = []
        self.card = {}  # What the storybook knows about the question.
        self.diary = []  # How he wrote it, for whoever wants to teach him: what he tried, and what the checks took out.

    def notebook(self):
        """The diary as a text to read, or to give to somebody who helps him to get better."""
        return f"How this story was written\n\nQuestion: {self.question}\nHow it really goes:\n{self.steps}\n\n" + "\n".join(self.diary) + "\n" if self.diary else ""

    def pack(self, script, video, credits):
        folder = super().pack(script, video, credits)
        if notes := self.notebook():
            (folder / "how-it-was-written.txt").write_text(notes, encoding="utf-8")
        return folder

    def research(self, topic, seconds=30):
        """A question of the storybook needs no research: how it goes was checked before, and strangers' pages only bring in other things."""
        self.card = CARDS.get(card_of(topic), {})
        if not self.card:
            return super().research(topic, seconds)
        self.box.tell("1. Taking the facts from the storybook.")
        self.sources = self.whole = [(STORYBOOK, " ".join([*self.card["steps"], self.card["surprise"]]))]
        return self.sources[0][1]

    def script(self, topic, seconds, words=""):
        kind = self.ask(ROLE, f"A short film will be about: {topic}\n\nWhat kind of story is that?", KIND)["kind"]
        self.shown = next(f["lines"] for f in FILMS.values() if f["kind"] == kind)
        self.like = "\n".join(row[0] for row in self.shown)
        script = super().script(topic, seconds, words)
        self.cover = self.covered(self.question or script["title"], script["lines"][0]["say"])
        return script

    def tell(self, topic, seconds, facts):
        """First how it really goes, step by step and checked, then a story made of that, and then every line of it is checked again.
        Written in one go, a small model either lists facts that have nothing to do with each other, or tells something lively and wrong."""
        self.box.tell("2. Finding out how it really goes.")
        count = max(6, round(seconds * shorts.PACE / 14))
        text = {"type": "string", "maxLength": 130}  # Without an end, a small model sometimes writes one note forever.
        chain = {"a_question": card_of(topic), "b_steps": self.card["steps"], "c_surprise": self.card["surprise"], "d_moment": self.card["moment"]} if self.card else self.ask("You explain how things work, only with what is true.", CHAIN.format(topic=topic, notes=f"What sources say:\n{facts[:6000]}\n\n" if facts else ""),
                         cartoon.form(a_question=text, b_steps=cartoon.rows(text, 4, 8), c_surprise=text, d_moment=text))
        self.question, steps = " ".join(chain["a_question"].split())[:160], []
        for step in [*chain["b_steps"], chain["c_surprise"]]:
            self._go_on()
            step = " ".join(step.split())
            if not self.card and self.near(step):  # Where no source says anything about it, what he thought out as a whole is better than what he thinks of one sentence.
                proof, how = self.holds(step, " ".join([self.question, *steps[-1:]]))
                step = step if proof or how == NO_NUMBER else how
            steps.append(step)
        if len(rest := [s for s in steps if not takes_back(self.question, s)]) > 3:
            steps = rest
        if self.fabled() and not self.card:
            told = [s for s in steps if not NOT_REAL.search(s)]
            steps = told if len(told) > 3 else steps
            if not re.search(r"\b(stor(?:y|ies)|tales?|legends?|myths?)\b", " ".join(steps), re.I):
                steps[0] = f"In the old stories, {steps[0][:1].lower()}{steps[0][1:]}"
            self.question = re.sub(r"\b(?:real|really|actually) ?", "", self.question)
            if not re.search(r"\b(stor(?:y|ies)|tales?|legends?|myths?)\b", self.question, re.I):
                self.question = self.question.rstrip("?. ") + " in the old stories?"
        self.steps = "\n".join(f"- {s}" for s in steps)
        self.box.tell("3. Making a story of it.")
        if self.card.get("end"):
            return self.from_the_book(steps)
        says = self.told(count, steps, moment := " ".join(chain["d_moment"].split()))
        pack = self.ask(ROLE, PACK.format(lines="\n".join(f"{n}. {s}" for n, s in enumerate(says, 1)), count=len(says)), cartoon.form(
            a_shows={**cartoon.rows({"type": "string", "maxLength": 40}, len(says), len(says))}, d_title=text, e_post={"type": "string", "maxLength": 260}, f_hashtags=cartoon.rows(text, 3, 5)))
        lines, checked = [], []
        for number, say in enumerate(says, 1):
            self._go_on()
            self.box.tell(f"3. Checking line {number} of {len(says)}.")
            line = {"show": pack["a_shows"][number - 1] if number <= len(pack["a_shows"]) else "", "ok": True}
            before = lines[-1]["say"] if lines else ""
            if say.endswith("?"):  # A question claims nothing.
                lines.append({**line, "say": say})
                continue
            if number < len(says) and REFUTED.search(says[number]):  # What everybody thinks may be wrong: the next line says so.
                lines.append({**line, "say": say, "guess": True})
                continue
            proof, why = self.holds(say, before)
            if not proof:  # Once more, now that it is known what was wrong.
                self.diary.append(f"- Not right: {say}\n  Because: {why}")
                later = says[number:]
                again = " ".join(self.ask(ROLE, f"A short film answers: {self.question}\n" + (f"It just said: {before}\n" if before else "") +
                                          f"Then it says: {say}\n" + (f"After that it says: {later[0]}\n" if later else "") +
                                          f"That is not right. This is: {why}\nWrite that line again so that it is true" + (" and leads from the line before to the line after. Only this one step: nothing that was said already, "
                                          "and nothing of what comes later. One spoken sentence of 7 to 16 everyday words." if lines else
                                          ". It is the first line: a moment at home in which something strange happens, told to somebody: \"You ...\". One sentence of 7 to 16 everyday words. Do not explain it yet."), shorts.LINE)["say"].split())
                if not any(self.same(again, other) for other in [*(l["say"] for l in lines), *later]):
                    say, proof = again, self.holds(again, before)[0]
                elif len(lines) > 2 and "?" not in before and not any(self.same(again, other) for other in [*(l["say"] for l in lines[:-1]), *later]) and (
                        stories.telling(again) - stories.telling(before) & stories.telling(self.steps)) and (better := self.holds(again, lines[-2]["say"])[0]):
                    # "The griffin sits on the egg to keep it warm" tells what the line before told, and why. So it takes the place of that one.
                    began = LINKED.match(before)
                    again = again if LINKED.match(again) or not began or not began[0].strip().isalpha() else f"{began[0].strip()} {again[:1].lower()}{again[1:]}"
                    checked[:] = [(s, p) for s, p in checked if s != before]
                    self.diary.append(f"  It takes the place of the line before, because it tells more: {again}")
                    lines[-1]["say"] = again
                    checked.append((again, better))
                    continue
                if not proof and number == 1 and not self.same(moment, later[0] if later else ""):  # Without its first moment, a story begins in the air.
                    say, proof = moment, {"ok": True, "copied": chain["b_steps"][0], "where": STORYBOOK if self.card else COMMON} if self.card else self.holds(moment)[0]
                self.diary.append(f"  Instead: {say}" if proof else f"  Left out. This was no better: {again}")
            if proof:
                lines.append({**line, "say": say})
                checked.append((say, proof))
            elif lines and lines[-1].pop("guess", False):  # Nobody puts it right any more, so it must not be said either.
                self.diary.append(f"  With it goes: {lines.pop()['say']}")
        for line in lines:
            if (short := self.tidy(line["say"], f"{moment} {' '.join(says[:1])}")) != line["say"]:
                self.diary.append(f"- Has nothing to do with it: {line['say']}\n  Instead: {short}")
                checked[:] = [(short, p) if s == line["say"] else (s, p) for s, p in checked]
                line["say"] = short
        if lines and YOU.search(moment) and not meets(lines[0]["say"]) and not any(self.same(moment, l["say"]) for l in lines) and (proof := self.holds(moment)[0]):
            lines.insert(0, {"say": moment, "show": lines[0]["show"], "ok": True})  # It begins with the one who watches, not with a fact.
            checked.insert(0, (moment, proof))
            self.diary.append(f"- Began with a fact. Now it begins: {moment}")
        elif lines and not meets(lines[0]["say"]) and self.shape is not SHAPES["mystery"]:  # Its first moment was not true, and with it the beginning was gone.
            wrong = says[0] if says[0] != lines[0]["say"] else moment
            new = " ".join(self.ask(ROLE, OPENING.format(question=self.question, steps=self.steps, wrong=wrong), shorts.LINE)["say"].split())
            proof = self.holds(new)[0] if YOU.search(new) and not self.same(new, wrong) and not any(self.same(new, l["say"]) for l in lines) else None
            if not proof:
                new, proof = OPENINGS[sum(map(ord, self.question)) % len(OPENINGS)], {"ok": True, "copied": "It claims nothing.", "where": JOKE}
            lines.insert(0, {"say": new, "show": lines[0]["show"], "ok": True})
            checked.insert(0, (new, proof))
            self.diary.append(f"- Had no beginning. Now it begins: {new}")
        asks = next((l for l in lines[:3] if "?" in l["say"]), None)  # The question is what makes one want to see the end.
        whole = f"So {self.question[:1].lower()}{self.question[1:].rstrip('?.')}?"
        if asks and len(asks["say"].split()) < 3:
            asks["say"] = whole
        elif lines and not asks:
            lines.insert(1, {"say": whole, "show": lines[0]["show"], "ok": True})
        for line in lines:
            line.pop("guess", None)
        self.join(lines, checked)
        asked = f"{self.topic} {self.question}"
        for _ in range(3):  # What brings in one thing may need another one: no steam without water.
            if not (missing := unheard([l["say"] for l in lines], self.steps, asked)):
                break
            n, fact = missing[0]
            later = next((k for k in range(n + 1, len(lines) - 1) if self.same(lines[k]["say"], fact)), 0)
            if later:
                line = lines.pop(later)
                self.diary.append(f"- Told too late, so it comes before \"{lines[n]['say']}\": {line['say']}")
            else:
                line = {"say": fact, "show": lines[n]["show"], "ok": True}
                checked.append((fact, {"ok": True, "copied": fact, "where": STORYBOOK if self.card else COMMON}))
                self.diary.append(f"- Nobody had told what this is about: {lines[n]['say']}\n  So before it: {fact}")
                n = goes_before(n, fact, [l["say"] for l in lines], self.steps)
            lines.insert(n, line)
        if lines and re.match(r"(?:But|So|Now|And|Then|Because)\b,? ", lines[0]["say"]):  # Nothing was said yet.
            begins = re.sub(r"^\w+,? ", "", lines[0]["say"])
            checked[:] = [(begins[:1].upper() + begins[1:], p) if s == lines[0]["say"] else (s, p) for s, p in checked]
            lines[0]["say"] = begins[:1].upper() + begins[1:]
        for n, line in enumerate(lines):
            if (short := stray(line["say"], f"{asked} {self.steps} {' '.join(l['say'] for l in lines[:n])}")) != line["say"]:
                self.diary.append(f"- Nobody thought of that: {line['say']}\n  So: {short}")
                checked[:] = [(short, p) if s == line["say"] else (s, p) for s, p in checked]
                line["say"] = short
            if fact := mixed_up(line["say"], self.steps):
                begins = re.match(r"(?:So|But|Then|Now|And)\b", line["say"])
                right = f"{begins[0]} {fact[0].lower()}{fact[1:]}" if begins else fact
                self.diary.append(f"- It is not the same: {line['say']}\n  How it is: {right}")
                checked[:] = [(right, p) if s == line["say"] else (s, p) for s, p in checked]
                line["say"] = right
            if (short := pointed(line["say"], " ".join(l["say"] for l in lines[:n]), self.steps)) != line["say"]:
                checked[:] = [(short, p) if s == line["say"] else (s, p) for s, p in checked]
                line["say"] = short
        for first, two in zip(lines, lines[1:]):  # "So ... So ..." sounds like somebody who reads a list.
            begins = re.match(r"(so|but|now|then|and)\b,? ", two["say"], re.I)
            if begins and re.match(rf"{begins[1]}\b", first["say"], re.I) and two is not lines[-1] and "?" not in two["say"]:
                short = two["say"][begins.end():]
                checked[:] = [(short[:1].upper() + short[1:], p) if s == two["say"] else (s, p) for s, p in checked]
                two["say"] = short[:1].upper() + short[1:]
        if len(lines) > 4 and self.ends(lines) and (twice := next((n for n in range(len(lines) - 2, 1, -1) if "?" not in lines[n]["say"] and echoes(lines[-1]["say"], lines[n]["say"])), 0)):
            # The end says again what was just told. The one of the two that closes the story stays.
            gone = lines.pop(twice)["say"]
            self.diary.append(f"- The end says that again: {gone}")
            checked[:] = [(s, p) for s, p in checked if s != gone]
        if len(lines) > 4 and self.steps and self.ends(lines) and retells(lines[-1]["say"], [l["say"] for l in lines[:-1]], self.steps, asked):
            gone = lines.pop()["say"]
            self.diary.append(f"- The end only told again how it goes: {gone}")
            checked[:] = [(s, p) for s, p in checked if s != gone]
        payoff = ""
        if len(lines) > 3 and (fact := untold([l["say"] for l in lines], self.steps, asked)) and not any(self.same(fact, l["say"]) and (not re.search(r"\bbut\b", fact) or CONTRAST.search(l["say"])) for l in lines):
            lead = "" if LINKED.match(fact) else SECRETS[sum(map(ord, fact)) % len(SECRETS)]
            payoff = lead + (fact[:1].lower() + fact[1:] if lead and (re.match(r"(?:an?|the|your|you|it|its|in|on|if|when|most|some|every|no|there|their|they|and|because)\b", fact, re.I) or re.search(rf"[\w,] {re.escape(fact.split()[0].lower().rstrip('s'))}", f"{asked} {self.steps}")) else fact)
            lines.insert(len(lines) - self.ends(lines), {"say": payoff, "show": lines[-1]["show"], "ok": True})
            checked.append((payoff, {"ok": True, "copied": fact, "where": STORYBOOK if self.card else COMMON}))
            self.diary.append(f"- What most people do not know was missing: {payoff}")
        if len(lines) > 4 and self.steps and self.ends(lines) and self.astray(lines[-1]["say"]):  # The end is what one remembers. It may not say something else than the film.
            wrong = lines.pop()["say"]
            checked[:] = [(s, p) for s, p in checked if s != wrong]
            right = " ".join(self.ask(ROLE, ANSWERS.format(question=self.question, steps=self.steps), shorts.LINE)["say"].split())
            right = "" if self.astray(right) else right
            self.diary.append(f"- The end does not answer the question: {wrong}\n  The answer: {right}")
        else:
            right = ""
        closed = False
        if len(lines) > 4 and self.steps and "?" in lines[-1]["say"]:  # It stopped with a question, and nobody answered.
            surprise = self.steps.splitlines()[-1].lstrip("- ")
            about = stories.telling(surprise) - stories.telling(f"{self.question} {' '.join(l['say'] for l in lines[:-1])}")
            if stories.telling(lines[-1]["say"]) & about and (proof := self.holds(surprise, lines[-1]["say"])[0]):  # "What if the shell had a crack?" The last fact knows.
                lines.append({"say": surprise, "show": lines[-1]["show"], "ok": True})
                checked.append((surprise, proof))
                self.diary.append(f"- It ended with a question. Now it is answered: {surprise}")
                closed = True
            else:
                self.diary.append(f"- It ended with a question, and that is no end: {lines.pop()['say']}")
        if len(lines) > 3 and not closed and not self.ends(lines):  # Without an end, it just stops.
            end = " ".join(self.ask(ROLE, (f"The answer, which the last line has to give: {right}\n\n" if right else "") + END.format(question=self.question, lines="\n".join(l["say"] for l in lines), asked=RIDDLE["question"], first=RIDDLE["lines"][0], last=RIDDLE["lines"][-1]), shorts.LINE)["say"].split())
            end = stray(end, f"{asked} {self.steps} {' '.join(l['say'] for l in lines)}")
            borrowed = stories.telling(end) & (stories.telling(" ".join(RIDDLE["lines"])) - stories.telling(" ".join(l["say"] for l in lines)) - stories.telling("relax going might"))
            if len(borrowed) < 2 and not any(shorts.repeats(end, l["say"]) for l in lines) and not (right and self.astray(end)) and not retells(end, [l["say"] for l in lines], self.steps, asked) and (proof := self.holds(end, lines[-1]["say"])[0]):
                lines.append({"say": end, "show": lines[0]["show"], "ok": True})
                checked.append((end, proof))
            elif right and (proof := self.holds(right, lines[-1]["say"])[0]):  # Plain, but true.
                lines.append({"say": right if LINKED.match(right) else "So " + right[:1].lower() + right[1:], "show": lines[0]["show"], "ok": True})
                checked.append((lines[-1]["say"], proof))
        if len(lines) < max(4, count * 0.6):
            self.question = self.steps = ""
            return super().tell(topic, seconds, facts) if facts else None
        script = {"title": " ".join(pack["d_title"].split()).strip('."')[:100], "caption": pack["e_post"].strip(), "hashtags": pack["f_hashtags"], "lines": lines}
        for part, instead in (("title", lines[0]["say"].rstrip(".")[:100]), ("caption", f"{lines[0]['say']} {self.question}")):
            proof = self.holds(script[part])[0] if script[part] else None
            if proof:
                checked.append((script[part], proof))
            else:
                script[part] = instead
        self.checked, self.doubts, self.sure = checked, [], True
        if common := [say for say, proof in checked if proof["where"] == COMMON]:
            self.notes.append(f"{len(common)} of {len(checked)} lines are common knowledge that no source I read says in these words. facts.txt shows which.")
        return script

    def from_the_book(self, steps):
        """A story of the storybook has its beginning, its turns and its end. He tells it line by line in his own words, and where he loses a fact or makes one up, the line stays as it was written."""
        surprise, question = steps[-1], f"So {self.question[:1].lower()}{self.question[1:].rstrip('?.')}?"
        lead = "" if LINKED.match(surprise) or re.match(r"\w+ (?:19|20)\d\d\b", surprise) else SECRETS[sum(map(ord, surprise)) % len(SECRETS)]
        small = re.match(r"(?:an?|the|your|you|it|its|in|on|if|when|most|some|every|no|there|their|they|and|because|out|only|all|people|courts|bread|somebody|after|do|put|pressed|without|today)\b", surprise, re.I)
        book = [self.card["moment"], question, *steps[:-1], lead + (surprise[:1].lower() + surprise[1:] if lead and small else surprise), self.card["end"]]
        self.shape = SHAPES[kind := self.kind(steps)]
        self.box.tell("3. Telling it in his own words.")
        story, told = " ".join([self.topic, *book]), []
        his = self.ask(ROLE.split(" You do each")[0], RETELL.format(lines="\n".join(f"{n}. {s}" for n, s in enumerate(book, 1)), most=max(len(s.split()) for s in book)),
                       cartoon.form(lines=cartoon.rows({"type": "string", "maxLength": 190}, len(book), len(book))), steady=False)["lines"]
        self.diary = [f"Kind of story: {kind}, from the storybook", ""]
        for number, old in enumerate(book):
            near = [" ".join(unpointed(" ".join(s.split())).split()) for s in his[max(0, number - 2):number + 3]]  # He sometimes slips by a line.
            new = next((s for s in near if faithful(s, old, story, told[-1] if told else "")), his[number] if number < len(his) else "")
            keeps = 1 < number < len(book) - 1 and faithful(new, old, story, told[-1])  # The first moment, the question and the end stay as they are: with them the story stands or falls.
            say = new if keeps else old
            begins = re.match(r"(so|but|now|then|and)\b,? ", say, re.I)
            if begins and told and re.match(rf"{begins[1]}\b", told[-1], re.I) and number < len(book) - 1:
                say = say[begins.end():][:1].upper() + say[begins.end():][1:]
            told.append(say)
            self.diary.append(f"{number + 1}. {say}" + ("" if keeps or new in ("", old) or not 1 < number < len(book) - 1 else f"\n   As it is written. He had said: {new}"))
        text = {"type": "string", "maxLength": 130}
        pack = self.ask(ROLE, PACK.format(lines="\n".join(f"{n}. {s}" for n, s in enumerate(told, 1)), count=len(told)), cartoon.form(
            a_shows={**cartoon.rows({"type": "string", "maxLength": 40}, len(told), len(told))}, d_title=text, e_post={"type": "string", "maxLength": 260}, f_hashtags=cartoon.rows(text, 3, 5)))
        shows = [*pack["a_shows"], *[""] * len(told)]
        script = {"title": " ".join(pack["d_title"].split()).strip('."')[:100], "caption": pack["e_post"].strip(), "hashtags": pack["f_hashtags"], "lines": [{"show": show, "ok": True, "say": say} for say, show in zip(told, shows)]}
        self.checked, self.doubts, self.sure = [(say, {"ok": True, "copied": old, "where": STORYBOOK}) for say, old in zip(told, book) if "?" not in say], [], True
        for part, instead in (("title", self.question), ("caption", f"{told[0]} {self.question}")):
            if not script[part] or stories.telling(script[part]) - stories.telling(story):  # Also here only what is in the story.
                script[part] = instead
        return script

    def told(self, count, steps, moment):
        """The lines of the story, told in the shape that suits the question. He tells it three times, and what holds together best is taken."""
        kind = self.kind(steps)
        self.shape = SHAPES[kind]
        request = STORY.format(count=count, beats="\n".join(f"{n}. {b}" for n, b in enumerate(self.shape["beats"], 1)), asked=self.shape["question"], example="\n".join(self.shape["lines"]),
                               steps="\n".join(f"- {s}" for s in steps[:-1]), surprise=steps[-1], moment=moment, question=self.question)
        tries = []
        self.box.tell("3. Planning the scenes.")
        self.scenes = storyboard.planned(self, count, steps, moment)
        only = f"Only the {count} lines"
        for number in range(1, DRAFTS + 1):
            self._go_on()
            self.box.tell(f"3. Telling the story, try {number} of {DRAFTS}.")
            # Once he tells it freely, and otherwise along his plan. Now this is better, now that.
            along = request.replace(only, storyboard.told(self.scenes) + only) if self.scenes and number > 1 else request
            says = self.spoken_lines(self.ask(ROLE.split(" You do each")[0], along, None, steady=False), count + 3)
            if kind == "legend" and len(kept := [s for s in says if not NOT_REAL.search(s)]) > 3:  # Who tells a legend does not call it nonsense in the middle.
                says = kept
            if len(kept := [s for s in says if not takes_back(self.question, s)]) > 3:
                says = kept
            tries.append(says)
        grips = [self.grip(says) for says in tries]
        best = grips.index(max(grips))
        self.diary = [f"Kind of story: {next(name for name, shape in SHAPES.items() if shape is self.shape)}"]
        if self.scenes:
            self.diary += ["\nWhat he planned to show:", *(f"{n}. {does} ({new})" for n, (_, does, new) in enumerate(self.scenes, 1))]
        for number, (says, grip) in enumerate(zip(tries, grips), 1):
            self.diary += [f"\nTry {number}, hangs together {grip:.2f}{', TAKEN' if number - 1 == best else ''}:", *says]
        self.diary.append("\nWhat the checks changed:")
        return tries[best]

    old = False  # Whether the story happens long ago.

    def fabled(self):
        """Whether it is about a creature that lives only in old stories."""
        return bool(LEGEND.search(f"{self.topic} {self.question}"))

    def goes(self, place, before):
        """The place his model named, if it is an everyday one or a line speaks of it. A film about lightning went to an ancient city, which no line speaks of."""
        spots = [p for p in getattr(self, "spots", ()) if p not in INNER]
        return place if place in (*cartoon.PLACES, *INNER, *spots) else (before or {}).get("place") or next(iter(spots), "street")

    def stays(self):
        """Whether it happens in one place until another one is told: a legend does, and a story whose card knows its place."""
        return self.fabled() or bool(self.card.get("home"))

    def kind(self, steps):
        """Which shape suits the question. What a program can see is not asked: a small model told "nobody knows why" about an onion."""
        asked = f"{self.topic} {self.question}"
        if known := dict(BOOK["ideas"]).get(card_of(self.topic)):
            return known
        if re.match(r"\W*who\b", self.question, re.I) and not PAST.search(asked):
            return "case"
        if self.fabled():
            return "legend"
        clues = {"legend": LEGEND, "mystery": PAST, "case": TROUBLE, "invention": MADE}
        left = {name: shape for name, shape in SHAPES.items() if name not in clues or clues[name].search(asked)}
        if len(left) == 1:
            return next(iter(left))
        return self.ask(ROLE, f"A short film answers: {self.question}\nHow it really goes: {' '.join(steps)}\n\nWhich kind of story is that?\n"
                        + "\n".join(f'- "{name}": {shape["when"]}, such as: {shape["question"]}' for name, shape in left.items()), cartoon.form(kind=[*left]))["kind"]

    def grip(self, says):
        """How well a telling holds somebody, counted, because a small model likes everything it wrote."""
        if len(says) < 4:
            return 0
        known = stories.telling(f"{self.question} {self.steps} {self.topic}")
        borrowed = stories.telling(" ".join(self.shape["lines"])) - known  # Another film's things have no business here.
        taken = len(stories.telling(" ".join(says)) & borrowed) / max(1, len(borrowed))
        shown = {shorts.bare(s) for l in self.shape["lines"] for s in shorts.split_script(l) if len(s.split()) > 2 and not s.endswith("?")}
        shown |= {shorts.bare(s) for s in self.steps.splitlines()}  # A step is what the line is about, not how one tells it.
        copied = sum(shorts.bare(s) in shown for l in says for s in {l, *shorts.split_script(l)})
        hard = len(HARD.findall(" ".join(says)))
        seen = sum(bool(built(plain(s)[0]) or art.subjects(plain(s)[0])) for s in says) / len(says)  # What nobody can draw is dull to look at.
        parts = [stories.telling(s) for s in self.steps.splitlines()]  # It has to tell how it goes, and not whatever else comes to mind.
        fits = [max(range(len(says)), key=lambda n: len(p & stories.telling(says[n]))) for p in parts]  # Each step in a line of its own. One line that mixes three of them tells none.
        told = len({n for n, p in zip(fits, parts) if len(p & stories.telling(says[n])) > 1}) / max(1, min(len(parts), len(says)))
        compared = sum(len(re.findall(r"\blike an?\b|\bas if\b", s, re.I)) for s in says)
        return (stories.soundness(" ".join(s if s[-1] in ".!?" else s + "." for s in says)) + .2 * bool(re.search(r"\byou", says[0], re.I)) + .1 * any("?" in s for s in says[1:len(says) // 2 + 1])
                + .3 * sum(bool(LINKED.match(s)) for s in says[1:]) / (len(says) - 1) + .1 * self.ends([{"say": s} for s in says]) + .2 * seen + .6 * told - 1.5 * taken - .15 * copied - .1 * max(0, compared - 3) - .15 * hard - .12 * max(0, sum(bool(LOOK_THERE.match(s)) for s in says) - 1) - .05 * max(0, 8 - len(says))
                - .12 * len(unheard(says, self.steps, f"{self.topic} {self.question}")) - .15 * sum(any(n < len(says) - 1 and self.same(s, o) or echoes(s, o) for o in says[:n]) for n, s in enumerate(says)) - .15 * sum(bool(EMPTY.fullmatch(s)) for l in says for s in shorts.split_script(l)))

    def same(self, say, other):
        """Whether a line tells what another one tells, in whatever order. It takes the thread away if the end is told in the middle."""
        say, other = (NOT_SO.sub("", s) for s in (say, other))  # "Some eggs were real, not pretending to be griffins" tells no more than "some eggs were real".
        one, two = (stories.telling(s) - TURN for s in (say, other))
        return shorts.repeats(say, other) or len(one & two) > 2 and len(one & two) >= .6 * min(len(one), len(two))

    def ends(self, lines):
        """Whether the last line closes the story. That it names the same thing again says nothing: every line does. A question closes nothing."""
        return "?" not in lines[-1]["say"] and bool(re.match(r"(so|and that|next time|now you|case closed|there)\b|but\b.*\bstill\b", lines[-1]["say"], re.I)
                    or re.match(r"now\b", lines[-1]["say"], re.I) and len(stories.telling(lines[-1]["say"]) & stories.telling(lines[0]["say"])) > 1)

    def join(self, lines, checked):
        """Lines that have nothing to do with what was said before are tied to it. Checking takes lines out, and then the next one hangs in the air."""
        for n in range(len(lines) - 2, 1, -1):  # What was told already is not told again, except at the end.
            if any(self.same(lines[n]["say"], l["say"]) or echoes(lines[n]["say"], l["say"]) for l in lines[:n]) and "?" not in lines[n]["say"]:
                gone = lines.pop(n)["say"]
                self.diary.append(f"- Said already: {gone}")
                checked[:] = [(s, p) for s, p in checked if s != gone]
        for n in range(2, len(lines)):
            say, before = lines[n]["say"], [l["say"] for l in lines[:n]]
            if LINKED.match(say) or stories.telling(say) & stories.telling(" ".join(before[-2:])) or "?" in say:
                continue
            if "?" in before[-1] and any(len(stories.telling(say) & stories.telling(step)) > 1 for step in self.steps.splitlines()):  # It answers what was just asked.
                continue
            self._go_on()
            new = " ".join(self.ask(ROLE, LINK.format(question=self.question, lines="\n".join(f"{k}. {l['say']}" for k, l in enumerate(lines, 1)), number=n + 1, before=n, say=say), shorts.LINE)["say"].split())
            if new and not any(shorts.repeats(new, l["say"]) for k, l in enumerate(lines) if k != n) and (proof := self.holds(new, before[-1])[0]):
                checked[:] = [(new, proof) if s == say else (s, p) for s, p in checked]
                self.diary.append(f"- Came out of nowhere: {say}\n  Instead: {new}")
                lines[n]["say"] = new

    def tidy(self, say, began):
        """Without what a small model hangs on to a line to make it sound clever: "even though the fridge is still warm", in a film without a fridge."""
        if self.shape is not SHAPES["case"]:
            say = re.sub(r"^case closed[.!:,]\s*(?=\w)", "", say, flags=re.I)
        say = " ".join(left) if (left := [s for s in shorts.split_script(say) if not EMPTY.fullmatch(s)]) and len(left) < len(shorts.split_script(say)) else say
        if tail := ASIDE.search(say):
            known = stories.telling(f"{self.question} {self.steps} {self.topic} {began}")
            if not re.search(r"\byou\b", tail[0], re.I) and stories.telling(tail[1]) - known and len(say[:tail.start()].split()) > 4:
                say = say[:tail.start()] + "."
        return say[:1].upper() + say[1:]

    def spoken_lines(self, told, most):
        """What he told, one line for each picture."""
        says, shown = [], {shorts.bare(part) for shape in SHAPES.values() for l in shape["lines"] for part in (l, *shorts.split_script(l)) if len(part.split()) > 4}
        for line in told.replace("**", "").splitlines():
            line = re.sub(r"^\W*(line )?\d+\s*[.:)]\s*|^[-*\u2022]\s*", "", line.strip(), flags=re.I).strip().strip('"')
            line = unpointed(line)
            half = shorts.split_script(line)
            for say in [line] if len(line) <= 130 or len(half) < 2 else [" ".join(half[:len(half) // 2]), " ".join(half[len(half) // 2:])]:
                if re.search(r"\w", say) and not any(shorts.repeats(say, known) for known in says) and shorts.bare(say) not in shown:
                    says.append(say)
        return says[:most - 1] + says[-1:] if len(says) > most else says

    def near(self, say, most=4):
        """The sentences of the sources that have most to do with this line, in their own order. Words that are rare in the sources count for more."""
        known = [(name, s) for name, text in self.whole or self.sources for s in shorts.split_script(text) if 30 <= len(s) <= 420 and s[0].isalnum()]
        stems = [{shorts.stem(w) for w in shorts.words(s)} for _, s in known]
        rare = {w: 1 / (1 + sum(w in s for s in stems)) for w in {shorts.stem(w) for w in shorts.words(say)}}
        some = [n for n in range(len(known)) if len(stems[n] & set(rare)) > 1]  # One word in common is not about the same.
        best = sorted(some, key=lambda n: -sum(v for w, v in rare.items() if w in stems[n]))[:most]
        return "\n".join(known[n][1] for n in sorted(best))

    def plays(self, say):
        """Whether a line only plays: "I'm a detective, and I've got three suspects." Checked like a fact, it was replaced by one, and the story was gone.
        A program decides it, because a small model calls anything a joke that is wrong. A line that names a part of how it works is always checked."""
        if self.steps and BELIEF.match(say) and len(shorts.split_script(say)) == 1:  # The wrong guess at the beginning. It has to be wrong.
            return True
        parts = stories.telling(self.steps) - stories.telling(f"{self.question} {self.topic}")
        return bool(self.steps and SOMEBODY.search(say) and not COUNTED.search(say) and not stories.telling(say) & parts)

    def holds(self, say, before=""):
        """(what the line rests on, "") or (None, how it really is)."""
        if self.plays(say):
            return {"ok": True, "copied": "It claims nothing.", "where": JOKE}, ""
        notes = self.near(say)
        found = self.ask("You check the sentences of a science show for children.", (FITS if self.steps else TRUTH).format(
            say=say, steps=self.steps, before=f'They just said: "{before}"\n' if before else "", notes=f"What sources say:\n{notes}\n\n" if notes else ""),
            cartoon.form(a_how={"type": "string", "maxLength": 160}, b_true=["yes", "no"]))
        if found["b_true"] == "no" and not agrees(say, found["a_how"]):
            return None, found["a_how"]
        for sentence in notes.split("\n") if notes else ():
            if not shorts.new_words(say, sentence, sentence):  # A source says it in nearly the same words.
                return {"ok": True, "copied": sentence, "where": next((name for name, text in self.whole or self.sources if sentence[:60] in text), "The sources")}, ""
        for asked in () if self.card else denials(say):  # He calls a wrong sentence true, but he knows the answer when he is asked plainly.
            known = self.ask("You answer for the real world.", f'{asked} "a_fact": the plain fact in at most 8 words. "b_answer": yes or no.', cartoon.form(a_fact={"type": "string", "maxLength": 80}, b_answer=["yes", "no"]))
            if known["b_answer"] == "yes":
                return None, known["a_fact"]
        if any(n not in shorts.bare(f"{notes} {self.steps if self.card else ''}").split() for n in COUNTED.findall(say.lower())):  # A number is quickly made up.
            return None, NO_NUMBER
        return {"ok": True, "copied": found["a_how"], "where": STORYBOOK if self.card else COMMON}, ""

    def astray(self, end):
        """Whether the last line gives another reason than the film, or denies what the film showed: "The egg hatches because a griffin never existed."
        The program compares the words, because a small model finds every end right."""
        steps = self.steps.splitlines()[:-1]  # The last one is the surprise, and that is no reason.
        known, asked = stories.telling(" ".join(steps)), stories.telling(self.question)
        if DENIED.search(end) and len(stories.telling(end) & asked) > 1 and not DENIED.search(f"{self.question} {' '.join(steps)}"):
            return True
        why = REASON.search(end)
        words = stories.telling(next(filter(None, why.groups()))) if why else set()
        return bool(words) and not words & (known - asked - TALES)  # One thing that did it is enough: "because the steam has nowhere else to go".

    def report(self):
        text = shorts.Line.report(self)
        return text.replace(shorts.CONFIRMED, CHECKED, 1) if any(result["where"] == COMMON for _, result in self.checked) else text

    def covered(self, question, first):
        """The two short lines on the first picture, made of words that the film says anyway, the question itself if he finds none, or None."""
        made = self.ask(ROLE, COVER.format(question=question, first=first), cartoon.form(a_top=str, b_bottom=str))
        cover = [" ".join(re.sub(r"[^\w '%$-]", "", made[k]).split()).upper() for k in ("a_top", "b_bottom")]
        said = {w[:5] for w in shorts.bare(f"{question} {first}").split()}
        fits = all(c and len(c) <= 18 for c in cover) and all(w in AS_SAID or w in ("never", "not", "this") or w[:5] in said for w in shorts.bare(" ".join(cover)).split())
        # "WHY RED / GLOW GAS" is made of the right words and says nothing. They have to come in the order in which the question or the line has them.
        row = [w[:5] for w in shorts.bare(" ".join(cover)).split() if w not in ("never", "not", "this", "is", "it", "the", "a")]
        in_order = any(all(w in rest for w in row) for rest in (iter([w[:5] for w in shorts.bare(text).split()]) for text in (question, first)))
        if fits and in_order:
            return cover
        asked = question.upper().replace(" ACTUALLY", "").replace(" REALLY", "").split()
        halves = [[" ".join(asked[:n]), " ".join(asked[n:])] for n in range(1, len(asked))]
        return min((h for h in halves if max(map(len, h)) <= 18), key=lambda h: abs(len(h[0]) - len(h[1])), default=None)

    def board(self, lines):
        """His storyboard of the finished lines. A film is not lost without one: then the words of each line have to do."""
        self.box.tell("4. Drawing the storyboard.")
        try:
            pictures = storyboard.drawn(self, lines)
        except (RuntimeError, shorts.ShortError):
            self._go_on()
            return
        for line, picture in zip(lines, pictures):
            line["board"] = picture
        self.diary += ["\nHis storyboard:", *(f"{n}. {p['see'] or '-'}" for n, p in enumerate(pictures, 1))]

    def spans(self, say, cast):
        """[(from, to, thing)] counted in words: everything in a line that can be shown, what he drew for this film included."""
        row, there = [one(w) for w in shorts.bare(say).split()], [q for q in standing(say) if q[2] in cast]
        for name in self.drawn:
            words = [one(w) for w in shorts.bare(name).split()]
            for n in range(len(row) - len(words) + 1):
                if words and row[n:n + len(words)] == words and not any(n < b and a < n + len(words) for a, b, _ in there):
                    there.append((n, n + len(words), name))
        return sorted(there)

    def happens(self, lines, cast):
        """What every line talks about, and what happens there to which thing. "It" is what the line before was about."""
        last = ""
        told = " ".join(plain(l["say"])[0] for l in lines)
        for line in lines:
            say, board = aboard(plain(line["say"])[0], self.star), line.get("board") or {}
            line["may"] = {*line.get("named", ()), *line.get("props", ())}
            # Who "it" is, his storyboard says, or the word he wrote down for the line. Otherwise it is what the line before was about.
            meant = [thing for text in (board.get("about", ""), line.get("show", "")) if (thing := next((q[2] for q in reversed(self.spans(text, cast))), "")) and not says(say, thing)]
            last = self.star if line.get("it") and self.star in cast else next(iter(meant), last)
            events = [e for e in storyboard.read(say, self.spans(say, cast), last) if alive(e[2]) or e[1] not in ("runs", "jumps", "falls", "slides", "rolls") or not MOVER.search(say)]  # "He runs down the stairs and moves the patch to the other eye": the eye does not run.
            if not events and board.get("see"):  # The line leaves it open, and his picture says it: "it starts shooting" is corn that pops.
                events = [e for e in storyboard.read(board["see"], self.spans(board["see"], cast), last) if e[2] in line["may"] and e[3] in ("", *line["may"])
                          and not storyboard.WHOLE[e[1]].search(told) and not (e[1] not in CALM and alive(e[2]))]  # What another line tells belongs there. His picture ran ahead.
            if events:
                # What goes dark was shining before, so that one picture shows both.
                where, does, thing, other = next((e for e in events if e[1] == "goes dark" and events[0][1:3] == ("glows", e[2])), events[0])
                line["plan"] = (does, thing, other)
                line["when"] = next(iter(shorts.bare(say[where:]).split()), "") if storyboard.WHOLE[does].match(say[where:]) else ""
                line["may"] |= {thing, other} - {""}
            named = [q[2] for q in self.spans(say, cast)]
            last = last if line.get("it") else events[-1][2] if events else built(say) if built(say) in cast else named[-1] if named else last

    def props(self, lines):
        """{name: {"alive", "looks"}} and their pictures in self.drawn. Only what could be fetched is in it."""
        self.box.tell("5. Choosing the props.")
        listed = "\n".join(f"{n}. {l['say']}" for n, l in enumerate(lines, 1))
        made = self.ask(THINGS, f"The film is about: {self.topic}\n\nThe {len(lines)} lines:\n{listed}", PROPS)
        cast, animals, told = {}, art.subjects(self.topic), [(SAYING.sub(" ", say), like) for say, like in (plain(l["say"]) for l in lines)]  # "The rarest thing in the world" brings no globe.
        whole = " ".join([self.topic, *(say for say, _ in told)])
        # A film about a fridge shows a fridge. It plays where that stands, unless the lines themselves go to several places.
        named = [built(say) for say, _ in told]
        star = self.card.get("thing") and (self.card["thing"] if self.card["thing"] in BUILT else art.by_name(self.card["thing"])) or built(self.topic) or next((e for e in animals), "") or built(self.question) or next((n for n in named if n and named.count(n) > 1), "")
        if star in BUILT and self.card.get("thing") and not self.fabled() and not any(says(text, star) for text in (self.topic, self.question or "", *(say for say, _ in told))):
            # "Why do you get dizzy when you stand up?" had a chair as its star, and no line says a word about a chair. The blood is in four of them.
            heard = collections.Counter(q[2] for say, _ in told for q in {q[2]: q for q in standing(say)}.values())
            star = next((n for n, times in heard.most_common(1) if times > 2), star)
        if not self.card.get("thing") and 2 * sum(bool(role(say) or crowd(say)) for say, _ in told) >= len(told):  # A story about people has no thing that goes through all of it. He put the drum of the musicians into every picture.
            star = built(self.question) or ""
        if built(star if star.isascii() else "") in CRAFT:  # "The whole ship burned" is the airship, and nobody is at sea.
            told = [(aboard(say, star), like) for say, like in told]
        self.spots = [p for say, _ in told if (p := where(say)) and not (p == "ship deck" and star in CRAFT)]
        moves = len({*self.spots} - {*INNER}) > 1

        def fetched(name, emoji=""):
            """Whether it can be shown. If so, it is in the cast."""
            self._go_on()
            if name in BUILT:
                cast[name] = {"alive": False, "looks": name}
                if name in WILD:  # An animal is known by its painted picture, not by the solid one.
                    self.drawn[name] = realistic.art(realistic.find(name, loose=False))
            elif name and name not in cast and (grown := young(name)):
                if file := realistic.find(grown, self.box.home, loose=False):
                    cast[name], self.drawn[name] = {"alive": False, "looks": name}, realistic.art(file)
            elif name and name not in cast and (file := self.fresh_thing(name, name) or realistic.find(name, self.box.home, loose=False)):
                cast[name], self.drawn[name] = {"alive": False, "looks": name}, realistic.art(file)
            elif name and emoji and name not in cast and (file := art.still(self.box.home / "art", emoji, self.box.online)):
                cast[name] = {"alive": False, "looks": name}
                kind = "svg+xml" if file.suffix == ".svg" else file.suffix[1:]
                self.drawn[name] = {"art": f"data:image/{kind};base64,{base64.b64encode(file.read_bytes()).decode()}"}
            return name in cast

        def called(emoji):
            return unicodedata.name(emoji[0], "").lower()

        self.star = (star if star.isascii() else called(star)) if star else ""  # The name of a thing, solid or painted, or the emoji of an animal.
        self.count = {}  # How many there are of a thing, as the story has told.
        if not fetched(self.star, star):
            self.star = ""
        self.old = bool(AGE.search(whole))
        asked = next((p for text in (self.question or "", self.topic) if (p := where(text)) and p not in INNER), "")  # "Why do we eat popcorn at the movies?" played in a kitchen, because popcorn belongs there.
        often = next((p for p in self.spots if p not in INNER and self.spots.count(p) > 1), "")
        self.home = "" if moves and not self.stays() else self.card.get("home") or asked or often or CRAFT.get(self.star) or (self.goes if not self.fabled() else lambda place, _: place)(self.ask("You know where things belong.", HOME.format(thing=self.star or self.topic, topic=self.question or self.topic), LIVED if self.fabled() else LIVES)["b_home"], None)
        room = 1 if self.box.card_room() == 0 else NEW

        def learned(word, say):
            """The name of a thing that was looked up and drawn, or "". Nothing is put in its place."""
            nonlocal room
            if not word or not says(say, word) or NO_THING.search(word):
                return ""
            try:
                entry = self.words.learn(word, self.question or self.topic)
                if not entry or not entry["seen"]:  # An idea, or nobody has a picture of it.
                    return ""
                name = entry["word"]
                if name not in cast:
                    if not entry["drawn"]:
                        if not room or not self.box.online:
                            return ""
                        room -= 1
                    art_ = self.words.drawing(entry).read_bytes()
                    cast[name], self.drawn[name] = {"alive": False, "looks": name}, {"own": True, "art": f"data:image/png;base64,{base64.b64encode(art_).decode()}"}
                return name
            except (RuntimeError, web.WebError, paint.PaintError, likeness.LikenessError, addons.AddonError, OSError) as exc:
                self._go_on()  # Stopped by the user.
                self.notes.append(f"{word} is not in the film, because it could not be looked up or drawn. {exc}")
                return ""

        def seen(word, say):
            """The name of a thing that a line names and that can be shown, or ""."""
            word = wordbook.tidy(word)
            if not word or not says(say, word) or HUMAN.search(word) or SEASON.search(word):
                return ""
            if built(word) or fetched(word):
                return built(word) or word
            emoji = art.by_name(word)
            return called(emoji) if emoji and not PERSON.match(emoji) and says(word, called(emoji)) and fetched(called(emoji), emoji) else learned(word, say)

        # Everything that a line names is seen in it. What several lines talk about is looked up first, because not all can be drawn.
        names = [[w for w in row if isinstance(w, str)] for row in made.get("a_things", [])[:len(lines)]]
        names += [[] for _ in lines[len(names):]]
        often = [wordbook.tidy(w) for row in names for w in row]
        # What stands in his storyboard belongs there as well, if the film has talked about it by then. That is how "it" gets a picture.
        boards = [[w for w in (b.get("about", ""), *b.get("also", ())) if w] for b in (l.get("board") or {} for l in lines)]
        so_far = [" ".join(say for say, _ in told[:n + 1]) for n in range(len(told))]
        often += [wordbook.tidy(w) for row in boards for w in row]
        there = {(n, w): seen(w, told[n][0]) for n, w in sorted(((n, w) for n, row in enumerate(names) for w in row), key=lambda q: -often.count(wordbook.tidy(q[1])))}

        # A small model forgets some. An animal that a line calls by its name is there, "lions and eagles" are two.
        for n, (say, like) in enumerate(told):
            for word in dict.fromkeys(shorts.bare(say).split()):
                emoji = art.by_name(word) if len(word) > 2 else ""
                if emoji and ord(emoji[0]) in art.ANIMALS and one(called(emoji).split()[0]) == one(word) and word not in shorts.bare(like).split() and not any(says(word, w) for w in names[n]):
                    names[n].append(name := called(emoji).split()[0])
                    there[n, name] = seen(name, say)
        drew = {(n, w): seen(w, so_far[n]) for n, row in enumerate(boards) for w in row}
        about = self.question or self.topic
        topic = headed(self.spans(about, {q[2] for q in standing(about)}))

        talk = False  # Whether the film is talking about its star, so that "it" means that one.
        for number, (line, (say, like)) in enumerate(zip(lines, told)):
            own = [thing for a, b, thing in sorted(standing(say)) if shorts.bare(say).split()[a:b] != ["heat"]]
            own = list(dict.fromkeys(n for n in [*own, *(there.get((number, w), "") for w in names[number]), *(q[2] for q in self.spans(say, cast) if q[2] in self.drawn)] if n and fetched(n)))
            if parts := self.star and MIXED.search(say):  # "It is half eagle and half lion": that is one griffin, and no eagle beside a lion.
                own = [self.star, *(n for n in own if n != self.star and not says(parts[0], n))]
            gone = unseen(say, dict.fromkeys([*own, *drew.values(), self.star]) if own else (), topic)
            own = [n for n in own if n not in gone] or own
            gone -= set(own)
            line["named"] = own
            wanted = [e for t in (made["lines"][number] if number < len(made["lines"]) else []) for e in art.EMOJI.findall(t) if not PERSON.match(e)][:2]
            # "Like a dog that barks" brings no dog. It would lie beside the phone for one picture, and be gone in the next.
            wanted = [e for e in wanted if not like or shorts.new_words(called(e).split()[0], like, like)]
            show = line.get("show", "") if not like or not shorts.new_words(line.get("show", ""), say, say) else ""
            solid = built(show) or built(say)
            # Only what the film talks about, never what a word of it brings to mind.
            chosen = [e for e in [*art.cast(wanted, say, animals), *([] if solid else filter(None, [art.by_name(show)]))] if says(whole, called(e)) or e in animals]
            pairs = ([(solid, "")] if solid else []) + [(built(called(e)) or called(e), e) for e in chosen]
            first = [built(show)] if built(show) in own and built(show) not in gone else []  # What the line is about goes before what else it names.
            if not built(show) and not any(says(show, name) for name, _ in pairs) and (new := learned(wordbook.tidy(show), say)):
                pairs.insert(0, (new, ""))
                first = [new] if new not in gone else []
            found = dict.fromkeys(name for name, emoji in pairs if name not in gone and fetched(name, emoji) and not (parts and name != self.star and says(parts[0], name)))
            # The one that the film is about comes first where it is named, or where nothing is. Otherwise the picture shows what is told, and not the same egg again.
            named = own or any(says(say, name) for name in found)
            mine = [n for n in dict.fromkeys(drew[number, w] for w in boards[number]) if n and n not in own and n not in gone and fetched(n)]
            meant = talk and MEANT.search(say)
            it = bool(meant) and not any(says(say[:meant.start()], name) for name in own)  # "The spider wraps the fly and eats it": that is the fly.
            talk = self.star in own or it or say.endswith("?") or talk and not own
            line["it"] = it
            if not named and mine and not say.endswith("?"):  # "It pushes them until they get hot" names nothing, and his storyboard knows what "it" is.
                line["props"] = list(dict.fromkeys([*([self.star] if it and self.star else []), *mine, *([self.star] if self.star else [])]))
                continue
            lead = [self.star] if self.star and self.star not in gone and (not named or self.star in own or it or say.endswith("?")) else []
            line["props"] = list(dict.fromkeys([*lead, *first, *own, *found, *mine])) or ([self.star] if self.star else [])
        self.happens(lines, cast)
        return cast

    def direct(self, lines, cast):
        self.taken = []  # The shots so far, so that he knows what was seen already.
        shots = super().direct(lines, cast)
        self.box.tell("5. Comparing every picture with its line.")
        put_right = storyboard.check(shots, lines, bool(schemes.of(self.style)), schemes.HUGE)
        shots = self.steady(shots, lines)
        if put_right := put_right + storyboard.fresh(shots, schemes.HUGE):
            self.diary += ["\nHe compared every picture with its line, and put right:", *put_right]
        return Film.down(self, self.hands(shots, lines), lines)

    def exact(self, shot, say, shots):
        """The thing as this line means it: into a wheel of cheese, and not into the wheel of a cart."""
        words, found, star = [one(w) for w in shorts.bare(say).split()], standing(say), getattr(self, "star", "")
        for part in ("thing", "also"):
            for a, b, name in found:
                if shot[part] and shot[part] != name and CALLED.get(tuple(words[a:b])) == shot[part] and shot[part] not in {q[2] for q in found}:
                    shot[part] = name
                    shot.pop("im", None)
        gone = unseen(say, (shot["thing"], shot["also"]))
        if shot["also"] in gone:  # "It has no teeth."
            shot["also"] = ""
        elif shot["thing"] in gone and shot["also"]:
            shot.update(thing=shot["also"], also="", thing_does="sits", many=0)
            shot.pop("im", None)
        if (who := SUBJECT.match(say)) and (about := built(who[1])) and about != shot["thing"] == star and shot["also"] == about and not any(q[2] == star for q in found):
            shot.update(thing=about, also="", thing_does="sits", many=0)  # "The fridge slows them down" is about the fridge.
        if tic(say) and shot["thing"] and shot["thing"] not in {q[2] for q in found} and shot["who"] != "nobody":  # Nobody holds the nose because of a sink.
            shot["thing"], shot["also"] = star if any(s["thing"] == star for s in shots if s is not shot) else "", ""
        if shot["also"] and storyboard.DONE.match(shot["thing"]) and set(shot["thing"].split()[1:]) & set(shot["also"].split()) or shot["also"] and storyboard.DONE.match(shot["also"]) and set(shot["also"].split()[1:]) & set(shot["thing"].split()):
            shot["also"] = ""  # An open fridge does not stand beside the same fridge.

    def hands(self, shots, lines):
        """Whoever drinks has the glass in the hand, and whoever lies on the couch is on it. This comes last, so that nothing takes it away again."""
        home, last = next((s["place"] for s in shots if s["place"] not in INNER), ""), ""
        for shot, line in zip(shots, lines):
            say, _ = plain(line["say"])
            Film.exact(self, shot, say, shots)
            own = list(dict.fromkeys(q[2] for q in standing(say)))
            if (one_ := its(say, getattr(self, "star", ""), own)) and not [w for w in shot.get("folk") or () if w != "you"] and (shot["place"] not in INNER or home) and shot["thing_does"] != CUT and (
                    shot["who"] != "nobody" or shot["thing"] in OF_ONE or shot["also"] in OF_ONE or re.match(r"(?:\w+,? ){0,2}its?\b", say, re.I) and one_[0] not in (shot["thing"], shot["also"])):
                shot.update(who="nobody", does="stands", place=home if shot["place"] in INNER else shot["place"], thing_does=moves(say) or (shot["thing_does"] if shot["thing"] == one_[0] else "sits"), thing=one_[0], also=one_[1], many=0 if shot["thing"] != one_[0] else shot["many"], size="big")
                shot.pop("im", None)
                continue
            (does, held), on = hand(say, own), next((n for n in own if seat(say, n)), "")
            if (does or on) and not [w for w in shot.get("folk") or () if w != "you"] and not tic(say) and (shot["place"] not in INNER or home):
                shot.update(who=last or "you" if shot["who"] == "nobody" else shot["who"], place=home if shot["place"] in INNER else shot["place"], thing=held or on, also="", thing_does="sits", many=0, does=does or ("sleeps" if seat(say, on) == "lies" else "sits down"), size="big")
                shot.pop("im", None)
                if does in ("pours", "writes") and (into := re.search(r"\b(?:into|in|down|on|onto|over) (.+)", say)):  # One sees where it goes.
                    shot["also"] = next((q[2] for q in standing(into[1]) if q[2] != held), "")
                if does == "cuts":
                    shot["also"] = next(n for n in own if n in FOODS)
                if not does:
                    shot["on"] = seat(say, on)
            elif (goes := gait(say)) and not [w for w in shot.get("folk") or () if w != "you"] and not tic(say) and shot["thing_does"] != CUT and (shot["place"] not in INNER or home):  # "You walk a few steps" showed a drop of sweat.
                shot.update(who=last or "you" if shot["who"] == "nobody" else shot["who"], place=home if shot["place"] in INNER else shot["place"], does=goes)
                if shot["thing"] not in own:
                    shot.update(thing="", also="", thing_does="sits", many=0)
                    shot.pop("im", None)
            elif tic(say) == "wakes up" and not own and shot["who"] != "nobody" and shot["place"] in ("bedroom", "living room", "kitchen", "bathroom", "hospital"):  # One wakes up in a bed.
                shot.update(place="hospital" if shot["place"] == "hospital" else "bedroom", thing="hospital bed" if shot["place"] == "hospital" else "bed", also="", thing_does="sits", many=0, on="lies", does="wakes up", size="big")
                shot.pop("im", None)
            if tic(say) and shot["who"] == "nobody" and shot["place"] not in INNER and shot["thing_does"] != CUT:  # "And take a deep breath" had lungs in a kitchen.
                shot.update(who=last or "you", does=tic(say), feels=FACE.get(tic(say), shot.get("feels", "calm")))
            if shot["also"] in SHOWN.get(tic(say), ()) and shot["does"] == tic(say) and shot["thing_does"] != CUT:
                shot["also"] = ""
            if shot["thing"] in SHOWN.get(tic(say), ()) and shot["does"] == tic(say) and shot["thing_does"] != CUT:
                shot.update(thing=shot["also"], also="", thing_does="sits", many=0)
            last = shot["who"] if shot["who"] not in ("nobody", "you") else last
        return shots

    def down(self, shots, lines):
        """Who fell over lies there in the next pictures as well."""
        star, left = getattr(self, "star", ""), set()
        for shot, line in zip(shots, lines):
            seen, left = lying(plain(line["say"])[0], star, left)
            shot.pop("down", None)
            if seen := {name: how for name, how in seen.items() if name in (shot["thing"], shot["also"])}:
                shot["down"] = seen
                if shot["thing"] in seen and shot["thing_does"] in ("falls", "jumps", "runs", "grows"):
                    shot["thing_does"] = "sits"
            if not schemes.of(getattr(self, "style", None) or {"id": ""}) and (sizes := schemes.scales(shot["thing"], shot["also"])) and {shot["thing"], shot["also"]} & {*schemes.BEASTS}:  # A scheme gives the sizes itself.
                shot["scales"] = sizes
        return shots

    def steady(self, shots, lines):
        """Every place looks the same whenever it is seen: the same time of day, everything as big as before, and what has come stays there."""
        nights, sizes, beside, alone = {}, {}, {}, 0
        if not FLESH.search(f"{self.question} {self.topic} {self.steps} {' '.join(l['say'] for l in lines)}"):  # Crystals "inside" are inside the bread.
            outside = next((s["place"] for s in shots if s["place"] not in INNER), "nowhere")
            for n, shot in enumerate(shots):
                if shot["place"] == "inside the body":
                    shot["place"] = shots[n - 1]["place"] if n else outside
        for shot, line in zip(shots, lines):
            place, say = shot["place"], line["say"]
            alone = alone + 1 if shot["who"] == "nobody" else 0
            if alone > 2 and place not in INNER and shot["thing_does"] != CUT:  # The one who lives through it is not forgotten.
                shot.update(who="you", does="points", camera="zoom out" if shot["camera"] in cartoon.CLOSE else shot["camera"])
                alone = 0
            dark = False if MORNING.search(say) else True if EVENING.search(say) else None
            if dark is not None:
                nights = {place: dark}  # Time went by, everywhere.
            shot["night"] = nights.setdefault(place, next(iter(nights.values()), shot["night"]))
            if dark is None and DARK.search(say) and place not in INNER:
                shot["night"] = True
                if "sun" in shot["thing"].split() and shot["thing"] not in line.get("named", ()):  # "Below deck it is as dark as a cave": no sun shines there.
                    shot.update(thing="", also="", thing_does="sits", who=shot["who"] if shot["who"] != "nobody" else next((s["who"] for s in shots if s["who"] != "nobody"), "you"))
                    shot["does"] = "stands" if shot["does"] in ("falls", *schemes.HELD) else shot["does"]
            if shot["thing"] and shot["thing_does"] != CUT:
                shot["size"] = sizes.setdefault(shot["thing"], "small" if shot["size"] == "small" else "giant" if place in INNER else "big")
            if shot["also"] and shot["also"] in line.get("named", ()):  # What the line itself names is seen now, whatever else stands there.
                continue
            if shot["also"] and shot["also"] != self.star:
                beside.setdefault(place, shot["also"])
            shot["also"] = beside.get(place, "") if beside.get(place) != shot["thing"] else ""
        # With a person there, the stage puts the second thing in front of the first. Rather one thing in that place than one that is hidden or comes and goes.
        def hides(shot):
            return bool(shot["also"] and shot["who"] != "nobody" and (shot["does"] not in ("holds", "eats", "throws", "gives", "looks closely", "hugs") or shot["thing_does"] == CUT))
        own = [shot["also"] in line.get("named", ()) for shot, line in zip(shots, lines)]
        crowded = {s["place"] for s, o in zip(shots, own) if not o and hides(s)}
        for shot, line, o in zip(shots, lines, own):
            if o and hides(shot) and deed(line["say"]) and schemes.DOER.search(line["say"]):
                shot["also"] = ""  # "He runs down the stairs": he is what one wants to see.
            elif o and hides(shot) and not HUMAN.search(line["say"]):
                shot["who"] = "nobody"  # Two things that belong together tell more than somebody who points at one.
            elif o and hides(shot) and not schemes.of(self.style) or not o and shot["place"] in crowded:
                shot["also"] = ""
        return shots

    def design(self, shots, lines):
        """Every place of this film, built anew from its blueprint. The same place looks the same in all pictures of one film."""
        said, there = {}, {}
        for shot, line in zip(shots, lines):
            if shot["place"] in places.PLACES:
                said.setdefault(shot["place"], []).append(line["say"])
                there.setdefault(shot["place"], set()).update(n for n in (shot["thing"], shot["also"]) if n)
        if not said:
            return {}

        def ask(place, request, used):
            self._go_on()
            self.box.tell(f"6. Designing the {place}.")
            try:
                wish = self.ask("You design the places of a film from their blueprints. Every film gets a new one.", request, places.shape(place, cartoon.form, cartoon.rows, used))
            except (RuntimeError, shorts.ShortError):
                wish = None  # Then chance designs it. A film is not lost because of a room.
            falls = {s.get("weather") for s in shots if s["place"] == place} - {"", None}
            if falls and places.PLACES[place].get("outside"):  # In the snow it is winter, and no rain falls on snow or out of a red evening sky.
                season = (wish or {}).get("c_season")
                wish = {**(wish or {}), "d_time": "grey day", "c_season": "winter" if "snow" in falls else season if season in ("spring", "summer", "autumn") else "autumn"}
            return wish
        made = places.Rooms(self.box.home).design(said, self.question or self.topic, said, there, ask)
        self.notes += [f"I designed the {place} for this film: {plan['whose']}." for place, plan in made.items() if plan["whose"]]
        return made

    def staging(self, shots, lines):
        """An art style that is a scheme has scenes of its own. He chooses one for every line."""
        if not (scheme := schemes.of(self.style)):
            return

        def ask(number, request, form):
            self._go_on()
            self.box.tell(f"7. Staging line {number} of {len(lines)} as {self.style['title']}.")
            try:
                return self.ask(schemes.ROLE, request, form)
            except (RuntimeError, shorts.ShortError):
                return None
        told = schemes.stage(self.style, shots, lines, ask, random.Random(self.question or self.topic),
                              lambda text: built(text) or next((name for name in self.drawn if says(text, name)), ""),
                              lambda say, thing: thing not in BUILT or thing in {q[2] for q in standing(say)})
        self.diary.append("How he staged it. " + scheme["idea"] + "\n" + "\n".join(told))

    def shot(self, made, line, cast, before):
        """As in a cartoon, but the thing is one that belongs to the line, and the story may go somewhere else at any time."""
        mine, (say, _) = line.get("props") or [], plain(line["say"])
        there = BACKDROP.get(where(say, self.old) or (before["place"] if before and self.stays() else ""), ())
        if there and (kept := [n for n in mine if n not in there]):  # Up in the mountains, no small mountain stands in front of the big ones.
            mine, line["props"], line["named"] = kept, kept, [n for n in line.get("named", ()) if n not in there]
        if made["g_thing"] not in mine and mine:
            made["g_thing"] = mine[0]
        shot = super().shot(made, {**line, "say": say}, cast, before)
        if (about := built(line.get("show", ""))) in mine and set(shorts.bare(line["show"]).split()) <= set(shorts.bare(line["say"]).split()):
            shot["thing"] = about  # A line about the dryer shows the dryer, not the sock that is in it.
        elif mine and shot["thing"] not in mine:
            shot["thing"] = mine[0]
        if (who := SUBJECT.match(say)) and (one_ := built(who[1])) and one_ != shot["thing"]:  # "The fridge makes it worse" shows the fridge, although the film is about bread.
            shot["thing"], mine = one_, [*mine, one_]
            shot["does"] = "points" if shot["does"] in ("holds", "eats", "throws", "gives") else shot["does"]
        own = [n for n in line.get("named", ()) if n in mine]
        main = [s["thing"] for s in self.taken]
        if it := bool(line.get("it") and self.star in mine):  # "It climbs up the grass" shows the tick on the grass, and not grass alone.
            shot["thing"] = self.star
        if before and "?" not in say and not it and shot["thing"] in main and not (who and built(who[1]) == shot["thing"]) and (other := next(
                (n for n in sorted(own, key=lambda n: bool(at_place(say, n))) if n not in main), "") or shot["thing"] == main[-1] and next((n for n in own if n not in (shot["thing"], before.get("also"))), "")):
            shot["thing"] = other  # "Look at the big nest where an ostrich lays her egg": the egg was seen just now.
            shot["does"] = "points" if shot["does"] in ("holds", "eats", "throws", "gives") else shot["does"]
        if (head := headed(self.spans(say, cast)).get(shot["thing"])) and head in own:  # "Real ostrich eggs" are eggs. The ostrich stands beside them.
            shot["thing"] = head
        inner = made["b_place"] in INNER and INSIDE.search(say) and shot["thing"] != self.star
        stays = before["place"] if before and self.stays() and before["place"] not in INNER and (self.fabled() or not inner) else ""  # A story goes on where it was, until the next place is told.
        spot = where(say, self.old)
        if spot == "ship deck" and self.star in CRAFT:  # The beds on board of an airship stand in a cabin, and not on the runway.
            spot = "plane cabin" if re.search(r"\bon board\b.*\b(?:was|were|had|has|is|are|stood|slept|ate)\b", say, re.I) and [n for n in line.get("named", ()) if n != self.star] and CRAFT[self.star] == "airport" else ""
        shot["place"] = spot or stays or (self.home if self.home and not inner else self.goes(made["b_place"], before))
        if not role(say) and not crowd(say) and before and before.get("folk") and before["folk"] != ["you"] and not own and re.search(r"\b(they|them)\b", say, re.I):  # "They were taken to a holy place" shows them.
            shot.update({**{k: before[k] for k in ("who", "folk")}, "does": (does := deed(say) or ("walks" if re.search(r"\b(taken|went|came|left|brought|sent)\b", say) else "stands")), "folk_does": does, "thing": "", "thing_does": "sits"})
        elif not people(shot, say, own or shot["thing"] == self.star != "") and self.home and shot["who"] not in ("nobody", "you") and shot["who"] not in shorts.bare(say):
            shot["who"] = "you"  # One person to follow, from the first picture to the last.
        shot["also"] = "" if not shot["thing"] else next((name for name in [*own, *mine] if name != shot["thing"] and one(name) != one(shot["thing"])), "")
        same = {one(shot["thing"]), young(shot["thing"])} - {""}
        if count := many(say, shot["thing"]):  # "Her six piglets" are six, also when the next line calls them "the piglets".
            self.count[one(shot["thing"])] = count
        shot["many"] = count or self.count.get(one(shot["thing"]), 0) if shot["thing"] and (count or any(w != one(w) and one(w) in same for w in shorts.bare(say).split())) else 0
        shot["weather"] = weather(say, (before or {}).get("weather", "") or weather(f"{self.question or ''} {self.topic}"))
        number = LABEL.search(line["say"])  # A number is easier to keep in mind when it can be read as well.
        shot["shout"] = number[0].strip() if number and len(number[0]) <= 8 else ""
        shot["year"] = bool(YEAR.search(say)) and re.fullmatch(r"1\d{3}|20\d\d", shot["shout"]) is not None
        if shot["thing_does"] in SILLY or shot["thing_does"] == "hangs" and not storyboard.WHOLE["hangs"].search(line["say"]) or shot["thing_does"] == "floats away" and not re.search(r"\b(float|ris|rose|fl[iy]|flew|drift|lift|carr|blow)", line["say"], re.I):
            shot["thing_does"] = "sits"  # A house stays where it is.
        if shot["thing_does"] in LOUD and not re.search(LOUD[shot["thing_does"]], line["say"], re.I):
            shot["thing_does"] = "sits"  # Warm gas does not set a fridge on fire.
        if shot["thing_does"] in storyboard.NEW and not storyboard.WHOLE[shot["thing_does"]].search(say):
            shot["thing_does"] = "sits"
        if shot["thing_does"] in LOUD and not whose(say, shot["thing"], LOUD[shot["thing_does"]]) or shot["thing_does"] in ("runs", "jumps", "falls") and not whose(
                say, shot["thing"], r"\b(run|ran|roll|rac|rush|jump|hop|leap|fall|fell|drop)"):
            shot["thing_does"] = "sits"
        if not before and shot["who"] == "nobody" and re.search(r"\byou\b", say, re.I):
            shot.update(who="you", does="stands")  # What happens to "you" at the start is seen happening to somebody.
        elif before and before["who"] == shot["who"] == "nobody" and re.search(r"\byour?\b", say, re.I) and shot["place"] not in INNER:
            shot["who"] = "you"  # And later at least in every second picture.
        within = INSIDE.search(say)
        holds = sorted(standing(say[within.end():])) if within else []
        if shot["thing"] and INSIDE.search(line["say"]) and not (holds and holds[0][0] < 3 and holds[0][2] != shot["thing"] and shot["thing"] in {q[2] for q in standing(say)}):  # A light inside a glass tube does not open the switch.
            shot["thing_does"], shot["size"] = CUT, "giant" if shot["who"] == "nobody" else "big"
        if shot["thing_does"] == CUT and shot["does"] in ("holds", "eats", "throws", "gives"):
            shot["does"] = "points"
        last = next((s["who"] for s in reversed(self.taken) if s["who"] not in ("nobody", "you")), "")
        if shot["who"] == "nobody" and last and re.match(r"(?:(?:and|but|so|then|now|next),? )*s?he\b", say, re.I) and shot["place"] not in INNER:
            shot.update(who=last, does=deed(say) or "stands")  # "Then he runs down the stairs" shows the pirate of the lines before.
        if shot["thing"] and shot["thing_does"] == "sits" and shot["thing"] not in own and len(self.taken) > (2 if it else 1) and all(s["thing"] == shot["thing"] for s in self.taken[-3 if it else -2:]) and shot["place"] not in (*INNER, "nowhere"):
            # A line that does not name it, and it was seen twice in a row: now people and the place are seen. One eye filled eight of eleven pictures.
            shot.update(thing="", also="", who=shot["who"] if shot["who"] != "nobody" else last or "you", does="stands" if shot["does"] in schemes.HELD or shot["who"] == "nobody" else shot["does"])
        if does := tic(say) or before and re.match(r"(?:you|he|she|they) (?:can't stop|do it again|keep)", say, re.I) and before["does"] in TICS and before["does"]:
            shot.update(who=last or "you" if shot["who"] == "nobody" else shot["who"], does=does, folk_does=does if shot.get("folk") and shot["folk"] != ["you"] else shot.get("folk_does", "stands"), feels=FACE.get(does, shot["feels"]))
        # What is seen gets its name written beside it the first time, if the line says that name.
        name = shorts.bare(line.get("show", ""))
        # A name stands beside the thing that has it, or beside the thing that it is a part of.
        belongs = shot["thing"] and (built(name) == shot["thing"] or says(name, shot["thing"]) or not HUMAN.search(name)
                                     and (shot["thing_does"] == CUT or shot["thing"] == self.star and stories.telling(name) & stories.telling(self.steps)))
        named = name and belongs and not shot["shout"] and name not in self.named and len(name) <= 18 and len(name.split()) < 3 and all(
            shorts.stem(w) in {shorts.stem(s) for s in shorts.bare(line["say"]).split()} for w in name.split())
        shot["label"] = name if named else ""
        self.named.add(name)
        self.taken.append(shot)
        return shot

    def make(self, topic, seconds, words, place, voice, look="animated", music="auto", channel=""):
        self.drawn, self.trouble, self.music, self.topic, self.named, self.words = {}, "", music, topic, set(), wordbook.Book(self.box)
        self.known(voice, music)
        for part in ("stage", "video", "voice"):  # First, so that hours of writing are not lost because a part cannot be fetched.
            self._addon(part)
        script = self.script(topic, seconds, words)
        lines = [{**l, "who": "narrator"} for l in script["lines"]]
        self.board(lines)
        cast = self.props(lines)
        if not cast:
            self.notes.append("The artwork could not be reached, so there are only people in it.")
        self.gather(lines)
        shots = self.direct(lines, cast)
        self.sets = self.design(shots, lines)
        self.staging(shots, lines)
        if self.cover:
            shots[0]["cover"] = self.cover
        shots.append(self.goodbye(channel))
        lines.append({"say": self.ending, "who": "narrator"})
        spoken = self.speak(lines, voice)
        mood = "" if music in ("none", "effects") else music if music in sound.MUSIC else "curious"
        self.box.rest()
        video, length = self.film(lines, shots, spoken, mood)
        self.inspect(video, length)
        script["caption"] = f"{script['caption'].strip()}\n\n{cartoon.MADE_BY}"
        return self.pack({**script, "lines": lines}, video, [art.CREDIT] if cast else []), script, length
